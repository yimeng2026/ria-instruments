# weier.py
# 输出：Mathlib 有 WeierstrassCurve 而无 ShortWeierstrassCurve
# 本文件由 ria-instruments 收录；锚点见 README.md，运行前提见 PORTABILITY.md

import os
import re

MATHLIB = r"D:\toe-sylva-final\sylva_formalization\SylvaFormalization\.lake\packages\mathlib\Mathlib"
RX = re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+|noncomputable[ \t]+)?"
                r"(theorem|lemma|def|structure|abbrev|instance|inductive)[ \t]+([A-Za-z0-9_.'’]*Weierstrass[A-Za-z0-9_.'’]*)",
                re.M)
names = {}
files_hit = 0
for dp, dn, fn in os.walk(MATHLIB):
    for f in fn:
        if not f.endswith(".lean"):
            continue
        p = os.path.join(dp, f)
        t = open(p, "rb").read().decode("utf-8", "replace")
        if "Weierstrass" not in t:
            continue
        files_hit += 1
        for kind, nm in RX.findall(t):
            names.setdefault(nm.split(".")[-1], (kind, os.path.relpath(p, MATHLIB).replace("\\", "/")))
print("mathlib files mentioning Weierstrass:", files_hit)
print("declarations with Weierstrass in the name:", len(names))
for k, v in sorted(names.items())[:18]:
    print("   %-40s %s  (%s)" % (k, v[0], v[1][:44]))

# elliptic-curve surface in Mathlib
RX_EC = re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+|noncomputable[ \t]+)?"
                   r"(def|structure|abbrev)[ \t]+([A-Za-z0-9_.'’]*(?:EllipticCurve|Weierstrass)[A-Za-z0-9_.'’]*)", re.M)
ec = set()
for dp, dn, fn in os.walk(MATHLIB):
    for f in fn:
        if not f.endswith(".lean"):
            continue
        t = open(os.path.join(dp, f), "rb").read().decode("utf-8", "replace")
        for kind, nm in RX_EC.findall(t):
            ec.add(nm.split(".")[-1])
print("\nEllipticCurve/Weierstrass type-level names:", len(ec))
for e in sorted(ec)[:14]:
    print("   ", e)
