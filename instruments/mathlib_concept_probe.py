# mlprobe.py
# 输出：确认 Mathlib 无 NP 完全性 / NS / YM / BSD 形式化
# 本文件由 ria-instruments 收录；锚点见 README.md，运行前提见 PORTABILITY.md

import os
import re

MATHLIB = r"D:\toe-sylva-final\sylva_formalization\SylvaFormalization\.lake\packages\mathlib\Mathlib"
PROBES = ["npComplete", "NPComplete", "npHard", "NP-hard", "Cook", "Levin", "polynomialTime",
          "PolynomialTime", "P = NP", "PvsNP", "p vs np", "RiemannHypothesis", "riemannZeta",
          "nontrivialZero", "zetaZeros", "Hodge", "ellipticCurve", "EllipticCurve",
          "vonNeumann", "entropy", "partialTrace", "massGap", "Navier", "Stokes",
          "Beale", "Kato", "Majda", "Leray", "Hopf", "BSD", "Birch"]
res = {p: {"files": 0, "count": 0, "sample": None} for p in PROBES}
for dp, dn, fn in os.walk(MATHLIB):
    for f in fn:
        if not f.endswith(".lean"):
            continue
        p = os.path.join(dp, f)
        t = open(p, "rb").read().decode("utf-8", "replace")
        for q in PROBES:
            c = t.count(q)
            if c:
                res[q]["files"] += 1
                res[q]["count"] += c
                if res[q]["sample"] is None:
                    res[q]["sample"] = os.path.relpath(p, MATHLIB).replace("\\", "/")
for q in PROBES:
    v = res[q]
    print("   %-18s files=%-5d occurrences=%-7d %s" % (q, v["files"], v["count"], v["sample"] or ""))
