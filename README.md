# ria-instruments

Research Integrity Assessment（RIA）的**复算脚本**。本仓存在的理由是一条我们自己立的规矩：

> 计数是 kernel facts，不得手写（generate-don't-author）。
> 那么**生成计数的脚本必须与计数一起可取**。

`evidence-schema` 里发布的每个数字（`reports/*.json`、`docs/3x-*.md`、`registry/*.json`）都应能在本仓
找到产生它的脚本、输入锚点与已知陷阱。没有脚本支撑的数字一律标 `hand-authored`，不得进入判决依据。

## 脚本清单

| 文件 | 产出/作用 | 服务的产物 |
|---|---|---|
| `identify_roots.py` | 证明 41,947 的来源：本地三棵树实为混合目录（含 academic/ papers/ archive/ 与 vendored Mathlib），三棵树给出三组不同值 | docs/34 / docs/36 |
| `recount_local_trees.py` | 对三棵本地树分别统计 marker（词级 vs 代码区），得到 sorry 41,482/41,947/41,966、代码区 177/531/571 —— 证明旧数不绑定 commit | docs/34 / docs/36 |
| `toe_sylva_markers.py` | 从指定 commit 的 tarball 计算 22,453 个 .lean 的 marker（词级/代码区），产出 reports/toe-sylva-markers-*.json | docs/34 / docs/36 |
| `corpus_scale.py` | 同一归档上的规模与密度：22,453 文件 / 3,173,765 行 / 648,670 声明行（旧宣称 26,892,120 虚高 ~41x） | docs/34 / docs/36 |
| `axiom_vacuity.py` | 解释 263 与 260 的差额（3 行位于块注释内）并扫描空虚前提 | docs/34 / docs/36 |
| `axiom_enumerate.py` | 260 条公理的逐文件计数与 200 个唯一名；occurrences 之和自洽校验；产出 reports/toe-sylva-axioms-*.json | docs/34 / docs/36 |
| `axiom_classify.py` | 按**陈述文本**（非标识符）分桶：10 著名未解 / 24 已知定理 / 37 物理 / 62 存在性 / 127 未归类 | docs/34 / docs/36 |
| `axiom_references.py` | 哪些定理在证明体文本里引用了这些公理（文本层，非 kernel 依赖） | docs/34 / docs/36 |
| `mathlib_index.py` | 对被钉住的 mathlib checkout 建声明名索引（122,917 个 theorem/lemma 名） | docs/34 / docs/36 |
| `axiom_object_provenance.py` | 标注每条公理陈述里的标识符来自 Mathlib / 仅语料 / 两者皆无 | docs/34 / docs/36 |
| `mathlib_provenance.py` | 量化：186/260 含仅语料定义的概念；115/260 完全不见于 Mathlib；产出 provenance CSV | docs/34 / docs/36 |
| `mathlib_name_check.py` | 逐名核验 MassGap / HodgeConjecture / IsNPComplete / ShortWeierstrassCurve 等在 Mathlib 中出现 0 次 | docs/34 / docs/36 |
| `mathlib_concept_probe.py` | 确认 Mathlib v4.29.0 **没有** NP 完全性 / NS / YM / BSD 形式化（故语料自建词汇本身不构成过错） | docs/34 / docs/36 |
| `mathlib_weierstrass.py` | Mathlib 有 WeierstrassCurve 而无 ShortWeierstrassCurve | docs/34 / docs/36 |
| `seiberg_witten_counts.py` | 正面锚点 RP-SW-LEAN-2026 的代码区统计（sorry=0、8 条具名公理、#print axioms 103） | docs/34 / docs/36 |
| `seiberg_witten_axioms.py` | 逐条读出那 8 条公理的声明现场、文献引用与 (NOT VERIFIED) 标注 | docs/34 / docs/36 |
| `seiberg_witten_golden_trace.py` | 验证 golden trace 存在且为生成物，并查出证书只覆盖 8 条中的 6 条 | docs/34 / docs/36 |

## 锚点

- 被审对象：`yimeng2026/TOE-SYLVA @ dfc8b037475d0487c2966b3afd03f0c473cb9f10`
- 可复现锚点：**manifest root** `d4a594af43daf66128764f2b37407be3e176a9882c8ae7046cf103b454210db9`
  （sha256 over sorted `path\0sha256(file)`；GitHub 同一 commit 的 tarball **字节随端点不同**，
  故不可用归档 digest 作锚）
- 正面锚点：`mrdouglasny/seiberg-witten @ 57293619a0d508fb8d46a40aadcf8954b53bdd3e`
- 对照库：`mathlib @ 8a178386ffc0f5fef0b77738bb5449d50efeea95`（`v4.29.0`），工具链 `leanprover/lean4:v4.29.0`

## 这些脚本反复踩到、并已固化为规则的坑

1. **剥注释**：`sorry`、`axiom` 的朴素词统计会把文档串里的「no `sorry`」和块注释中的示例算进去
   （TOE-SYLVA 的 sorry：词级 5,749 vs 代码区 571；公理：263 vs 260）。
2. **`re.M`**：行首锚定 `^` 不加 `re.M` 只匹配整串偏移 0 —— 我曾因此把 260 条公理数成 0，
   并据此发出了一个错误的"撤销指控"。
3. **绑定变量的声明形式**：`axiom X (a : A) : C` 与 `axiom X {u : V} : C` 要求匹配模式允许
   `(`、`{`、换行，否则漏检。
4. **不绑定 commit 的工作副本**：任何数字若来自本地目录（`.lake`、`archive/`、多份副本），
   一律视为不可复现，改为从指定 commit 的归档计算。
5. **写后回读**：向 GitHub 提交后必须重新取回远端字节并断言标记；`0 validation errors` 不是
   写入成功的证据（空 diff 天然为 0）。

## 用法

```bash
# 复算 TOE-SYLVA marker（需要网络；仓库为 public，无需 token）
python instruments/toe_sylva_markers.py
# 复算规模/密度
python instruments/corpus_scale.py
# 公理枚举与分桶
python instruments/axiom_enumerate.py
python instruments/axiom_classify.py
python instruments/mathlib_provenance.py     # 需要本地 mathlib checkout
```

校验已发布产物哈希：`evidence-schema` 的 `tools/provenance_check.py`（另有 `--recount` 在 CI 中复算）。


## 自检与可移植性

- 本仓所有已发布数字都可离线复算；共享仪器在 `instruments/lib.py`。
- CI 每次跑 `python instruments/lib.py`（回归自测，覆盖本项目真实犯过的 5 类错）与 `compileall`。
- 误差界、运行前提与凭据策略见 **PORTABILITY.md**（要点：未闭合块注释仅 8 个文件，
  故 `sorry` 真值区间 [571, 579]，`axiom` 260 为准确值）。

## 🔗 关联项目

| 项目 | 关系 |
|---|---|
| [evidence-schema](https://github.com/yimeng2026/evidence-schema) | 复算脚本服务对象 |
| [garden-meta-audit](https://github.com/yimeng2026/garden-meta-audit) | 复算脚本服务对象 |

**完整目录**：[garden-index](https://github.com/yimeng2026/garden-index)
