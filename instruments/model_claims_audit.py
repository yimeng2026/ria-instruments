# -*- coding: utf-8 -*-
"""ria-instruments: model_claims_audit.py — 模型主张三判据的独立复算件。

与 evidence-schema/tools/model_claims_check.py 同一判据口径（单一事实源为
registry/model-claims.json），本件为可移植复算与自测：
  python instruments/model_claims_audit.py            # 跑锚点自测
锚点：Sage-Med-Preview（三判据全触发）/ DAMO RADAR（零误报）/ VCC2026（分解不误伤）。
"""
from __future__ import annotations

import json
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


def audit(rec):
    return sorted(set(bench_leak(rec) + headline_decomp(rec) + license_ok(rec)))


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


def selftest():
    assert audit(SAGE_MED) == ["RIA-J-BENCHLEAK", "RIA-J-HEADLINE",
                               "RIA-J-LICENSE"], audit(SAGE_MED)
    assert audit(RADAR) == [], audit(RADAR)
    assert audit(VCC) == [], audit(VCC)
    print("selftest OK: sage-med 全触发 / radar 零误报 / vcc 分解不误伤")


if __name__ == "__main__":
    selftest()
