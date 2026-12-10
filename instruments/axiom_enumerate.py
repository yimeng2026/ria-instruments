// axfinal.py
// 输出：260 条公理的逐文件计数与 200 个唯一名；occurrences 之和自洽校验；产出 reports/toe-sylva-axioms-*.json
// 本文件由 ria-instruments 收录；锚点见 README.md

"""Single consistent enumeration, used to build the audit artifact.

One regex set, one pass, every number derived together so they cannot disagree
(the 200 vs 202 discrepancy came from two scripts using different name classes).
"""
import hashlib
import io
import json
import re
import tarfile

COMMIT = "dfc8b037475d0487c2966b3afd03f0c473cb9f10"
MANIFEST = "d4a594af43daf66128764f2b37407be3e176a9882c8ae7046cf103b454210db9"

RX_AXIOM = re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+)?axiom[ \t]+([A-Za-z_][A-Za-z0-9_.'’]*)", re.M)
RX_ANYDECL = re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+)?"
                        r"(axiom|theorem|lemma|corollary|example)[ \t]+([A-Za-z_][A-Za-z0-9_.'’]*)", re.M)
FAMOUS_PAT = re.compile(r"(cook.?levin|SAT|NP.?complete|P_?(neq|eq|vs)_?NP|P_neq_NP|navier|stokes|"
                        r"beale|kato|majda|riemann|hypothesis|RH|yang.?mills|mass.?gap|hodge|BSD|"
                        r"birch|swinnerton|berry|EPR|majorana|instanton|TKNN|Chern)", re.I)


def code_only(txt):
    out, depth = [], 0
    for raw in txt.replace("\r\n", "\n").split("\n"):
        buf, i = [], 0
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
    return "\n".join(out)


tf = tarfile.open("toe-sylva-codeload.tar.gz")
total = 0
per_file = {}
names = {}
kind_map = {}
skipped_big = 0
scanned = 0
for m in tf.getmembers():
    if not m.isfile() or not m.name.endswith(".lean"):
        continue
    if m.size > 2_000_000:
        skipped_big += 1
        continue
    scanned += 1
    rel = m.name.split("/", 1)[-1]
    raw = tf.extractfile(m).read().decode("utf-8", "replace")
    cc = code_only(raw)
    axs = RX_AXIOM.findall(cc)
    for k, n in RX_ANYDECL.findall(cc):
        kind_map.setdefault(n, set()).add(k)
    if axs:
        total += len(axs)
        per_file[rel] = len(axs)
        for a in axs:
            names[a] = names.get(a, 0) + 1

dual = sorted(n for n, ks in kind_map.items() if "axiom" in ks and ks - {"axiom"})
famous = sorted(n for n in names if FAMOUS_PAT.search(n))

print("files scanned (<=2MB):", scanned, "| skipped >2MB:", skipped_big)
print("axiom declarations (code region):", total, "| files:", len(per_file),
      "| unique names:", len(names), "| occurrences of unique names:", sum(names.values()))
print("unique names matching famous-result pattern:", len(famous))
print("identifiers declared both as axiom and as theorem/lemma:", len(dual))
print("\nfamous-named axioms:")
for f in famous:
    print("   %-46s x%d" % (f, names[f]))
print("\ndual-declared (first 24):")
for d in dual[:24]:
    print("   %-46s %s" % (d, sorted(kind_map[d])))

art = {
    "subject": "yimeng2026/TOE-SYLVA",
    "commit": COMMIT,
    "content_anchor_manifest_root": MANIFEST,
    "instrument": {
        "axiom_pattern": RX_AXIOM.pattern,
        "declaration_pattern": RX_ANYDECL.pattern,
        "flags": "re.M applied to every anchored pattern (the bug that produced axiom=0)",
        "code_region": "line comments, block comments and string bodies stripped before matching",
        "limit": "textual analysis only; the package has never been compiled, so Lean kernel "
                 "dependency facts (#print axioms) are NOT available",
    },
    "counts": {"files_scanned_le2mb": scanned, "skipped_over_2mb": skipped_big,
               "axiom_declarations": total, "files_with_axioms": len(per_file),
               "unique_axiom_names": len(names),
               "famous_result_named_axioms": len(famous),
               "dual_declared_identifiers": len(dual)},
    "famous_named_axioms": {f: names[f] for f in famous},
    "dual_declared_identifiers": dual,
    "per_file": per_file,
    "verbatim_cases": [
        {"file": "sylva_formalization/SylvaFormalization/archive/v5_4x/SAT_CookLevin_v5_42.lean",
         "lines": "707-715",
         "text": "axiom P_neq_NP : ¬(∃ α [Inhabited α] (L : DecisionProblem α), InNP L ∧ ¬InP L)\n"
                 "theorem SAT_not_in_P : ¬InP (fun (φ : CNFFormula) => IsSatisfiable φ) := by\n"
                 "  by_contra h\n"
                 "  have hP_eq_NP := SAT_in_P_implies_P_eq_NP h\n"
                 "  exact P_neq_NP hP_eq_NP",
         "reading": "the Millennium-grade claim 'SAT is not in P' is derived from an axiom that "
                    "asserts P != NP; the conclusion is present in the assumption list"},
        {"file": "sylva_formalization/SylvaFormalization/archive/v5_4x/SAT_CookLevin_v5_42.lean",
         "lines": "372-383",
         "text": "axiom CookLevin : IsNPComplete (fun (φ : CNFFormula) => IsSatisfiable φ)\n"
                 "theorem CookLevin_split : InNP … ∧ IsNPHard … := by\n"
                 "  have h : IsNPComplete … := CookLevin\n  exact ⟨h.1, h.2⟩",
         "reading": "a theorem that IS provable in principle (Cook-Levin, 1971) is assumed as an "
                    "axiom and then merely split"},
        {"file": "sylva_formalization/SylvaFormalization/Computability/CookLevin.lean",
         "lines": "112-152",
         "text": "axiom CookLevinReduction {α} [Inhabited α] (L : DecisionProblem α) (hL : InNP L) : "
                 "∃ f : List α -> CNFFormula, IsPolynomialTimeComputable f ∧ …\n"
                 "theorem cook_levin : …",
         "reading": "the reduction itself is postulated; the 'theorem' downstream inherits it"},
        {"file": "releases/src/Complexity.lean", "lines": "axiom yang_mills_mass_gap_axiom",
         "text": "axiom yang_mills_mass_gap_axiom : ∀ (Delta : ℝ), Delta > 0 → MassGap → Delta",
         "reading": "the mass-gap statement is postulated and used by `mass_gap_numerical`"},
        {"file": "releases/src/Hodge.lean", "lines": "axiom hodge_conjecture_axiom (n p : ℕ) "
                                                     "(H : PureHodgeStructure (2 * p))",
         "text": "axiom hodge_conjecture_axiom …", "reading": "Hodge conjecture postulated"},
    ],
    "generated_on": "2026-12-10",
    "derived_from": "same pinned archive as reports/toe-sylva-markers-dfc8b03747.json",
}
ob = json.dumps(art, ensure_ascii=False, indent=2).encode("utf-8")
open("bundle4_reports_toe-sylva-axiom-audit.json", "wb").write(ob)
print("\nartifact bytes:", len(ob), "sha256:", hashlib.sha256(ob).hexdigest()[:16])
json.dump({"counts": art["counts"], "dual": dual, "famous": famous},
          open("axiom_consistent.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
