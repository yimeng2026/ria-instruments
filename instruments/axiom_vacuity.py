# vacuity.py
# 输出：263 与 260 的差额解释 + 空虚前提扫描
# 本文件由 ria-instruments 收录；锚点见 README.md，运行前提见 PORTABILITY.md

"""Vacuous-premise scan across all 260 axiom declarations + exact UTF-8 dumps of key sites."""
import io
import json
import re
import tarfile

tf = tarfile.open("toe-sylva-codeload.tar.gz")
RX_START = re.compile(r"^[ \t]*(?:private[ \t]+|protected[ \t]+)?axiom[ \t]+([A-Za-z_][A-Za-z0-9_.'’]*)")
DUMP = {
    "releases/src/Hodge.lean": ["hodge_conjecture_axiom"],
    "releases/src/Complexity.lean": ["yang_mills_mass_gap_axiom", "mass_gap_numerical"],
    "releases/src/NavierStokes.lean": ["sylva_ns_regularity", "GlobalRegularity"],
    "sylva_formalization/SylvaFormalization/SYLVA_ActuarialMath.lean": ["GaltonOxAccuracy"],
}
out = io.StringIO()
found = {"true_premise": [], "exists_true": [], "nonprop_conclusion": []}
total = 0

for m in tf.getmembers():
    if not m.isfile() or not m.name.endswith(".lean") or m.size > 2_000_000:
        continue
    rel = m.name.split("/", 1)[-1]
    raw = tf.extractfile(m).read().decode("utf-8", "replace").replace("\r\n", "\n")
    lines = raw.split("\n")
    for i, l in enumerate(lines):
        s = RX_START.match(l)
        if not s:
            continue
        total += 1
        # gather the declaration text until the next declaration or a blank line after ' :'
        chunk = [l]
        j = i + 1
        while j < len(lines) and j < i + 10:
            if RX_START.match(lines[j]) or re.match(r"^[ \t]*(theorem|lemma|def|example)[ \t]", lines[j]):
                break
            chunk.append(lines[j])
            if lines[j - 1].rstrip().endswith(":") and lines[j].strip():
                break
            j += 1
        text = "\n".join(chunk)
        nm = s.group(1)
        if re.search(r"[:(][ \t]*(?:[A-Za-z_.]*[ \t]+)?True\b", text) or re.search(r":\s*True\s*[\) ]", text):
            found["true_premise"].append((rel, nm))
        if re.search(r"∃[ \t]*\([^)]*\)[ \t]*,[ \t]*True\b", text) or re.search(r"Exists[ \t]*\([^)]*\)[ \t]*,[ \t]*True", text):
            found["exists_true"].append((rel, nm))
        # conclusion is a bare variable / non-Prop term:  '... -> Delta' or ': Delta' style tail
        tail = text.rstrip().split("\n")[-1].strip()
        if re.search(r"->\s*[A-Za-z_][\w.]*$", tail) and "Prop" not in text and \
                re.search(r"\(\s*\w+\s*:\s*(?:ℝ|Real|ℕ|Nat|String|Float)\s*\)", text):
            found["nonprop_conclusion"].append((rel, nm, tail[:90]))

    for key in DUMP:
        if rel.endswith(key):
            for sym in DUMP[key]:
                for k, ln in enumerate(lines):
                    if re.match(r"^[ \t]*(axiom|theorem|noncomputable def|def)[ \t]+%s\b" % re.escape(sym), ln):
                        out.write("\n### %s L%d\n" % (rel, k + 1))
                        for q in range(k, min(k + 7, len(lines))):
                            out.write("  L%-4d %s\n" % (q + 1, lines[q]))
                        break

print("axiom declarations seen:", total)
for k, v in found.items():
    print("\n%-22s occurrences=%d unique=%d" % (k, len(v), len(set((x[0], x[1]) for x in v))))
    for x in list(dict.fromkeys(v))[:14]:
        print("   ", x[0][:64], "::", x[1])
open("axiom_key_sites.txt", "w", encoding="utf-8").write(out.getvalue())
json.dump({k: [list(x) for x in dict.fromkeys(v)] for k, v in found.items()},
          open("axiom_vacuity.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\nkey-site dump written: axiom_key_sites.txt (%d chars)" % len(out.getvalue()))
