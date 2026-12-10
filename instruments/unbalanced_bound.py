"""Measure how much the published counts could be biased by unclosed block comments.

Run:  python instruments/unbalanced_bound.py <archive.tar.gz>
The instrument in lib.py strips /- -/ blocks; a file whose comment never closes hides
everything after the opener, biasing CODE counts downward. We count such files and bound the
effect instead of silently trusting the total.
"""
import json
import sys
import tarfile

sys.path.insert(0, ".")
from lib import MARKERS, code_only

ARCH = sys.argv[1] if len(sys.argv) > 1 else "toe-sylva-codeload.tar.gz"
tf = tarfile.open(ARCH)
lean = [m for m in tf.getmembers() if m.isfile() and m.name.endswith(".lean") and m.size <= 2_000_000]

unb, tot_word, tot_code = [], {k: 0 for k in MARKERS}, {k: 0 for k in MARKERS}
for m in lean:
    t = tf.extractfile(m).read().decode("utf-8", "replace")
    rep = {}
    cc = code_only(t, rep)
    if rep.get("unbalanced"):
        unb.append([m.name.split("/", 1)[-1], rep.get("final_depth")])
    for k, rx in MARKERS.items():
        tot_word[k] += len(rx.findall(t))
        tot_code[k] += len(rx.findall(cc))

out = {"files": len(lean), "unbalanced_files": len(unb), "samples": unb[:20],
       "word": tot_word, "code": tot_code}
print(json.dumps(out, ensure_ascii=False, indent=1))
json.dump(out, open("unbalanced.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
