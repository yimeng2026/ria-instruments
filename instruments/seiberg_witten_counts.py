// verify_sw2.py
// 输出：正面锚点的代码区统计（sorry=0、8 条具名公理、#print axioms 103）
// 本文件由 ria-instruments 收录；锚点见 README.md

"""Context-aware re-check of the sorry / postulate / axiom counts.

The naive word-count flagged 'sorry-free' as VIOLATED, but occurrences inside comments
and docstrings (e.g. "no `sorry`") are not proof holes. Only CODE-region hits count.
"""
import base64
import json
import re
import time

import requests

tok = open(r"C:\Users\一梦\.git-credentials", encoding="utf-8").read().split("@")[0].split("//")[1].split(":")[1]
H = {"Authorization": "Bearer " + tok, "User-Agent": "audit"}
API = "https://api.github.com"
R = "mrdouglasny/seiberg-witten"
tree = json.load(open("sw_tree.json", encoding="utf-8"))["paths"]
lean = [p for p in tree if p.endswith(".lean")]


def get(path):
    for i in range(6):
        try:
            r = requests.get(API + "/repos/%s/contents/%s" % (R, requests.utils.quote(path, safe="")),
                             headers=H, timeout=150)
            if r.status_code in (403, 429) or r.status_code >= 500:
                time.sleep(8)
                continue
            return r
        except Exception:
            time.sleep(8)
    return None


def code_regions(txt):
    """Yield (lineno, code_text) with block/line comments and string contents removed."""
    out = []
    depth = 0
    for idx, raw in enumerate(txt.replace("\r\n", "\n").split("\n"), 1):
        buf, i = [], 0
        while i < len(raw):
            if depth:
                if raw.startswith("/-", i):
                    depth += 1
                    i += 2
                    continue
                if raw.startswith("-/", i):
                    depth -= 1
                    i += 2
                    continue
                i += 1
                continue
            if raw.startswith("/-", i):
                depth += 1
                i += 2
                continue
            if raw.startswith("--", i):
                break
            if raw[i] == '"':
                j = raw.find('"', i + 1)
                if j == -1:
                    break
                i = j + 1
                continue
            buf.append(raw[i])
            i += 1
        out.append((idx, "".join(buf)))
    return out


sorry_code, post_code, axioms, prose_hits = [], [], {}, []
for p in lean:
    r = get(p)
    if r is None or r.status_code != 200:
        print("  failed:", p)
        continue
    txt = base64.b64decode(r.json()["content"]).decode("utf-8", "replace")
    lines = txt.replace("\r\n", "\n").split("\n")
    for ln, code in code_regions(txt):
        if re.search(r"\bsorry\b", code):
            sorry_code.append((p, ln, code.strip()[:120]))
        if re.search(r"\bpostulate\b", code):
            post_code.append((p, ln, code.strip()[:120]))
    for m in re.finditer(r"^\s*(?:private\s+|protected\s+)?axiom\s+([A-Za-z_][\w.']*)", txt, re.M):
        # confirm the declaration line is code, not a comment
        ln = txt[:m.start()].count("\n") + 1
        if code_regions(txt)[ln - 1][1].strip().startswith(("axiom", "private axiom", "protected axiom")):
            axioms.setdefault(p, []).append(m.group(1))
    for i, l in enumerate(lines, 1):
        if re.search(r"\bsorry\b", l) and (l.strip().startswith("--") or "`sorry`" in l
                                           or "sorry-free" in l.lower()):
            prose_hits.append((p, i, l.strip()[:110]))

print("=== CODE-region counts (the honest ones) ===")
print("sorry in code      :", len(sorry_code))
for x in sorry_code[:10]:
    print("   ", x)
print("postulate in code  :", len(post_code))
for x in post_code[:10]:
    print("   ", x)
print("\nreal axiom declarations:", sum(len(v) for v in axioms.values()))
for f, v in axioms.items():
    print("   %-46s %s" % (f[:46], v))
print("\nprose/comment mentions of sorry (NOT proof holes):", len(prose_hits))
for x in prose_hits[:8]:
    print("   %-44s L%-4d %s" % (x[0][:44], x[1], x[2][:90]))

verdict = ("HOLDS" if not sorry_code else "VIOLATED (%d real sorry)" % len(sorry_code))
print("\nREADME 'sorry-free' claim ->", verdict)
json.dump({"sorry_code": sorry_code, "postulate_code": post_code, "axioms": axioms,
           "prose_mentions": prose_hits, "verdict": verdict},
          open("sw_verify_context.json", "w", encoding="utf-8"), indent=1)
