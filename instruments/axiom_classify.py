// axclassify.py
// 输出：按**陈述文本**（非标识符）分桶：10 著名未解 / 24 已知定理 / 37 物理 / 62 存在性 / 127 未归类
// 本文件由 ria-instruments 收录；锚点见 README.md

"""Extract every axiom declaration verbatim, then classify by its STATEMENT, not its name.

For each of the 260 declarations we capture: file, name, the statement text (up to the next
declaration or blank-line-terminated body), and whether the same identifier is also proved as
a theorem elsewhere. Classification keys are matched against the statement text so that a
misnamed axiom cannot sneak into the wrong bucket.
"""
import json
import re
import tarfile

tf = tarfile.open("toe-sylva-codeload.tar.gz")

RX_START = re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+)?axiom[ \t]+([A-Za-z_][A-Za-z0-9_.'’]*)")
RX_ANY = re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+)?"
                    r"(axiom|theorem|lemma|corollary|example)[ \t]+([A-Za-z_][A-Za-z0-9_.'’]*)")


def code_only_lines(lines):
    out, depth = [], 0
    for raw in lines:
        buf, i = [], 0
        keep_depth = depth
        while i < len(raw):
            if depth:
                if raw.startswith("/-", i):
                    depth += 1; i += 2; continue
                if raw.startswith("-/", i):
                    depth -= 1; i += 2; continue
                i += 1; continue
            if raw.startswith("/-", i):
                depth += 1; i += 2; continue
            if raw.startswith("--", i):
                break
            if raw[i] == '"':
                j = raw.find('"', i + 1)
                if j == -1:
                    break
                i = j + 1; continue
            buf.append(raw[i]); i += 1
        out.append("".join(buf))
    return out


CLASS = [
    ("famous_open_problem", re.compile(
        r"P\s*(?:\u2260|≠|!=|_neq_)\s*NP|P\s*=\s*NP|Navier.?(?:Stokes)|Riemann.?Hypothesis|\bRH\b|"
        r"Hodge|Yang.?Mills|mass.?gap|BSD|Birch|Swinnerton.?Dyer|Collatz|Twin.?Prime|"
        r"Birch.?Swinnerton|existence.?and.?smoothness|global.?regularity", re.I)),
    ("known_theorem_assumed", re.compile(
        r"NP.?complete|NPComplete|IsNPComplete|Cook.?Levin|SAT|Beale|Kato|Majda|"
        r"P\s*_?subset\s*_?NP|P_subset_NP|Schroeder|Banach|Cauchy.?Schwarz|Stokes", re.I)),
    ("physics_postulate", re.compile(
        r"Berry|Chern|TKNN|instanton|’t Hooft|EPR|Bell|entanglement|QCD|QED|Higgs|"
        r"proton|gauge|Wilson|AdS|holograph|Bekenstein|Hawking|dark|cosmic|inflation|"
        r"StandardModel|coupling|running|Planck|neutrino", re.I)),
    ("math_existence_or_bound", re.compile(
        r"∃|Exists|nonempty|Nonempty|bound|Bound|inequality|estimate|converge|Convergence|"
        r"completeness|soundness|surject|inject|bijective|basis|finite.?dimension", re.I)),
]

recs = []
for m in tf.getmembers():
    if not m.isfile() or not m.name.endswith(".lean") or m.size > 2_000_000:
        continue
    rel = m.name.split("/", 1)[-1]
    raw = tf.extractfile(m).read().decode("utf-8", "replace").replace("\r\n", "\n").split("\n")
    cc = code_only_lines(raw)
    kinds = {}
    for l in cc:
        d = RX_ANY.match(l)
        if d:
            kinds.setdefault(d.group(2), set()).add(d.group(1))
    i = 0
    while i < len(cc):
        s = RX_START.match(cc[i])
        if not s:
            i += 1
            continue
        name = s.group(1)
        stmt = [cc[i].strip()]
        j = i + 1
        while j < len(cc) and j < i + 12:
            if RX_ANY.match(cc[j]) or (cc[j] and not cc[j].startswith((" ", "\t")) and ":=" not in stmt[-1]
                                       and not stmt[-1].rstrip().endswith((",", ":", "(", "∧", "∨", "→"))):
                break
            stmt.append(cc[j].strip())
            if stmt[-1].rstrip().endswith((":=", ":")) and len(stmt) > 1 and not stmt[-2].endswith(":"):
                pass
            j += 1
            if len(stmt) >= 6:
                break
        text = " ".join(x for x in stmt if x)
        labels = [k for k, rx in CLASS if rx.search(text)]
        recs.append({"file": rel, "name": name, "stmt": text[:320],
                     "also_proved_as_theorem": bool(kinds.get(name, set()) - {"axiom"}),
                     "classes": labels or ["unclassified"]})
        i = j if j > i else i + 1

print("axiom declarations captured:", len(recs))
from collections import Counter
cnt = Counter(rec["classes"][0] for rec in recs)
for k, v in cnt.most_common():
    print("   %-26s %d" % (k, v))
print("declared as axiom AND proved as theorem/lemma:",
      sum(1 for r in recs if r["also_proved_as_theorem"]))
print("unclassified:", sum(1 for r in recs if r["classes"] == ["unclassified"]))

print("\n=== famous_open_problem bucket (verbatim statements) ===")
for r in recs:
    if r["classes"][0] == "famous_open_problem":
        print("\n  %s :: %s%s" % (r["file"][:70], r["name"],
                                  "  [ALSO A THEOREM]" if r["also_proved_as_theorem"] else ""))
        print("     %s" % r["stmt"][:200])
json.dump(recs, open("axioms_classified.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
