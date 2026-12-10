# golden.py
# 输出：golden trace 生成性与覆盖缺口
# 本文件由 ria-instruments 收录；锚点见 README.md，运行前提见 PORTABILITY.md

"""Two cheap, high-information checks.

(1) Their central assurance claim is 'generate-don't-author': the axiom counts come from a
    machine-generated golden trace, not typed by hand. Verify the trace exists and that its
    contents agree with what we computed from the sources (8 named axioms, physics-free).
(2) The audit cites an external format standard in math-commons/formalization-assurance.
    Verify that repo and file actually exist (if so, it is a reusable convention to adopt).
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


def get(u, raw=False):
    for i in range(6):
        try:
            r = requests.get(u, headers=H, timeout=150)
            if r.status_code in (403, 429) or r.status_code >= 500:
                time.sleep(8)
                continue
            return r
        except Exception:
            time.sleep(8)
    return None


print("=== (1) the golden trace ===")
for p in ["audit/axiom-report.txt", "audit/axiom_report.lean", "audit/gen_axiom_report.sh"]:
    r = get(API + "/repos/%s/contents/%s" % (R, requests.utils.quote(p, safe="")))
    ok = r is not None and r.status_code == 200
    print("%-34s %s" % (p, "EXISTS" if ok else "MISSING (%s)" % (None if r is None else r.status_code)))
    if ok and p.endswith(".txt"):
        txt = base64.b64decode(r.json()["content"]).decode("utf-8", "replace")
        open("axiom-report.txt", "w", encoding="utf-8").write(txt)
        print("   bytes:", len(txt), "| lines:", txt.count("\n"))
        names = sorted(set(re.findall(r"\bAX_[A-Za-z0-9_']+|periodRigidityAxiom|\blocalMonodromy\b", txt)))
        print("   non-std axiom names appearing in the golden trace:")
        for n in names:
            print("      ", n)
        print("   'standard-3' mentions:", txt.count("standard-3"))
        print("   'sorry' mentions:", txt.count("sorry"))
        print("   head:")
        for l in txt.split("\n")[:12]:
            print("     ", l[:150])

print("\n=== (2) the cited external standard ===")
for repo, path in [("math-commons/formalization-assurance", "AXIOM_AUDIT_FORMAT.md"),
                   ("math-commons/formalization-assurance", None)]:
    if path:
        r = get(API + "/repos/%s/contents/%s" % (repo, path))
        print("%s/%s ->" % (repo, path), None if r is None else r.status_code)
        if r is not None and r.status_code == 200:
            t = base64.b64decode(r.json()["content"]).decode("utf-8", "replace")
            open("AXIOM_AUDIT_FORMAT.md", "w", encoding="utf-8").write(t)
            print("   chars:", len(t))
            print(t[:1500])
    else:
        r = get(API + "/repos/" + repo)
        print(repo, "repo ->", None if r is None else (r.status_code,
              (r.json().get("description") or "")[:110] if r.status_code == 200 else ""))
