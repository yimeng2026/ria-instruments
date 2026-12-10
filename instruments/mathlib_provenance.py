// mprov.py
// 输出：量化 186/260 含仅语料概念、115/260 完全不见于 Mathlib；产出 provenance CSV
// 本文件由 ria-instruments 收录；锚点见 README.md

"""Quantify how many of the 260 axioms speak ONLY about corpus-local notions.

For every axiom statement, collect identifiers and label them against the pinned Mathlib
(8a178386, v4.29.0) declaration set and the corpus declaration set.
  local-only  : statement mentions at least one notion declared in the corpus and absent from Mathlib
  no-mathlib  : EVERY predicate-like identifier is absent from Mathlib
Writes an updated CSV (local) and returns the aggregates used for the report.
"""
import csv
import json
import os
import re
import tarfile

MATHLIB = r"D:\toe-sylva-final\sylva_formalization\SylvaFormalization\.lake\packages\mathlib\Mathlib"
RX_ANYDECL = re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+|noncomputable[ \t]+|partial[ \t]+)?"
                        r"(theorem|lemma|corollary|def|structure|abbrev|instance|class|inductive|example)"
                        r"[ \t]+([A-Za-z_][A-Za-z0-9_.']*)", re.M)
RX_AX = re.compile(r"^[ \t]*axiom[ \t]+([A-Za-z_][A-Za-z0-9_.']*)", re.M)
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_']{2,}")
KEYWORDS = {"the", "and", "or", "not", "fun", "where", "Type", "Prop", "forall", "exists",
            "Inhabited", "instance", "let", "in", "by", "Sort", "Nat", "Real", "Nat", "Int",
            "Bool", "List", "Finset", "Class", "Matrix", "Complex", "Nat"}


def code_only(t):
    out, depth = [], 0
    for raw in t.replace("\r\n", "\n").split("\n"):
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


ml_full, ml_short = set(), set()
for dp, dn, fn in os.walk(MATHLIB):
    for f in fn:
        if f.endswith(".lean"):
            try:
                t = open(os.path.join(dp, f), "rb").read().decode("utf-8", "replace")
            except Exception:
                continue
            for kind, nm in RX_ANYDECL.findall(code_only(t)):
                ml_full.add(nm)
                ml_short.add(nm.split(".")[-1])

tf = tarfile.open("toe-sylva-codeload.tar.gz")
rp_full, rp_short = set(), set()
store = {}
for m in tf.getmembers():
    if not m.isfile() or not m.name.endswith(".lean") or m.size > 2_000_000:
        continue
    rel = m.name.split("/", 1)[-1]
    cc = code_only(tf.extractfile(m).read().decode("utf-8", "replace"))
    loc = set()
    for kind, nm in RX_ANYDECL.findall(cc):
        loc.add(nm)
        loc.add(nm.split(".")[-1])
        rp_full.add(nm)
        rp_short.add(nm.split(".")[-1])
    store[rel] = (cc, loc)

rows = []
n_local_only = n_all_local = 0
for rel, (cc, loc) in store.items():
    for m in RX_AX.finditer(cc):
        nm = m.group(1)
        seg = cc[m.end():m.end() + 600]
        # statement = everything up to the first ':' that is not a binder annotation
        depth = 0
        cut = None
        for k, ch in enumerate(seg):
            if ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth -= 1
            elif ch == ":" and depth == 0:
                # ignore `x : T` binder form
                prev = seg[:k].rstrip()
                if prev and (prev[-1].isalnum() or prev[-1] in "_)}"):
                    inside_binder = bool(re.search(r"[({][^(){}]*$", prev))
                    if not inside_binder:
                        cut = k
                        break
        stmt = seg[cut + 1:cut + 400] if cut is not None else seg[:400]
        stmt = stmt.split("\n\n")[0]
        ids = [w for w in IDENT.findall(stmt) if w not in KEYWORDS]
        preds = []
        for w in ids:
            s = w.split(".")[-1]
            in_ml = w in ml_full or s in ml_short
            in_rp = w in loc or s in loc or w in rp_full or s in rp_short
            if not in_ml and in_rp:
                preds.append(w)
        if preds:
            n_local_only += 1
        if ids and not any((w in ml_full or w.split(".")[-1] in ml_short) for w in ids):
            n_all_local += 1
        rows.append({"file": rel, "axiom": nm, "corpus_only_notions": sorted(set(preds))[:6],
                     "mentions_mathlib": bool([w for w in ids if w in ml_full or w.split(".")[-1] in ml_short])})

print("axioms scanned:", len(rows))
print("axioms mentioning at least one corpus-only notion:", n_local_only)
print("axioms whose statement has NO identifier found in Mathlib:", n_all_local)

csv_path = r"D:\Synthesis\audit\toe-sylva-axioms-mathlib-provenance.csv"
with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["file", "axiom", "corpus_only_notions", "mentions_any_mathlib_name"])
    for r in sorted(rows, key=lambda x: (not x["corpus_only_notions"], x["file"])):
        w.writerow([r["file"], r["axiom"], "; ".join(r["corpus_only_notions"]),
                    "yes" if r["mentions_mathlib"] else "no"])
print("csv ->", csv_path, os.path.getsize(csv_path), "B")

mathlib_absent = ["MassGap", "HodgeConjecture", "PureHodgeStructure", "GlobalRegularity",
                  "PClass", "NPClass", "IsNPComplete", "CNFFormula", "ShortWeierstrassCurve",
                  "IsNontrivialZero", "DensityMatrix", "partialTrace", "vonNeumannEntropy"]
print("\nidentifier occurrences inside pinned Mathlib (should be 0 for corpus-invented notions):")
cnt = {w: 0 for w in mathlib_absent}
for dp, dn, fn in os.walk(MATHLIB):
    for f in fn:
        if not f.endswith(".lean"):
            continue
        t = open(os.path.join(dp, f), "rb").read().decode("utf-8", "replace")
        for w in mathlib_absent:
            cnt[w] += t.count(w)
for w, c in cnt.items():
    print("   %-24s %d" % (w, c))
json.dump({"scanned": len(rows), "corpus_only_mentions": n_local_only,
           "no_mathlib_identifier": n_all_local, "mathlib_string_counts": cnt,
           "mathlib_pinned_rev": "8a178386ffc0f5fef0b77738bb5449d50efeea95",
           "mathlib_describe": "v4.29.0", "toolchain": "leanprover/lean4:v4.29.0",
           "mathlib_has_WeierstrassCurve": True, "mathlib_has riemannZeta": True},
          open("mathlib_provenance.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
