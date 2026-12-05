# 实现口径差异声明表 — 行动清单 03 / v0.2.0（2026-12-04）

> **性质**：本表记录**实现与实现之间的口径差异**（`eval_smoke_v11` ↔ `purgedcv 1.0.4` ↔ `arch 9.0.0`
> ↔ `fin_audit/metrics.py`），**不是公式正确性证据**。
> **F1–F6 逐符号销案必须逐符号对一手原文，仍按排期独立触发，不因本表提前开门。**
> 所有读数由本轮机器产出；夹具 `seed=20261204, shape=(10,240)`，`S=4`。

## 1. 总表

| 项 | 封板件 `eval_smoke_v11` | 开源实现 | 本层 `metrics.py` | 读数 / 判定 |
|---|---|---|---|---|
| F-C 输出量 | `dsr_p = 1 − PSR`（**p 值**） | `purgedcv.deflated_sharpe_ratio` → **PSR 置信度** | `DSRReport.psr` + `.dsr_p_value` 双字段 | 互补量恒等式机器验证 `psr + dsr_p_value = 1.000000000000` |
| F-D 试验次数 | S1 注册 `dsr_N=12`（含 2 废弃）、`cscv_rows=10` | `effective_n_trials(trial_sharpes, method='autocorr')` → 10 | 三值并列 `n_naive / n_effective / cscv_rows` + 可比性脚注 | **不用单值覆盖注册口径**；废弃条目无 returns，进不了 trial Sharpe 序列 |
| ddof | `sharpe`: `np.std(ddof=1)`；`skew_kurt`: `(m**k).mean()` → ddof=0；`sr0`: `np.var(ddof=1)` | `purgedcv` 内部口径未逐行核对 | `DdofReport` 显式声明 `consistent=False` + `psr_moment_sensitivity()` 灵敏度诊断 | **不静默统一**（统一会改动封板读数）；归 F1/F2 待核 |
| F4/F5 SPA | 自写 `rc_spa_p(stat='rc'/'spa')`，单一口径 | `arch.bootstrap.SPA` → `lower / consistent / upper` 三档 | `SPAReport` 完整暴露三档 | 符号转换：`losses = -returns.T`；基准列从 `models` 剔除避免零方差 studentize 警告 |
| F3 PBO | `cscv_pbo` → `b=T//S`，`R[:, :S*b]` | `probability_of_backtest_overfitting` → `PBOResult(pbo, logits, slope, n_combos)` | `PBOReport` 输出 logits + **余数截断显式告警** + 并列 `sealed_pbo` | 见 §3 |
| CPCV | 无 | `CombinatorialPurgedCV(n_splits, n_test_groups, ...)` | `cpcv_folds()` 并断言折数 `= comb(n,k)` | 实测 `comb(6,2)=15` 折，`first train/test = 158/80` |

## 2. F-C 对拍读数（**同量纲、同方向，但数值不等**）

```
夹具 null     : sealed dsr_p(=1−PSR)=0.598239 | sealed PSR=0.401761
                purgedcv DSR(n=10)=0.403736   | purgedcv PSR(SR*=0)=0.992470
夹具 positive : sealed dsr_p(=1−PSR)=0.005960 | sealed PSR=0.994040
                purgedcv DSR(n=10)=0.994243   | purgedcv PSR(SR*=0)=1.000000
```

**判定**：`sealed PSR` 与 `purgedcv.deflated_sharpe_ratio` 差约 `0.002`，**不相等**。
二者 SR\* 构造不同：封板件用 `sr0(srs, N)` 的 Euler 加权分位数式（F2 待核），
purgedcv 按「N 次独立 trial 的最大 z」基准。本表**只声明差异，不裁定谁对**——
裁定权归 F 门一手原文销案。

`purgedcv.probabilistic_sharpe_ratio(R[0], 0.0)` 与 `sealed PSR` 也不是同一量：
前者基准 `SR*=0`，后者基准 `sr0(...)`。**不可混用**，这正是「双字段正名」要堵的坑。

## 3. F3 PBO 与余数截断

```
T=240, S=4  : remainder=0, 无告警 | sealed PBO=0.3333 / purgedcv=0.3333 (null)
                                   sealed PBO=0.0000 / purgedcv=0.0000 (positive)
T=243, S=4  : remainder=3, 触发 RuntimeWarning | 丢弃末尾 3 个 bar
```

**边界如实**：两实现在两个夹具上数值相等，但这是**离散支撑 / 阳性夹具饱和下的巧合**，
「相等 ≠ 验真」。封板件 `cscv_pbo` 用 `(order==best).argmax(0)` 的 v1.1 修正版，
purgedcv 用其自身 λ 定义；两者 λ 方向与分块聚合口径仍归 F3 逐符号待核。

## 4. SPA 三档

```
SPA(bench=losses[:,0], models=losses[:,1:], reps=200, bootstrap='stationary', studentize=True)
→ pvalues: Series{lower, consistent, upper}，均 ∈ [0,1]
```

本轮两个夹具实测：`{lower: 0.680, consistent: 0.790, upper: 0.815}` 与 `{0.71, 0.71, 1.0}`。
**不做三档排序的普遍断言**（观测到排序不等于恒成立）；测试只校验 keys 与值域。
`studentize` / `bootstrap` / `reps` 全部作为显式参数暴露，不硬编码在报告叙述里。

## 5. 封板件只读契约

- `metrics.py` 通过 `importlib` **只读导入** `01_SEALED_PROTOCOL/smoke/eval_smoke_v11.py`；
  只调用纯函数 `dsr_p / sr0 / sharpe / skew_kurt / psr_z / cscv_pbo`。
- **不调用** `check() / s1()..s8()`，避免污染模块级 `RESULTS`；测试断言 `RESULTS == []`。
- 封板件 17 个 `.py` 与历史 zip 逐字节对拍 **0 改动**（`guards.sealed_hashes_unchanged()`）。

## 6. 明确没做的

- ❌ F1–F6 逐符号对一手原文销案（Bailey & López de Prado 2014 / PBO JCF 2017 / White 2000 / Hansen 2005 / Politis-Romano 1994）；
- ❌ 用 `effective_n_trials` 覆盖 S1 注册双视图；
- ❌ 宣称 `purgedcv` / `arch` 与封板件「数值等价」；
- ❌ 改 `eval_smoke_v11.py` 或任何 `01_SEALED_PROTOCOL/` 文件一个字节；
- ❌ 真实行情 / 模型训练 / API / 可投稿结论。
