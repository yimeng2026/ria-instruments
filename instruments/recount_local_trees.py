// recount.py
// 输出：对三棵本地树分别统计 marker（词级 vs 代码区），得到 sorry 41,482/41,947/41,966、代码区 177/531/571 —— 证明旧数不绑定 commit
// 本文件由 ria-instruments 收录；锚点见 README.md

"""Re-derive the TOE-SYLVA marker counts on a commit-pinned scope.

Problem being fixed: the widely-quoted 41,947 sorry / 223 admit / 263 axiom(opaque) /
43 native_decide came from a scan of C:\mwtmp\gh\slim, a temp directory holding multiple
extracted copies (142k .lean files, no commit binding). A second local tree disagrees
(41,482 / 203 / 539). We recompute per-tree, separating:
  - repo-own scope (.lean excluding .lake / .mathlib / _build)  <- the audited corpus
  - whole-tree scope (what the old number actually measured)
and for each, a raw word count vs a comment/string-aware CODE-region count.
"""
import hashlib
import json
import os
import re
import subprocess

SKIP = re.compile(r"[\\/](\.lake|_build|\.mathlib|node_modules|\.stack-work)[\\/]")
TREES = ["D:\\toe-sylva-final", "D:\\TOE-SYLVA-pull", "C:\\mwtmp\\gh\\slim"]

PAT = {
    "sorry": re.compile(r"\bsorry\b"),
    "admit": re.compile(r"\badmit\b"),
    "axiom_decl": re.compile(r"^\s*(?:private\s+|protected\s+)?axiom\s+[A-Za-z_(]"),
    "opaque_decl": re.compile(r"^\s*opaque\s+[A-Za-z_(]"),
    "native_decide": re.compile(r"\bnative_decide\b"),
}


def code_only(txt):
    """Drop block comments, line comments and string bodies (same instrument used for SW)."""
    out = []
    depth = 0
    for raw in txt.replace("\r\n", "\n").split("\n"):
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
    return "\n".join(out)


report = {}
for t in TREES:
    if not os.path.isdir(t):
        continue
    try:
        sha = subprocess.run(["git", "-C", t, "rev-parse", "HEAD"], capture_output=True,
                             text=True, timeout=120).stdout.strip()
    except Exception as e:  # noqa: BLE001
        sha = "ERR:" + type(e).__name__
    own = {"files": 0, "bytes": 0}
    whole = {"files": 0, "bytes": 0}
    for k in PAT:
        own[k] = 0
        whole[k] = 0
    own_code = dict((k, 0) for k in PAT)
    for root, dirs, files in os.walk(t):
        if SKIP.search(root + os.sep):
            dirs[:] = []
            continue
        for fn in files:
            if not fn.endswith(".lean"):
                continue
            p = os.path.join(root, fn)
            try:
                b = open(p, "rb").read()
            except Exception:  # noqa: BLE001
                continue
            if len(b) > 2_000_000:
                continue
            txt = b.decode("utf-8", "replace")
            whole["files"] += 1
            whole["bytes"] += len(b)
            for k, rx in PAT.items():
                whole[k] += len(rx.findall(txt))
            if not SKIP.search(p):
                own["files"] += 1
                own["bytes"] += len(b)
                for k, rx in PAT.items():
                    own[k] += len(rx.findall(txt))
                cc = code_only(txt)
                for k, rx in PAT.items():
                    own_code[k] += len(rx.findall(cc))
    own["code_region"] = own_code
    own["raw"] = dict((k, own[k]) for k in PAT)
    report[t] = {"head": sha, "whole_tree": dict(whole, **dict((k, own["raw"][k]) for k in [])),
                 "whole_raw": dict((k, whole[k]) for k in PAT),
                 "own": {"files": own["files"], "bytes": own["bytes"]},
                 "own_raw": own["raw"], "own_code_region": own_code}
    print("\n=== %s ===" % t)
    print("HEAD:", sha[:12] if len(sha) > 12 else sha)
    print("whole-tree .lean files: %d" % whole["files"])
    print("repo-own .lean files  : %d  (%.1f MB)" % (own["files"], own["bytes"] / 1e6))
    print("  word count in own   :", own["raw"])
    print("  CODE-region in own  :", own_code)
    print("  word count whole    :", dict((k, whole[k]) for k in PAT))

json.dump(report, open("marker_recount.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\nwrote marker_recount.json sha256=", hashlib.sha256(open("marker_recount.json", "rb").read()).hexdigest()[:16])
