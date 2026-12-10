# 可移植性与已知误差界

## 运行前提

- 所有被审计仓库均为 **public**：`instruments/lib.py` 的 `fetch_archive` 不需要凭据；
  若设置了环境变量 `GITHUB_TOKEN`，会自动附带以提高速率限制。**仓库里不含任何密钥。**
- 旧脚本中曾硬编码 `C:\Users\...\.git-credentials` 与本机目录树；
  这些脚本保留原样作为**取证记录**（它们证明旧数字来自混合目录），
  新代码请改用 `lib.fetch_archive(repo, commit, cache=...)`。
- 需要本地目录树的取证脚本：`identify_roots.py`、`recount_local_trees.py`（改路径常量即可复用）。
- 需要本地 mathlib checkout 的脚本：`mathlib_index.py`、`mathlib_provenance.py`、
  `mathlib_name_check.py`、`mathlib_concept_probe.py`、`mathlib_weierstrass.py`
  （对 `8a178386…` / `v4.29.0` 那一份，`git rev-parse HEAD` 已验证与 lakefile 钉住的 rev 一致）。

## 自检（CI 每次跑）

```bash
python instruments/lib.py        # 期望 selftest: PASS, exit 0
```

自测覆盖本项目真实犯过的错：
1. 行首锚定必须跨行生效（漏 `re.M` 曾把 260 条公理数成 0）；
2. 注释/文档串里的 `sorry` 不得计入证明债，代码区的必须计入；
3. 各种绑定变量写法 `axiom X {u : T}`、`axiom X (a : A) : C`、跨行 `axiom X\n  (a : A) : C` 都要命中；
4. `opaque` 不带冒号的形式要命中；
5. **未闭合 `/-` 必须被检出**（它会把文件后半段静默当成注释）。

## 已量化的误差界（TOE-SYLVA @ dfc8b03747）

| 项 | 值 |
|---|---|
| 存在未闭合块注释的文件 | **8 / 22,452（0.04%）** |
| 因此可能被低估的 `sorry` | ≤ **8** ⇒ 代码区真值区间 **[571, 579]** |
| 因此可能被低估的 `axiom` | **0** ⇒ **260 为准确值** |

另有两条**口径**说明（不是误差）：
- 词级统计包含注释：`sorry` 5,749、`axiom` 263（差 3 行全在块注释内）；
- 规模/声明数若不剔除 vendored Mathlib 会虚高（旧值 142,037 / 26,892,120 即属此类）。

## 独立复现

`lib.py` 是对同一 commit 归档的**第二次独立实现**，其结果与首轮脚本逐项一致
（5,749/571、223/200、263/260、43/35），这条交叉验证已记录在 `evidence-schema` 的产物里。
