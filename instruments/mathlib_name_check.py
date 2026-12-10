// mlcheck.py
// 输出：逐名核验 MassGap / HodgeConjecture / IsNPComplete / ShortWeierstrassCurve 等在 Mathlib 出现 0 次
// 本文件由 ria-instruments 收录；锚点见 README.md

import json
import os
import re

MATHLIB = r"D:\toe-sylva-final\sylva_formalization\SylvaFormalization\.lake\packages\mathlib\Mathlib"
RX_ANYDECL = re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+|noncomputable[ \t]+|partial[ \t]+)?"
                        r"(theorem|lemma|corollary|def|structure|abbrev|instance|class|inductive|example)"
                        r"[ \t]+([A-Za-z_][A-Za-z0-9_.']*)", re.M)
WANT = ["ShortWeierstrassCurve", "riemannZeta", "HodgeStructure", "HodgeConjecture",
        "pureHodgeStructure", "MassGap", "GlobalRegularity", "NPComplete", "IsNPComplete",
        "PClass", "NPClass", "vonNeumannEntropy", "partialTrace", "kullbackLeibler",
        "KNonspecific", "ellipticCurveRank", "torsion", "DensityMatrix"]
hits = {w: [] for w in WANT}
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
        for kind, nm in RX_ANYDECL.findall(t):
            s = nm.split(".")[-1]
            for w in WANT:
                if s.lower() == w.lower():
                    hits[w].append((nm, kind, os.path.relpath(p, MATHLIB).replace("\\", "/")))
print("mathlib files scanned:", files)
for w in WANT:
    rows = hits[w]
    if rows:
        print("   %-24s FOUND  e.g. %s :: %s (%s)" % (w, rows[0][0], rows[0][2][:52], rows[0][1]))
    else:
        print("   %-24s absent from Mathlib declaration names" % w)

# also: does Mathlib use the name anywhere (not only as a declaration)?
for w in ["ShortWeierstrassCurve", "HodgeConjecture", "MassGap", "IsNPComplete"]:
    n = 0
    loc = None
    for dp, dn, fn in os.walk(MATHLIB):
        for f in fn:
            if not f.endswith(".lean"):
                continue
            p = os.path.join(dp, f)
            try:
                t = open(p, "rb").read().decode("utf-8", "replace")
            except Exception:
                continue
            c = t.count(w)
            if c:
                n += c
                loc = loc or os.path.relpath(p, MATHLIB).replace("\\", "/")
    print("   occurrences of '%s' anywhere in mathlib text: %d%s" % (w, n, (" first in " + loc) if loc else ""))
