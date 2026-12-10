// scale.py
// 输出：同一归档上的规模与密度：22,453 文件 / 3,173,765 行 / 648,670 声明行（旧宣称 26,892,120 虚高 ~41x）
// 本文件由 ria-instruments 收录；锚点见 README.md

"""Recompute the corpus-scale claims on the commit-pinned tarball.

Replaces: '.lean files 142,037' and 'declaration density 26,892,120', both of which came
from the mixed local tree (vendored Mathlib included).
Also measures intra-repo duplication, since the same formalization is stored several times.
"""
import io
import json
import os
import re
import tarfile
from collections import Counter

TG = "toe-sylva-dfc8b03747.tar.gz"
m = json.load(open("toe_sylva_markers_dfc8b03747.json", encoding="utf-8"))
print("commit:", m["commit"], "| lean files:", m["lean_files"])

DECL = re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+)?(?:theorem|lemma|example|corollary|"
                  r"proposition|def|abbrev|structure|class|instance|inductive)[ \t]")
LINE_COMMENT = re.compile(r"^[ \t]*--")
SKIP = re.compile(r"[\\/](\.lake|_build|\.git)[\\/]")

tf = tarfile.open(TG)
members = [x for x in tf.getmembers() if x.isfile() and x.name.endswith(".lean")]
print("members incl >2MB:", len(members))

decl_lines = 0
lean_excl_big = 0
by_topdir = Counter()
basenames = Counter()
total_lines = 0
for x in members:
    if x.size > 2_000_000:
        continue
    lean_excl_big += 1
    rel = x.name.split("/", 1)[-1] if "/" in x.name else x.name
    b = tf.extractfile(x).read().decode("utf-8", "replace")
    lines = b.replace("\r\n", "\n").split("\n")
    total_lines += len(lines)
    by_topdir[rel.split("/")[0] if "/" in rel else "(repo root)"] += 1
    basenames[os.path.basename(rel)] += 1
    for l in lines:
        if LINE_COMMENT.match(l):
            continue
        if DECL.match(l):
            decl_lines += 1

dup = {k: v for k, v in basenames.items() if v > 1}
print("\nlean files (<=2MB):", lean_excl_big, "| total lines:", total_lines)
print("declaration-lead lines:", decl_lines, " <-- vs the old claim 26,892,120")
print("\ntop-level dirs holding .lean (count):")
for k, v in by_topdir.most_common(12):
    print("   %-40s %6d" % (k[:40], v))
print("\nduplicated basenames: %d names, %d extra copies (of %d names total)"
      % (len(dup), sum(v - 1 for v in dup.values()), len(basenames)))
for k, v in sorted(dup.items(), key=lambda x: -x[1])[:10]:
    print("   %-46s x%d" % (k[:46], v))

json.dump({"commit": m["commit"], "lean_files_le2mb": lean_excl_big,
           "total_lines": total_lines, "declaration_lead_lines": decl_lines,
           "by_topdir": dict(by_topdir), "distinct_basenames": len(basenames),
           "duplicate_names": len(dup), "extra_copies": sum(v - 1 for v in dup.values()),
           "tarball_sha256": m["tarball_sha256"]},
          open("corpus_scale.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\nwrote corpus_scale.json")
