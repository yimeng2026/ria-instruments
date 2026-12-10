# identify.py
# 输出：证明 41,947 的来源：本地三棵树实为混合目录（含 academic/ papers/ archive/ 与 vendored Mathlib）
# 本文件由 ria-instruments 收录；锚点见 README.md，运行前提见 PORTABILITY.md

"""Identify what the scanned roots actually are, before touching the conclusion.

Checks: (1) do the census's known TOE-SYLVA paths exist in each tree?
(2) what top-level layout does each tree have? (3) for the 571 code-region sorries on the
slim tree, which top-level directory do they live in, and are they real `by sorry` terms?
"""
import json
import os
import re

CENSUS = ["Meta/MathAgent.lean", "Complexity/CookLevin_theorem.lean", "SAT.lean",
          "SYLVA_AbelianCategories.lean", "MillenniumProblems/BSD.lean",
          "MathematicalTools/LocalGlobalTemplate.lean"]
TREES = ["D:\\toe-sylva-final", "D:\\TOE-SYLVA-pull", "C:\\mwtmp\\gh\\slim"]

print("=== do known TOE-SYLVA repo paths exist? ===")
for t in TREES:
    hits = []
    for c in CENSUS:
        for probe in [os.path.join(t, c), os.path.join(t, "TOE-SYLVA", c)]:
            if os.path.exists(probe):
                hits.append("%s@%s" % (os.path.basename(c), probe.replace(t, ".").replace(os.sep, "/")))
                break
    print("\n%s" % t)
    print("   matched %d/%d" % (len(hits), len(CENSUS)))
    for h in hits[:4]:
        print("     ", h)
    try:
        top = sorted(os.listdir(t))[:14]
    except Exception as e:  # noqa: BLE001
        top = ["ERR", type(e).__name__]
    print("   top-level:", top)

print("\n=== where are the code-region sorries on the slim tree? ===")
PAT = re.compile(r"\bsorry\b")
SKIP = re.compile(r"[\\/](\.lake|_build|\.git)[\\/]")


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


by_root = {}
examples = []
for root, dirs, files in os.walk(TREES[2]):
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
        n = len(PAT.findall(code_only(b.decode("utf-8", "replace"))))
        if n:
            rel = os.path.relpath(p, root)
            key = rel.split(os.sep)[0]
            by_root[key] = by_root.get(key, 0) + n
            if len(examples) < 12:
                examples.append((rel, n))
tot = sum(by_root.values())
print("total code-region sorry on slim tree:", tot)
for k, v in sorted(by_root.items(), key=lambda x: -x[1])[:12]:
    print("   %-40s %5d  (%.1f%%)" % (k[:40], v, 100.0 * v / tot))
print("first files:")
for e in examples:
    print("   ", e)
