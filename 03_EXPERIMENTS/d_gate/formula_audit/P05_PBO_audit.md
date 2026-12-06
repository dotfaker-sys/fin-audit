# P0-5 销案文件（二）：PBO（Probability of Backtest Overfitting, CSCV）四对拍

> 状态：**实现级对拍完成 + 一手原文核对完成（散文逐字 + 方向性实证实验）**——F 门状态升级待人工复核（本文件不改动 GATE_STATES 常量）。
> 对拍对象：`fin_audit/metrics.py::pbo_report`（封板件 `cscv_pbo` + `purgedcv` 并列）；读数出处：v2 `audit.F.pbo = 1/6`（v3 经回归锚输入逐位一致）。
> 核对日期：2026-12-06。

## 0. 一手原文来源与版本申报

- 核对版本：Bailey, D. H., Borwein, J. M., López de Prado, M., & Zhu, Q. J., **"The Probability of Backtest Overfitting"**（作者官网 `davidhbailey.com/dhbpapers/backtest-prob.pdf`，封面标注 "February 27, 2015 / Revised version: February 2015" 工作稿）。
- **版本差异申报（如实）**：正式发表版为 Journal of Computational Finance 20(4) (2017)，**在付费墙内，本轮未逐字核对**。公式内容按作者官网工作稿核对；工作稿→JCF 终版若有措辞/公式微调，未验证（残留限制 §5）。
- 核对方式：正文文本层提取（64,559 字符全文，公式符号该版**可提取**——与 DSR 论文不同）；§2(f)(g) 与 §3.1 逐字引用如下。

## 1. 原文逐字引用

### 1.1 CSCV logit 定义（§2(f)(g)，文本层逐字）

> "f) Define the relative rank of r̄ᶜ_{n*} by ω̄ᶜ := r̄ᶜ_{n*}/(N + 1) ∈ (0, 1). This is the relative rank of the OOS performance associated with the strategy chosen IS. If the strategy optimization procedure is not overfitting, we should observe that r̄ᶜ_{n*} systematically outperforms OOS…"

> "g) We define the logit λᶜ = ln( ω̄ᶜ / (1−ω̄ᶜ) ). High logit values imply a consistency between IS and OOS performances, which indicates a low level of backtest overfitting."

### 1.2 PBO 定义与估计量（§3 Overfit statistics / §3.1，文本层逐字）

> "1. Probability of Backtest Overfitting (PBO): The probability that the model configuration selected as optimal IS will underperform the median of the N model configurations OOS."

> "The PBO defined in Section 2.1 may now be estimated using the CSCV method with φ = ∫_{−∞}^{0} f(λ)dλ. This represents the rate at which optimal IS strategies underperform the median of the OOS trials."

> "If the backtest is truly helpful, the optimal strategy selected IS should outperform most of the N trials OOS. That is the case when λᶜ > 0. For φ ≈ 0, a low proportion of the optimal IS strategy outperformed the median of trials in most of the testing sets indicating no significant overfitting."

### 1.3 频率分布定义（式 2.4）

> "f(λ) = Σ_{c∈CS} χ{λ}(λᶜ) / #(CS)"

## 2. 实现↔原文逐符号对照

| 原文 | 实现 | 判定 |
|---|---|---|
| S 个等长子块、C(S, S/2) 组合（S=4 → 6 组合） | `pbo_report`/`purgedcv` 按 n_splits=S 分块组合 | ✓ |
| ω̄ᶜ = 相对排名/(N+1)，λᶜ = ln(ω̄/(1−ω̄)) | logit 计算（λ>0 = IS 最优跑赢中位数） | ✓（见 §3 方向实验） |
| **PBO = #{λᶜ ≤ 0}/#(CS)**（= ∫_{−∞}^0 f(λ)dλ = 跑输中位数比例） | `pbo.pbo`（两实现同向） | ✓（见 §3） |
| λᶜ > 0 = 一致性好（低过拟合） | 方向实验钉死（§3） | ✓ |

### 2.1 审计文件旧公式笔误修正记录（重要）

本文件 v1 版 §1 曾写：**"PBO = #{λ : λ* ≥ 0} / 组合数"——此为文档符号方向笔误**。原文（§3.1 逐字）与实现（§3 方向实验）均为 **λ ≤ 0 侧 = 跑输中位数 = 过拟合**；实现约定 λ>0 = 跑赢（方向实验实验 1：好模型 logit=+1.099、PBO=0）。**修正不影响任何已记录读数**（读数本身从未依赖此行文字），但 F 门逐符号销案以本节为准。

## 3. 方向性实证实验（不依赖排名约定的行为级验证）

脚本：`_tmp_pbo_direction.py`（读数抄录）：

| 实验 | 设计 | 本层(purgedcv) | 封板 cscv_pbo | 判定 |
|---|---|---|---|---|
| 实验 1 真技能 | 模型 A 全期 μ=+0.02 低噪，B/C 纯噪声 | logits 全 +1.099，**PBO=0.0000** | **PBO=0.0000** | ✓ 正确方向 |
| 实验 2 构造性过拟合 | 4 模型块级常量±1+小噪，IS 最优必 OOS 垫底 | logits 全 −0.405/−1.386，**PBO=1.0000** | **PBO=1.0000** | ✓ 正确方向 |

（实验 2 首版用无噪声块常量，Sharpe 分母为 0 → 排名 NaN 退化——已修正为加噪版；该失败版证明 CSCV 管线对退化输入的行为，如实记录。）

**结论**：两实现读数 = 「IS 最优跑输 OOS 中位数」比例 = 论文 φ = ∫_{−∞}^0 f(λ)dλ 的行为等价物，含符号方向。

## 4. S 敏感性实测（v1 遗留待办，本轮完成）

脚本：`_tmp_pbo_s_sens.py`（复用 v3 F 口径引擎重建 11×611 RT 矩阵；SR 回归锚 max diff = 1.166e-15 → PASS 后才出读数）：

| S | 组合数 | 截断余数 | 本层 pbo | 封板 pbo |
|---|---|---|---|---|
| 4（锚） | 6 | 3 bar | **0.166667 = 1/6 ✓ 复现 v2** | 0.666667 |
| 6 | 20 | 5 bar | 0.350000 | 0.950000 |
| 8 | 70 | 3 bar | 0.371429 | 0.985714 |

**判读**：
1. S=4 精确复现 v2 锚点 1/6。
2. 本层读数 S=6/8 均 **< 0.5** ⇒ 「F 口径策略族非过拟合主导」结论对 S 稳定（不翻转）。
3. **封板实现平行读数显著偏高且随 S 放大**（0.667→0.950→0.986）。方向实验已证明两实现语义方向一致，分歧在**水平层**（封板件截断 T→S·b + 排名并列/阈值侧处理差异）。按分层读数纪律：对外结论用本层（purgedcv）读数并列申报封板读数差异；**不得只引用封板值宣称过拟合、也不得只引用本层值隐瞒分歧**。
4. T=611 对 4/6/8 均有余数（3/5/3 bar），截断告警全触发并显式化（`pbo_report` 截断警告字段）。

## 5. 处置与剩余待办

- 实现级对拍：**完成**；一手原文核对：**完成**（工作稿版）；S 敏感性：**完成**（§4）
- 残留限制（如实）：① JCF 20(4) 2017 终版在付费墙内未逐字核对——若终版与工作稿公式有微调，未验证；② 封板↔本层水平分歧未销案（已在 §4 显式申报，属两实现并列读数纪律范围）
- **F 门状态升级建议**：PBO 项可升级为「实现级 + 原文级一致（工作稿版）+ S 敏感性完成」；GATE_STATES/STATUS.md 措辞升级**待人工复核**后执行
