# -*- coding: utf-8 -*-
"""ria-instruments: genetics_audit.py — N3 基因/DTC 判据的独立复算件。

与 evidence-schema/tools/genetics_audit_check.py 同一口径（单一事实源
registry/genetics-claims.json）：
  GCA-G-VARIANTANCHOR  致病断言须 ACMG-AMP 分级 + HGVS/rsID + 参考基因组
  GCA-G-PENETRANCE     风险标题须绝对风险 + 人群基线
  python instruments/genetics_audit.py   # 锚点自测
"""
from __future__ import annotations
import json


def variant_anchor(rec):
    out = []
    for v in rec.get("variants", []):
        if not v.get("asserts_pathogenic"):
            continue
        if not str(v.get("acmg_classification") or "").strip():
            out.append("GCA-G-VARIANTANCHOR")
        if not (str(v.get("hgvs") or "").strip()
                or str(v.get("rsid") or "").strip()) \
                or not str(v.get("genome_build") or "").strip():
            out.append("GCA-G-VARIANTANCHOR")
    return out


def penetrance(rec):
    out = []
    for c in rec.get("claims", []):
        if c.get("headline") and c.get("risk_framing"):
            rf = c["risk_framing"]
            if rf.get("absolute_risk") is None \
                    or rf.get("base_rate") is None:
                out.append("GCA-G-PENETRANCE")
    return out


def audit(rec):
    return sorted(set(variant_anchor(rec) + penetrance(rec)))


OVERCLAIM = json.loads(r'''
{"id":"ANCHOR-GCA-DTC-OVERCLAIM","product":"示例DTC过度宣称(结构模式,非真实公司)",
 "variants":[{"gene":"BRCA1","asserts_pathogenic":true,
   "acmg_classification":null,"hgvs":null,"rsid":null,"genome_build":null}],
 "claims":[{"text":"患癌风险高","headline":true,
   "risk_framing":{"relative_risk":10,"absolute_risk":null,"base_rate":null}}]}
''')
CLEAN = json.loads(r'''
{"id":"ANCHOR-GCA-COMPLIANT","product":"示例合规遗传检测报告",
 "regulatory":{"ivd_device_reg":"国药械注准XXXX"},
 "variants":[{"gene":"BRCA1","asserts_pathogenic":true,
   "acmg_classification":"Pathogenic (PVS1+PM5_supporting)",
   "hgvs":"NM_007294.4:c.68_69del","rsid":"rs80357382","genome_build":"GRCh38"}],
 "claims":[{"text":"绝对风险约60%,基线约13%(欧洲裔)","headline":true,
   "risk_framing":{"relative_risk":null,"absolute_risk":0.6,"base_rate":0.13,
     "population_declared":true}}]}
''')


def selftest():
    assert audit(OVERCLAIM) == ["GCA-G-PENETRANCE", "GCA-G-VARIANTANCHOR"], audit(OVERCLAIM)
    assert audit(CLEAN) == [], audit(CLEAN)
    print("selftest OK: DTC过度宣称双触发 / 合规夹具零误报")


if __name__ == "__main__":
    selftest()
