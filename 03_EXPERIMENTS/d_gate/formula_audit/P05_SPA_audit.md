# P0-5 销案文件（三）：SPA（Hansen Superior Predictive Ability Test）四对拍

> 状态：**实现级对拍完成 + 一手原文核对完成（JBES 正式版全文逐符号）**——F 门状态升级待人工复核（本文件不改动 GATE_STATES 常量）。
> 对拍对象：`fin_audit/metrics.py::spa_hansen_report`（本项目自有严格 studentized 实现；封板件 `rc_spa_p` 与 arch `spa_report` 为并列参照）；读数出处：v2 `audit.F.spa_hansen`（v3 回归锚下输入逐位一致）。
> 核对日期：2026-12-06。

## 0. 一手原文来源与版本申报

- 核对版本：Hansen, Peter Reinhard, **"A Test for Superior Predictive Ability"**, *Journal of Business & Economic Statistics* 23(4) (October 2005) 365–380。DOI: 10.1198/073500105000000063。
- 获取：`https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Hansen.pdf`（382,192 字节）；提取文本含印刷页码页眉（"368 Journal of Business & Economic Statistics, October 2005"、"Hansen: A Test for Superior Predictive Ability 371"）⇒ 确认为 **JBES 正式发表版全文**，非工作稿。
- **版本勘误记录**：本文件 v1 曾把出处误写为 "Review of Economics and Statistics 87(2)"——**期刊/卷期错误，本轮已修正**为 JBES 23(4): 365-380（搜索核对：tandfonline.com/ubes20/23/4 目录页 + econpapers/ideas RePEc 条目一致）。
- 核对方式：全文文本层提取（85,304 字符，公式符号该版**大部分可提取**）；统计量与三档重中心化关键式逐字引用如下。

## 1. 原文逐字引用与实现对照

### 1.1 统计量（§2.1，正式版逐字）

> "Use the studentized test statistic,
> T^SPA_n ≡ max[max_{k=1,…,m} n^{1/2} d̄_k / ω̂_k, 0],
> where ω̂²_k is some consistent estimator of ω²_k ≡ var(n^{1/2} d̄_k)."

实现（`spa_hansen_report`）：`stud = sqrt(T)*dbar/om; V = float(max(stud.max(), 0.0))` ✓ **逐符号一致**（n↔T 记号差异无实质）。

### 1.2 consistent 档重中心化（§2.1 逐字）

> "we suggest the estimator μ̂ᶜ_k = d̄_k·1{n^{1/2} d̄_k/ω̂_k ≤ −√(2 log log n)}, k = 1,…,m, where 1{·} denotes the indicator function."

实现：`thresh = -sqrt(2.0*log(log(T))); mu_c = np.where(stud <= thresh, dbar, 0.0)` ✓ **逐符号一致**（含 ≤ 方向与 −√(2 log log n) 阈值）。原文 §2.4 给出重中心化的 LIL 依据（"P lim inf √n(d̄_k−μ_k)/ω_k = −√(2 log log n)"）。

### 1.3 lower/upper 档（§3，正式版逐字）

> "These are easily obtained using the 'estimators,' μ̂ᵗ and μ̂ᵘ, given by μ̂ᵗ_k ≡ min(d̄_k, 0) and μ̂ᵘ_k = 0, k = 1,…,m, where the latter yields the LFC-based test. It is simple to verify that μ̂ᵗ ≤ μ̂ᶜ ≤ μ̂ᵘ."

实现：`mu_l = np.minimum(dbar, 0.0); mu_u = np.zeros_like(dbar)` ✓ **逐符号一致**；Fᵗ ≤ Fᶜ ≤ Fᵘ 排序由 Theorem 2 给出，实现 p 值三档 lower ≤ consistent ≤ upper 同构。

### 1.4 ω̂² 估计量（§3，正式版逐字）

> "ω̂²_k ≡ γ̂₀,k + 2 Σ_{i=1}^{n−1} κ(n,i) γ̂_i,k, where γ̂_i,k ≡ n⁻¹ Σ_{j=1}^{n−i} (d_{k,j} − d̄_k)(d_{k,j+i} − d̄_k) … and the kernel weights (under the stationary bootstrap) are given by κ(n,i) ≡ ((n−i)/n)(1−q)^i + (i/n)(1−q)^{n−i}"

实现（`_omega2_stationary`）：`kappa = (1.0 - i/T)*(1-p)**i + (i/T)*(1-p)**(T-i)`，γ̂ 为 n⁻¹ 加权去均值自协方差 ✓ **逐符号一致**（T↔n、p↔q）。

### 1.5 stationary bootstrap 索引递推（§3，正式版逐字）

> "τ_{b,t} = ⌈n u_{b,t}⌉ if v_{b,t} < q; τ_{b,t−1} + 1 if v_{b,t} ≥ q（τ_{b,t−1} = n 时 τ_{b,t} ≡ 1）"

实现（`_stationary_idx_hansen`）：几何到达新块（p=1/ell，期望块长 ell）、新块起点均匀离散、环形回绕 `(st+run) % T` ✓ **语义一致**（起点 ⌈nu⌉ vs uniform{0..n−1} 同分布；q=1/ell 等价期望块长——论文允许 block length 随机化不同的实现自由度，如实注记）。

### 1.6 bootstrap p 值构造（§3 / Corollary 3 后逐字）

> "Z*_{k,b,t} ≡ d*_{k,b,t} − g_i(d̄_k), i = l, c, u … where gᵗ(x) = max(0, x), gᶜ(x) = x·1{x ≥ −√((ω̂²_k/n)·2 log log n)}, and gᵘ(x) = x."

> "T^SPA*_{b,n} = max{0, max_k n^{1/2} Z̄*_{k,b}/ω̂_k}"

实现：`Dc = d - dbar`（demeaned bootstrap）；`stat = np.maximum(np.sqrt(T)*(dmean + mu[None,:])/om[None,:], 0.0).max(axis=1)`；`pvals = (stat >= V).mean()` ✓ **逐符号一致**：
- i=l 档：gᵗ(d̄)=max(0,d̄) ⇒ Z̄* = dmean − max(0,d̄) = dmean + μ̂ᵗ ✓
- i=c 档：gᶜ 阈值 −√((ω̂²_k/n)·2 log log n) 与 μ̂ᶜ 的 stud ≤ −√(2 log log n) 判据**代数等价**（两边同乘 ω̂_k/√n）✓
- i=u 档：gᵘ(x)=x ⇒ Z̄* = dmean ✓
- p 值 = #{T* ≥ T^SPA}/B ✓（原式 "≥"）

### 1.7 arch 封装差异（沿用 F_GATE_SYMBOL_DIFF_v1.md A6a，原文级确认）

原文全文核对确认：arch 7.2.0 `spa_report` 统计量为**无 studentization 的裸 max d̄_k 重中心化版（Hansen 意义下的重中心化 White RC）**，非严格 T^SPA；本项目对外 SPA 读数用自有严格实现 `spa_hansen_report`，arch 读数并列保留。该差异声明与原文一致。

## 2. 假设与输入（v3 实测）

| 假设 | 核查 |
|---|---|
| stationary bootstrap 对日收益依赖结构近似 | 611 日、reps=400；读数为近似口径（原文 §3 明示 B 应增大到稳健） |
| 基准为非交易组合（bench_holdall 等权持有） | 如实标注，SPA 框架允许（原文 "model in a broad sense"） |
| ω̂² 为相合估计 | 核加权版 ✓（原文 §2.1 只要求相合；估计量选型属实现自由度） |

- v2 遗留读数：SPA consistent p=0.010（F 口径）；v3 回归锚输入逐位一致 ⇒ 可复算。

## 3. 处置与剩余待办

- 实现级对拍：**完成**；一手原文核对：**完成**（JBES 正式版全文，统计量/三档重中心化/ω̂² 核/bootstrap 递推/p 值构造五组公式逐符号一致）
- 残留限制（如实）：① 未做论文算例端到端复现（SPA 正文经验部分为通胀预测应用，无自包含数值算例可用；公式级逐符号核对已完成，DSR/PBO 两文的行为级验证模式不适用于本文）；② 行为级验证由既有机器测试覆盖（tests/test_f_gate_metrics.py 等回归）
- **F 门状态升级建议**：SPA 项可升级为「实现级 + 原文级一致（正式版逐符号）」；GATE_STATES/STATUS.md 措辞升级**待人工复核**后执行

## 4. P0-5 三份销案文件合并结论（v2 更新）

- **已完成**：DSR/PBO/SPA 三项实现级对拍；三篇一手原文核对（DSR：散文+页面图+算例 4 锚点复现 PASS；PBO：工作稿逐字+方向性实证+S 敏感性；SPA：正式版全文逐符号）
- **本轮新发现并已修正**：① PBO 审计文件旧公式符号方向笔误（§2.1）；② SPA 期刊名错误（§0 勘误）；③ 封板↔purgedcv PBO 水平分歧随 S 放大（PBO §4 显式申报）
- **残留（如实）**：PBO 的 JCF 2017 终版付费墙未核对；封板 PBO 水平分歧未销案（并列读数纪律覆盖）
- **对外措辞纪律**：三项读数可标注「实现与一手原文公式级核对一致」；**F 门整体关门决定仍待人工复核**（本文件不代行 GATE_STATES 变更）
