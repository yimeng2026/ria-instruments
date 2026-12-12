# -*- coding: utf-8 -*-
"""ria-instruments: model_claims_audit.py — 模型主张判据的独立复算件。

与 evidence-schema/tools/model_claims_check.py 同一判据口径（单一事实源为
registry/model-claims.json），本件为可移植复算与自测（确定性子集，不含需联网
url_verify 的 RIA-J-ANCHOR）：
  python instruments/model_claims_audit.py            # 跑锚点自测
判据：BENCHLEAK / HEADLINE / LICENSE / JUDGECONFLICT / ENDPOINT。
锚点：Sage-Med-Preview（三判据全触发）/ RADAR（零误报）/ VCC（分解不误伤）/
      未来医生 MedGPT（裁判冲突+替代终点双触发）。
"""
from __future__ import annotations

import json
import re
import sys

THRESHOLD = 0.5


def bench_leak(rec):
    declared = (rec.get("evaluation") or {}).get(
        "leakage_screening", {}).get("declared")
    out = []
    for c in rec.get("claims", []):
        if c.get("headline") and c.get("public_benchmark_avg") and declared is not True:
            out.append("RIA-J-BENCHLEAK")
    return out


def headline_decomp(rec):
    out = []
    for c in rec.get("claims", []):
        ma = c.get("margin_ablation") or {}
        base = ma.get("avg_margin") or 0
        for ab in ma.get("ablations", []):
            m2 = ab.get("margin")
            if base and m2 is not None:
                share = 1.0 - m2 / base
                if share > THRESHOLD and not ma.get(
                        "decomposition_declared_in_headline", False):
                    out.append("RIA-J-HEADLINE")
            break
    return out


def license_ok(rec):
    rel = rec.get("release") or {}
    openish = rel.get("claims_open",
                      bool(rel.get("weights_url") or rel.get("code_url")))
    if openish and not str(rel.get("license") or "").strip():
        return ["RIA-J-LICENSE"]
    return []


_FAMILY_ALIASES = {
    "chatgpt": "gpt", "openai": "gpt", "gpt": "gpt",
    "claude": "claude", "anthropic": "claude", "opus": "claude", "sonnet": "claude",
    "gemini": "gemini", "gemma": "gemini", "google": "gemini",
    "llama": "llama", "meta": "llama", "qwen": "qwen", "ernie": "ernie",
    "deepseek": "deepseek", "mistral": "mistral", "cohere": "cohere",
}
_ALIAS_KEYS = sorted(_FAMILY_ALIASES, key=len, reverse=True)


def _family(name):
    n = str(name).lower()
    for k in _ALIAS_KEYS:
        if k in n:
            return _FAMILY_ALIASES[k]
    return None


def _ver(name):
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def judge_conflict(rec):
    ev = rec.get("evaluation") or {}
    judges = ev.get("judges") or []
    compared = ev.get("compared_models") or []
    if not judges or not compared or ev.get("judge_independence_declared"):
        return []
    cver = {_ver(m) for m in compared}
    cfam = {f for f in (_family(m) for m in compared) if f}
    for j in judges:
        if _ver(j) in cver or (_family(j) and _family(j) in cfam):
            return ["RIA-J-JUDGECONFLICT"]
    return []


def endpoint_surrogate(rec):
    for c in rec.get("claims", []):
        if c.get("headline") and c.get("superior_to_humans"):
            ep = c.get("endpoint") or {}
            if ep.get("type") == "surrogate" and not ep.get("surrogate_declared"):
                return ["RIA-J-ENDPOINT"]
    return []


def trust_chain(rec):
    dtc = rec.get("data_trust_chain") or {}
    if dtc.get("mismatches") and not dtc.get("reconciled", False):
        return ["RIA-J-TRUSTCHAIN"]
    return []


def audit(rec):
    return sorted(set(bench_leak(rec) + headline_decomp(rec) + license_ok(rec)
                      + judge_conflict(rec) + endpoint_surrogate(rec)
                      + trust_chain(rec)))


# 锚点（与 evidence-schema 同步；来源核实 2026-12-12）
SAGE_MED = json.loads(r'''
{"id":"ANCHOR-SAGEMED","product":"Sage-Med-Preview",
 "release":{"claims_open":true,"weights_url":"hf","license":null},
 "evaluation":{"leakage_screening":{"declared":false}},
 "claims":[{"text":"31 项公开基准均分 58.26 开源第一","headline":true,
   "public_benchmark_avg":{"n_benchmarks":31,"score":58.26},
   "margin_ablation":{"avg_margin":6.48,
     "ablations":[{"remove":"腹腔镜+耳镜任务","margin":1.6}],
     "decomposition_declared_in_headline":false}}]}
''')
RADAR = json.loads(r'''
{"id":"ANCHOR-RADAR","product":"DAMO RADAR",
 "release":{"claims_open":true,"code_url":"gh","license":"CC BY-NC-SA 4.0"},
 "evaluation":{"leakage_screening":{"declared":true}},
 "claims":[{"text":"expert-level abdominal CT；自标 research only","headline":true}]}
''')
VCC = json.loads(r'''
{"id":"ANCHOR-VCC","product":"CellularAI (VCC2026)",
 "release":{"claims_open":true,"code_url":"gh","license":"see repo"},
 "evaluation":{"leakage_screening":{"declared":true}},
 "claims":[{"text":"综合 0.4399，六项分解并列","headline":true,
   "public_benchmark_avg":{"n_benchmarks":6,"score":0.4399},
   "margin_ablation":{"avg_margin":0.05,"ablations":[],
     "decomposition_declared_in_headline":true}}]}
''')


MEDGPT = json.loads(r'''
{"id":"ANCHOR-MEDGPT","product":"未来医生 MedGPT (Future Doctor, 2026-11)",
 "release":{"claims_open":false},
 "evaluation":{"judges":["GPT-5.5","Claude Opus 4.7","Gemini 3.1 Pro"],
   "compared_models":["GPT-5.4","Claude Opus 4.7","Gemini 3.1 Pro"],
   "judge_independence_declared":false},
 "claims":[{"text":"88:12 战胜 250 名三甲医生","headline":true,
   "superior_to_humans":true,
   "endpoint":{"type":"surrogate","surrogate_declared":false}}]}
''')


def selftest():
    assert audit(SAGE_MED) == ["RIA-J-BENCHLEAK", "RIA-J-HEADLINE",
                               "RIA-J-LICENSE"], audit(SAGE_MED)
    assert audit(RADAR) == [], audit(RADAR)
    assert audit(VCC) == [], audit(VCC)
    assert audit(MEDGPT) == ["RIA-J-ENDPOINT", "RIA-J-JUDGECONFLICT"], audit(MEDGPT)
    hx = json.loads(r'''
    {"id":"ANCHOR-HXJK","product":"广东和信健康 IVD(NMPA 2024第15号)",
     "release":{"claims_open":false},
     "claims":[{"text":"有效性/注册","headline":true}],
     "data_trust_chain":{"mismatches":["汇总表检测时间≠原始仪器记录","报告鉴定结果≠原始文件"],
       "reconciled":false}}
    ''')
    clean = json.loads(r'''
    {"id":"ANCHOR-TRUSTCLEAN","product":"x","release":{"claims_open":false},
     "claims":[{"text":"有效性","headline":true}],
     "data_trust_chain":{"mismatches":[],"reconciled":true}}
    ''')
    assert audit(hx) == ["RIA-J-TRUSTCHAIN"], audit(hx)
    assert audit(clean) == [], audit(clean)
    print("selftest OK: sage-med全触发 / radar·vcc零误报 / medgpt双触发 / hxjk信任链触发+clean零误报")


if __name__ == "__main__":
    selftest()
