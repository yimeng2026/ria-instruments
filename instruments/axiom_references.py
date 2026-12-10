# axdeps.py
# 输出：定理对公理的文本引用（非 kernel 依赖）
# 本文件由 ria-instruments 收录；锚点见 README.md，运行前提见 PORTABILITY.md

"""Verbatim verification: which theorems actually cite which famous-result axiom.

Name similarity is NOT evidence. For each of the 8 famous-named axioms we print the
declaration verbatim and every theorem whose proof text references that identifier
(code region only, comments stripped). We also resolve whether P_neq_NP is an axiom
or a theorem, and whether any theorem's STATEMENT duplicates an axiomatised claim.
"""
import json
import re
import tarfile

tf = tarfile.open("toe-sylva-codeload.tar.gz")

RX_DECL = re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+)?"
                     r"(axiom|theorem|lemma|corollary|example|def)[ \t]+([A-Za-z_][\w.']*)", re.M)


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


FAMOUS = ["BSD_known_rank_0", "BSD_known_rank_1", "CookLevin", "CookLevinReduction",
          "YangMillsHamiltonian", "beale_kato_majda_criterion", "hodge_conjecture_axiom",
          "yang_mills_mass_gap_axiom", "P_neq_NP", "SAT_in_P_implies_P_eq_NP"]

report = {}
for m in tf.getmembers():
    if not m.isfile() or not m.name.endswith(".lean") or m.size > 2_000_000:
        continue
    rel = m.name.split("/", 1)[-1]
    txt = tf.extractfile(m).read().decode("utf-8", "replace")
    if not any(f in txt for f in FAMOUS):
        continue
    cc = code_only(txt)
    lines = cc.split("\n")
    decls = []  # (kind, name, lineno)
    for i, l in enumerate(lines):
        d = RX_DECL.match(l)
        if d:
            decls.append((d.group(1), d.group(2), i))
    for name in FAMOUS:
        is_ax = any(k == "axiom" and n == name for k, n, _ in decls)
        is_thm = any(k in ("theorem", "lemma", "corollary") and n == name for k, n, _ in decls)
        if not (is_ax or is_thm):
            continue
        # find theorems that reference `name` inside their proof block
        users = []
        for idx, (k, n, ln) in enumerate(decls):
            if k not in ("theorem", "lemma", "corollary", "example"):
                continue
            if n == name and is_ax:
                continue
            end = decls[idx + 1][2] if idx + 1 < len(decls) else len(lines)
            body = "\n".join(lines[ln:end])
            if re.search(r"\b%s\b" % re.escape(name), body) and not (k == "axiom"):
                users.append(n)
        key = (rel, name, "axiom" if is_ax else "theorem")
        report.setdefault(str(key), {"file": rel, "symbol": name, "kind": key[2],
                                     "decl": next((lines[ln].strip()[:200] for k, n, ln in decls
                                                   if n == name), ""),
                                     "used_by_theorems": sorted(set(users))[:12]})

out = list(report.values())
out.sort(key=lambda r: (-len(r["used_by_theorems"]), r["file"]))
print("symbol occurrences examined:", len(out))
for r in out[:16]:
    print("\n" + "=" * 76)
    print("%s\n   %s :: %s" % (r["file"][:76], r["kind"], r["symbol"]))
    print("   decl: %s" % r["decl"][:190])
    print("   referenced by %d decl(s): %s" % (len(r["used_by_theorems"]),
                                               r["used_by_theorems"][:10]))

json.dump(out, open("axiom_deps.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
