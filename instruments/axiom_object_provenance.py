// prov2.py
// 输出：标注每条公理陈述里的标识符来自 Mathlib / 仅语料 / 两者皆无
// 本文件由 ria-instruments 收录；锚点见 README.md

"""Same question, with comments stripped (the previous pass matched axiom-looking text inside
block comments, which is exactly the error we keep policing). Also verifies the claim that the
corpus defines its own `riemannZeta`, shadowing Mathlib's.
"""
import json
import os
import re
import tarfile

MATHLIB = r"D:\toe-sylva-final\sylva_formalization\SylvaFormalization\.lake\packages\mathlib\Mathlib"
RX_ANYDECL = re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+|noncomputable[ \t]+|partial[ \t]+)?"
                        r"(theorem|lemma|corollary|def|structure|abbrev|instance|class|inductive|example)"
                        r"[ \t]+([A-Za-z_][A-Za-z0-9_.']*)", re.M)
RX_AX = re.compile(r"^[ \t]*axiom[ \t]+([A-Za-z_][A-Za-z0-9_.']*)(?=[ \t]*[\(:])", re.M)
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_.']{2,}")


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


mld, mld_full = set(), set()
for dp, dn, fn in os.walk(MATHLIB):
    for f in fn:
        if not f.endswith(".lean"):
            continue
        try:
            t = open(os.path.join(dp, f), "rb").read().decode("utf-8", "replace")
        except Exception:
            continue
        for kind, nm in RX_ANYDECL.findall(code_only(t)):
            mld_full.add(nm)
            mld.add(nm.split(".")[-1])

tf = tarfile.open("toe-sylva-codeload.tar.gz")
repo_short, repo_full = set(), set()
shadow = {}
store = {}
for m in tf.getmembers():
    if not m.isfile() or not m.name.endswith(".lean") or m.size > 2_000_000:
        continue
    rel = m.name.split("/", 1)[-1]
    t = tf.extractfile(m).read().decode("utf-8", "replace")
    cc = code_only(t)
    loc = set()
    for kind, nm in RX_ANYDECL.findall(cc):
        loc.add(nm)
        loc.add(nm.split(".")[-1])
        repo_full.add(nm)
        repo_short.add(nm.split(".")[-1])
        s = nm.split(".")[-1]
        if s in mld:                      # declared in repo AND exists in Mathlib
            shadow.setdefault(s, []).append((rel, kind, nm))
    store[rel] = (cc, loc)

print("mathlib decl labels:", len(mld_full), "| repo decl labels:", len(repo_full))
overlap = sorted(set(shadow))
print("\nidentifiers the corpus RE-DECLARES that already exist in the pinned Mathlib:", len(overlap))
for s in overlap[:25]:
    kinds = sorted({k for _, k, _ in shadow[s]})
    files = sorted({f for f, _, _ in shadow[s]})
    print("   %-34s declared %s in %d file(s), e.g. %s" % (s, "/".join(kinds), len(files), files[0][:56]))

FAMOUS = ["hodge_conjecture_axiom", "yang_mills_mass_gap_axiom", "sylva_ns_regularity",
          "P_neq_NP", "CookLevin", "CookLevinReduction", "BSD_known_rank_0",
          "beale_kato_majda_criterion", "FirstFourZerosRH", "RH_statement"]
print("\n=== famous axioms, statements taken from the CODE REGION only ===")
found = {}
for rel, (cc, loc) in store.items():
    for m in RX_AX.finditer(cc):
        nm = m.group(1)
        if nm in FAMOUS and nm not in found:
            seg = cc[m.end():m.end() + 500]
            k = seg.find(":")
            if k == -1 or k > 400:
                continue
            stmt = re.sub(r"\s+", " ", seg[k + 1:].split("\n\n")[0])
            ids = [w for w in IDENT.findall(stmt)][:14]
            lab = {}
            for w in ids:
                s = w.split(".")[-1]
                tags = []
                if w in mld_full or s in mld:
                    tags.append("MATHLIB")
                if w in loc or s in loc:
                    tags.append("REPO")
                lab[w] = "+".join(tags) if tags else "-"
            found[nm] = {"file": rel, "stmt": stmt[:190], "labels": lab}
for nm in FAMOUS:
    if nm not in found:
        print("\n%-34s not found in code region (earlier hit was inside a comment)" % nm)
        continue
    v = found[nm]
    print("\n%-34s %s" % (nm, v["file"][:72]))
    print("   %s" % v["stmt"][:170])
    rep = {k: s for k, s in v["labels"].items() if "REPO" in s and "MATHLIB" not in s}
    print("   REPO-local notions: %s" % (list(rep)[:8] or "none"))
json.dump({"shadowed": {k: [list(x) for x in v[:3]] for k, v in shadow.items()},
           "famous": found}, open("famous_provenance2.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
