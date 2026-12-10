// pinned.py
// 输出：从指定 commit 的 tarball 计算 22,453 个 .lean 的 marker（词级/代码区），产出 reports/toe-sylva-markers-*.json
// 本文件由 ria-instruments 收录；锚点见 README.md

"""Derive the sorry/marker counts for TOE-SYLVA from the repo itself, pinned to a commit.

Nothing is read from local working copies (those turned out to be mixed trees containing
academic/, archive/, releases/, vendored .lake copies, etc.). We download the source
tarball of one exact commit and count there, reporting both the raw word count and the
comment/string-aware code-region count, plus the .lean file total so it can be compared
with the syntax census scope.
"""
import hashlib
import io
import json
import os
import re
import tarfile
import time

import requests

tok = open(r"C:\Users\一梦\.git-credentials", encoding="utf-8").read().split("@")[0].split("//")[1].split(":")[1]
H = {"Authorization": "Bearer " + tok, "User-Agent": "audit"}
API = "https://api.github.com"
REPO = "TOE-SYLVA"


def get(u, **kw):
    for i in range(6):
        try:
            r = requests.get(u, headers=H, timeout=200, **kw)
            if r.status_code in (403, 429) or r.status_code >= 500:
                time.sleep(8)
                continue
            return r
        except Exception:
            time.sleep(8)
    return None


meta = get(API + "/repos/yimeng2026/" + REPO).json()
head = meta["default_branch"]
sha = get(API + "/repos/yimeng2026/%s/git/ref/heads/%s" % (REPO, head)).json()["object"]["sha"]
print("repo:", REPO, "| default branch:", head, "| HEAD:", sha)
print("repo size (KB):", meta.get("size"), "| pushed:", meta.get("pushed_at"))

t = get(API + "/repos/yimeng2026/%s/tarball/%s" % (REPO, sha))
print("tarball:", t.status_code, "bytes:", len(t.content))
open("toe-sylva-%s.tar.gz" % sha[:10], "wb").write(t.content)
tg = hashlib.sha256(t.content).hexdigest()

PAT = {"sorry": re.compile(r"\bsorry\b"), "admit": re.compile(r"\badmit\b"),
       "axiom_decl": re.compile(r"^\s*(?:private\s+|protected\s+)?axiom\s+[A-Za-z_(]"),
       "opaque_decl": re.compile(r"^\s*opaque\s+[A-Za-z_(]"),
       "native_decide": re.compile(r"\bnative_decide\b"),
       "classical_star": re.compile(r"^\s*attribute\s*\[\s*classical\s*\]", re.M)}


def code_only(txt):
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


raw = dict((k, 0) for k in PAT)
code = dict((k, 0) for k in PAT)
nfiles = 0
skipped_big = 0
bytes_total = 0
per_file = []
by_top = {}

tf = tarfile.open(fileobj=io.BytesIO(t.content))
for m in tf.getmembers():
    if not m.isfile() or not m.name.endswith(".lean"):
        continue
    nfiles += 1
    if m.size > 2_000_000:
        skipped_big += 1
        continue
    b = tf.extractfile(m).read()
    bytes_total += len(b)
    txt = b.decode("utf-8", "replace")
    for k, rx in PAT.items():
        raw[k] += len(rx.findall(txt))
    cc = code_only(txt)
    hits = {}
    for k, rx in PAT.items():
        hits[k] = len(rx.findall(cc))
        code[k] += hits[k]
    if hits["sorry"] or hits["admit"] or hits["axiom_decl"]:
        per_file.append((m.name.split("/", 1)[-1], hits["sorry"], hits["admit"], hits["axiom_decl"]))
    top = m.name.split("/", 2)[2].split("/")[0] if len(m.name.split("/")) > 2 else "(root)"
    by_top[top] = by_top.get(top, 0) + hits["sorry"]

print("\n=== TOE-SYLVA @ %s : .lean files = %d (skipped >2MB: %d, %.1f MB) ===" % (
    sha[:10], nfiles, skipped_big, bytes_total / 1e6))
print("%-16s %12s %12s" % ("marker", "WORD", "CODE-REGION"))
for k in PAT:
    print("%-16s %12d %12d" % (k, raw[k], code[k]))
print("\ntarball sha256:", tg)
print("top dirs by code-region sorry:")
for k, v in sorted(by_top.items(), key=lambda x: -x[1])[:12]:
    print("   %-38s %5d" % (k[:38], v))
per_file.sort(key=lambda x: -(x[1] + x[2]))
print("\nfiles with real proof debt (top 12):")
for f, s, a, x in per_file[:12]:
    print("   sorry=%-4d admit=%-4d axiom=%-3d %s" % (s, a, x, f[:70]))
json.dump({"commit": sha, "branch": head, "lean_files": nfiles, "raw": raw, "code_region": code,
           "tarball_sha256": tg, "bytes": bytes_total, "skipped_big": skipped_big,
           "per_file_top": per_file[:60], "by_top": by_top},
          open("toe_sylva_markers_%s.json" % sha[:10], "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\nwrote toe_sylva_markers_%s.json" % sha[:10])
