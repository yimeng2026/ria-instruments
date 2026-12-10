// mli.py
// 输出：对被钉住的 mathlib checkout 建声明名索引（122,917 个 theorem/lemma 名）
// 本文件由 ria-instruments 收录；锚点见 README.md

import json
import os
import re
import subprocess

ROOT = r"D:\toe-sylva-final\sylva_formalization\SylvaFormalization"

for f in ["lean-toolchain", "lakefile.toml", "lakefile.lean"]:
    p = os.path.join(ROOT, f)
    if os.path.exists(p):
        t = open(p, encoding="utf-8", errors="replace").read()
        print("### %s (%d chars)" % (f, len(t)))
        if f == "lean-toolchain":
            print("   ", t.strip())
        else:
            for l in t.split("\n"):
                if re.search(r"mathlib|require|typestr|git|rev|branch", l, re.I):
                    print("   ", l.strip()[:160])
        print()

# the vendored mathlib's own git revision, if it is a checkout
for cand in [os.path.join(ROOT, ".lake", "packages", "mathlib")]:
    if os.path.isdir(cand):
        try:
            out = subprocess.run(["git", "-C", cand, "rev-parse", "HEAD"], capture_output=True,
                                 text=True, timeout=120)
            print("mathlib HEAD:", (out.stdout or out.stderr).strip()[:60])
            out2 = subprocess.run(["git", "-C", cand, "describe", "--tags"], capture_output=True,
                                  text=True, timeout=120)
            print("mathlib describe:", (out2.stdout or out2.stderr).strip()[:60])
        except Exception as e:  # noqa: BLE001
            print("mathlib git query failed:", type(e).__name__)

RX_DECL = re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+|partial[ \t]+|term[ \t]+)?"
                     r"(theorem|lemma|corollary)[ \t]+([A-Za-z_][A-Za-z0-9_.']*)", re.M)
MATHLIB = os.path.join(ROOT, ".lake", "packages", "mathlib", "Mathlib")
names = {}
files = 0
for dp, dn, fn in os.walk(MATHLIB):
    for f in fn:
        if not f.endswith(".lean"):
            continue
        files += 1
        p = os.path.join(dp, f)
        try:
            t = open(p, "rb").read().decode("utf-8", "replace")
        except Exception:
            continue
        for kind, nm in RX_DECL.findall(t):
            base = nm.split(".")[-1]
            names.setdefault(base, []).append(nm)

print("\nmathlib .lean scanned:", files, "| distinct decl short names:", len(names))
json.dump({k: sorted(set(v)) for k, v in names.items()},
          open("mathlib_decls.json", "w", encoding="utf-8"), ensure_ascii=False)
