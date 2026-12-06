# P0-5 销案文件（一）：DSR（Deflated Sharpe Ratio）公式/假设/输入/实现四对拍

> 状态：**实现级对拍完成 + 一手原文核对完成（论文算例 4 锚点端到端复现 PASS）**——F 门状态升级待人工复核（本文件不改动 GATE_STATES 常量）。
> 依据：D2-03.1 P0 清单 P0-5；总作战计划 §十五「方法创新不得宣称新统计理论」不适用本文件（纯对拍）。
> 对拍对象：`fin_audit/metrics.py::dsr_report`（含封板件 `eval_smoke_v11.sr0/psr_z` 底层）；读数出处：`d_gate_realdata_v3_result.json`（v3 与 v2 的 DSR 读数经回归锚间接一致——SR 输入逐位一致）。
> 核对日期：2026-12-06。

## 0. 一手原文来源与核对方式

- 原文：Bailey, David H. & López de Prado, Marcos, **"The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality"**, Journal of Portfolio Management 40(5) (2014) 94–107（SSRN 2460551 为同一工作稿系列）。
- 获取：作者官网 `https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf`（HTTP 200，1,048,118 字节）；第 1 页文本提取确认标题与 SSRN 2460551 封面注记。
- 核对方式：① 正文散文逐字提取（workbuddy-pdf txt）；② **公式区数学字体在文本层不可提取**（提取后公式退化为空白）→ 改用**页面图渲染（page-0009/0010.png）+ 逐字视读**；③ 论文自带数值算例用**封板实现端到端复现**（见 §4，比逐符号阅读更强的公式级验证）。

## 1. 原文逐字引用与公式对照

### 1.1 印刷页 9 逐字（算例输入）

> "The analyst responds that N = 100, V[{SR̂ₙ}] = 1/2, T = 1250, γ̂₃ = −3 and γ̂₄ = 10."

> "DSR deflates SR by taking into consideration five additional variables: The non-Normality of the returns (γ̂₃, γ̂₄), the length of the returns series (T), the variance of the SRs tested (V[{SR̂ₙ}]), as well as the number of independent trials involved in the selection of the investment strategy (N)."

> "Z is the cumulative function of the standard Normal distribution."

### 1.2 印刷页 10 逐字（算例结果）

> "SR̂₀ = √(1/2)·(1/√250)·((1−γ)Z⁻¹[1 − 1/100] + γZ⁻¹[1 − (1/100)e⁻¹]) ≈ 0.1132, non-annualized (with 250 observations per year)"

> "DSR ≈ Z[(SR̂ − SR̂₀)·√1249 / √(1 − (−3)·SR̂ + ((10−1)/4)·SR̂²)] = 0.9004 < 0.95"（SR̂ = 2.5/√250 非年化；印刷式分母经视读重构，数值锚点见 §4）

> "Should the strategist have made his discovery after running only N=46 independent trials … DSR would have been 0.9505, above the 95% confidence level."

> "If the strategy had exhibited Normal returns (γ̂₃ = 0, γ̂₄ = 3), DSR = 0.9505 after N=88 independent trials."

### 1.3 公式结构逐符号对照（封板件 `eval_smoke_v11.py`）

| 论文 | 封板实现 | 判定 |
|---|---|---|
| PSR 分母 √(1 − γ₃·SR̂ + ((γ₄−1)/4)·SR̂²)，γ₄ 为**原始峰度** | `psr_z`: `sqrt(1.0-g3*sr+(g4-1.0)/4.0*sr*sr)`；g4 由 `skew_kurt`（(m⁴)均值/(m²)均值²，总体矩）给出 = 原始峰度 | ✓ 一致 |
| 分子 (SR̂ − SR*)·√(T−1) | `(sr-sr_star)*sqrt(n-1)` | ✓ 一致 |
| SR̂₀ = √V[{SR̂ₙ}]·((1−γ)Z⁻¹[1−1/N] + γZ⁻¹[1−1/(N·e)]) | `sr0`: `sqrt(v)*((1-g)*ND.inv_cdf(1-1.0/N)+g*ND.inv_cdf(1-1.0/(N*np.e)))`，γ=0.5772156649015329，v=Var(ddof=1) | ✓ 一致 |
| γ = Euler–Mascheroni 常数 | `g=0.5772156649015329` | ✓ 一致（前 16 位） |
| Z[·] = 标准正态 cdf | `ND.cdf` / `scipy.stats.norm` | ✓ 一致 |
| 论文 DSR 读数 = Z[psr_z]（PSR 概率本体） | 封板 `dsr_p` 返回 `1−PSR`（p 值侧）；`metrics.dsr_report` 双字段拆分（psr 与 dsr_p_value 并列） | **互补量，非错误**（决策等价，方向已在双字段层显式拆分） |

### 1.4 ddof 口径注记（沿用 ddof_declaration）

Sharpe 用 ddof=1、矩项用总体矩(ddof=0)、SR₀ 方差用 ddof=1——口径不一致已在 `ddof_declaration()` 显式申报（"不一致"判定），**不改写封板读数**。论文原文未逐字规定样本矩自由度（属实现自由度），如实保留。

## 2. 论文算例端到端复现（公式级验证，最强锚点）

复现脚本：`_tmp_dsr_example.py`（本轮临时脚本，读数抄录如下；输入构造：100 个年化试验 SR，等量 ±a 两点集，ddof=1 方差恰为 1/2）：

| 锚点 | 论文印刷值 | 封板实现复现值 | 判定 |
|---|---|---|---|
| (a) SR̂₀(N=100) 非年化 | 0.1132 | 0.1132 | MATCH |
| (b) DSR(N=100; γ₃=−3, γ₄=10, T=1250) | 0.9004 | 0.9004 | MATCH |
| (c) DSR(N=46) | 0.9505 | 0.9505 | MATCH |
| (d) DSR(N=88; γ₃=0, γ₄=3 正态) | 0.9505 | 0.9505 | MATCH |

容差 5e-4（论文印刷 4 位小数）。**四锚点全部 PASS** ⇒ 封板 PSR/SR₀ 公式与原文在算例级一致；式 (2) 分母的重构（含 (γ₄−1)/4 与原始峰度口径）被 (b)(d) 数值锚点独立钉死。

## 3. 输入（v3 实测）与已知差异（如实保留）

- 收益矩阵：11 策略 × 611 日（F 口径）；n_naive=11（v3.2 §6 因素归因下的组合内策略族）
- 已知差异（F 门遗留，维持申报）：① 封板 `dsr_p` 是 `1−PSR`（互补量，见 §1.3）；② `dsr_N=12` 相对 `effective_n_trials=10` 高估 ⇒ DSR 更保守（方向已由 `n_monotonicity` 机器验证）
- v3 读数与 v2 经回归锚逐位一致（SR 输入 max diff <1e-12，本轮 S 敏感性脚本再度确认 1.166e-15）

## 4. 处置与剩余待办

- 实现级对拍：**完成**；一手原文核对：**完成**（散文逐字 + 页面图公式视读 + 算例 4 锚点复现）
- 残留限制（如实）：① 公式区以页面图视读为准，未做像素级公式 OCR 存档（页面图在本轮临时目录，不入库——锚点复现是可复核证据）；② JPM 40(5) 付印排版版面未直接核对（以作者官网版本为准，SSRN 2460551 同稿）
- **F 门状态升级建议**：DSR 项可升级为「实现级 + 原文级一致（算例复现）」；GATE_STATES 常量与 STATUS.md 措辞升级**待人工复核**后执行（本文件不代行）
