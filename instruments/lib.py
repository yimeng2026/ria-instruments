"""Shared, portable helpers for ria-instruments.

No hardcoded user paths, no mandatory credentials (all audited repos are public).
GITHUB_TOKEN is read from the environment and used only if present.
"""
import hashlib
import io
import json
import os
import re
import sys
import tarfile
import urllib.request

ARCHIVE_URLS = [
    "https://codeload.github.com/{repo}/tar.gz/{commit}",
    "https://api.github.com/repos/{repo}/tarball/{commit}",
    "https://github.com/{repo}/archive/{commit}.tar.gz",
]

# --- the instrument -------------------------------------------------------------
# Every line-anchored pattern MUST carry re.M. Omitting it once produced
# "axiom = 0" for a corpus that actually declares 260 axioms.
MARKERS = {
    "sorry": re.compile(r"\bsorry\b"),
    "admit": re.compile(r"\badmit\b"),
    "axiom_decl": re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+)?axiom[ \t]+"
                             r"([A-Za-z_][A-Za-z0-9_.'’]*)", re.M),
    "opaque_decl": re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+)?opaque[ \t]+"
                              r"([A-Za-z_][A-Za-z0-9_.'’]*)", re.M),
    "native_decide": re.compile(r"\bnative_decide\b"),
}

DECL = re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+|noncomputable[ \t]+|partial[ \t]+)?"
                  r"(theorem|lemma|corollary|def|structure|abbrev|instance|class|inductive|example)"
                  r"[ \t]+([A-Za-z_][A-Za-z0-9_.']*)", re.M)


def code_only(text, report=None):
    """Strip -- line comments, /- -/ block comments and string bodies; keep line count.

    If `report` is a dict, it receives 'unbalanced': True when a block comment never closes -
    in that case the remainder of the file is treated as comment, which BIASES MARKER COUNTS
    DOWNWARD. Corpora with broken doc-comment syntax must surface this rather than trust totals.
    """
    out = []
    depth = 0
    for raw in text.replace("\r\n", "\n").split("\n"):
        buf, i = [], 0
        while i < len(raw):
            if depth:
                if raw.startswith("/-", i):
                    depth += 1
                    i += 2
                    continue
                if raw.startswith("-/", i):
                    depth -= 1
                    i += 2
                    continue
                i += 1
                continue
            if raw.startswith("/-", i):
                depth += 1
                i += 2
                continue
            if raw.startswith("--", i):
                break
            if raw[i] == '"':
                j = raw.find('"', i + 1)
                if j == -1:
                    break
                i = j + 1
                continue
            buf.append(raw[i])
            i += 1
        out.append("".join(buf))
    if report is not None:
        report["unbalanced"] = depth != 0
        report["final_depth"] = depth
    return "\n".join(out)


def count_markers(text):
    """Return (word_counts, code_region_counts) for MARKERS, plus a comment-sanity note."""
    word = {k: len(rx.findall(text)) for k, rx in MARKERS.items()}
    rep = {}
    cc = code_only(text, rep)
    code = {k: len(rx.findall(cc)) for k, rx in MARKERS.items()}
    return word, code, rep


def manifest_root(blob):
    """sha256 over sorted 'path\\0sha256(file)' - stable across GitHub's regenerated tarballs."""
    tf = tarfile.open(fileobj=io.BytesIO(blob))
    rows = []
    for m in tf.getmembers():
        if not m.isfile():
            continue
        rel = m.name.split("/", 1)[-1] if "/" in m.name else m.name
        rows.append((rel, hashlib.sha256(tf.extractfile(m).read()).hexdigest()))
    rows.sort()
    return hashlib.sha256("\n".join("%s\x00%s" % r for r in rows).encode("utf-8")).hexdigest(), len(rows)


def fetch_archive(repo, commit, cache=None, timeout=900):
    """Download an archive for a commit; public repos need no token. Cached on disk if given."""
    if cache and os.path.exists(cache):
        return open(cache, "rb").read()
    headers = {"User-Agent": "ria-instruments"}
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        headers["Authorization"] = "Bearer " + tok
    last = None
    for tpl in ARCHIVE_URLS:
        url = tpl.format(repo=repo, commit=commit)
        try:
            req = urllib.request.Request(url, headers=headers)
            blob = urllib.request.urlopen(req, timeout=timeout).read()
            if blob[:4] == b"\x1f\x8b\x08\x00" or blob[:2] == b"PK":
                if cache:
                    os.makedirs(os.path.dirname(cache), exist_ok=True)
                    open(cache, "wb").write(blob)
                return blob
            last = "not an archive: " + url
        except Exception as e:  # noqa: BLE001
            last = "%s: %s (%s)" % (type(e).__name__, e, url)
    raise SystemExit("all archive endpoints failed; last: %s" % last)


def walk_repo_files(blob, suffix=".lean", max_bytes=2_000_000):
    """Yield (repo_relative_path, text) from an archive, skipping oversized members."""
    tf = tarfile.open(fileobj=io.BytesIO(blob))
    for m in tf.getmembers():
        if not m.isfile() or not m.name.endswith(suffix):
            continue
        rel = m.name.split("/", 1)[-1] if "/" in m.name else m.name
        if m.size > max_bytes:
            continue
        yield rel, tf.extractfile(m).read().decode("utf-8", "replace")


def selftest():
    """Regression tests for the three mistakes this engagement actually made."""
    fails = []

    # 1. anchored patterns must match beyond the first line (the re.M bug)
    src = "-- leading comment\naxiom A : True\ntheorem t : True := trivial\naxiom B : True\n"
    got = MARKERS["axiom_decl"].findall(code_only(src))
    if got != ["A", "B"]:
        fails.append("re.M: expected ['A','B'] on lines 2 and 4, got %r" % (got,))

    # 2. 'sorry' inside comments/docstrings must NOT count as proof debt
    src2 = ("def a := 0  -- sorry here is prose\n"
            "/- block: no `sorry` allowed -/\n"
            "theorem b : True := by sorry\n"
            "/-- docstring mentioning sorry -/\n"
            "theorem c : True := sorry\n")
    word, code, rep = count_markers(src2)
    if not (word["sorry"] == 5 and code["sorry"] == 2):
        fails.append("comment stripping: expected word=5 code=2, got word=%d code=%d"
                     % (word["sorry"], code["sorry"]))
    if rep.get("unbalanced"):
        fails.append("balanced fixture reported unbalanced: %r" % (rep,))

    # 2b. an unclosed /- must be DETECTED, because it silently hides the rest of the file
    src2b = "theorem a : True := sorry\n/- forgot to close\ntheorem b : True := sorry\n"
    w2, c2, rep2 = count_markers(src2b)
    if not (w2["sorry"] == 2 and c2["sorry"] == 1 and rep2.get("unbalanced") is True):
        fails.append("unbalanced-comment detection: got word=%d code=%d rep=%r"
                     % (w2["sorry"], c2["sorry"], rep2))

    # 3. axiom declarations with binders in any bracket form must be found
    src3 = ("axiom withImplicit {u : Nat} : True\n"
            "axiom withExplicit (n p : Nat) (H : True) : True\n"
            "axiom withNewline\n"
            "  (a : Nat) : True\n"
            "axiom plain : True\n")
    got3 = MARKERS["axiom_decl"].findall(code_only(src3))
    if len(got3) != 4:
        fails.append("binder forms: expected 4 axiom names, got %r" % (got3,))

    # 4. opaque detection must not require a trailing colon
    src4 = "opaque foo : Nat\nopaque bar\n  : Nat\n"
    if len(MARKERS["opaque_decl"].findall(code_only(src4))) != 2:
        fails.append("opaque pattern missed a form")

    return fails


if __name__ == "__main__":
    bad = selftest()
    for b in bad:
        print("FAIL:", b)
    print("selftest:", "PASS" if not bad else "FAILED (%d)" % len(bad))
    sys.exit(1 if bad else 0)
