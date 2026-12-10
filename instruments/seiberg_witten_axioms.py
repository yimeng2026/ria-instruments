// axclass.py
// 输出：逐条读出 8 条公理的声明现场、文献引用与 (NOT VERIFIED) 标注
// 本文件由 ria-instruments 收录；锚点见 README.md

"""Classify the 8 axiom declarations: classical mathematics vs physics assumptions.

Reads the declaration site with surrounding context, plus the repo's own AXIOM_AUDIT.md,
and cross-checks that each claimed axiom really is an `axiom` keyword declaration.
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
ctx = json.load(open("sw_verify_context.json", encoding="utf-8"))


def raw(path):
    for i in range(6):
        try:
            r = requests.get(API + "/repos/%s/contents/%s" % (R, requests.utils.quote(path, safe="")),
                             headers=H, timeout=150)
            if r.status_code in (403, 429) or r.status_code >= 500:
                time.sleep(8)
                continue
            if r.status_code != 200:
                return None
            return base64.b64decode(r.json()["content"]).decode("utf-8", "replace")
        except Exception:
            time.sleep(8)
    return None


cache = {}
for f, names in ctx["axioms"].items():
    if f not in cache:
        cache[f] = raw(f)
    txt = cache[f]
    lines = txt.replace("\r\n", "\n").split("\n")
    for n in names:
        hit = [i for i, l in enumerate(lines)
               if re.match(r"^\s*(?:private\s+|protected\s+)?axiom\s+%s\b" % re.escape(n), l)]
        print("\n" + "=" * 78)
        print("%s :: %s   (line %s)" % (f, n, hit[0] + 1 if hit else "NOT AN axiom KEYWORD"))
        if not hit:
            for i, l in enumerate(lines):
                if re.search(r"\b%s\b" % re.escape(n), l) and re.search(r"^\s*(def|abbrev|structure|theorem|axiom)", l):
                    print("   actual decl:", l.strip()[:150])
                    break
            continue
        i = hit[0]
        # signature line + type continuation
        block = []
        j = i
        while j < len(lines) and j <= i + 6:
            block.append("   L%-4d %s" % (j + 1, lines[j][:160]))
            if j > i and re.match(r"^\s*\S", lines[j]) and not lines[j].startswith("  "):
                break
            j += 1
        print("\n".join(block))
        # nearest preceding docstring / comment block
        k = i - 1
        comments = []
        while k >= 0 and len(comments) < 6:
            s = lines[k].strip()
            if s.startswith("--") or s.startswith("-/") or s.startswith("/-") or (s and not s.startswith("def")
                                                                                   and not s.startswith("theorem")):
                comments.insert(0, "   ctx L%-4d %s" % (k + 1, s[:150]))
                if s.startswith("/-") or (k > 0 and lines[k - 1].strip().startswith("--")):
                    pass
            else:
                break
            k -= 1
        print("\n".join(comments[-5:]))

print("\n" + "#" * 78)
print("# the repo's own AXIOM_AUDIT.md")
print("#" * 78)
au = raw("AXIOM_AUDIT.md")
if au:
    print("chars:", len(au))
    print(au[:3200])
json.dump({"audit_md_len": len(au or "")}, open("sw_audit_len.json", "w"))
