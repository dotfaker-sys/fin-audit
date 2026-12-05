# Open-Source Coverage Audit

> 任务 01：开源方法覆盖度审计 · 执行日期 2026-12-04 · 截止口径 2026-12-04
> **版本 v1.1（第二轮审查修订，2026-12-04）**：只修改研究判断层；分工、协议冻结状态、历史审计记录、停止规则原文、禁止事项、九项 Verdict 与零 GAP 判定均未改动。
> 交付物：本文件 `coverage.md`（项目根目录）+ 第 6 节关键论文/官方实现链接清单。
> 本轮**只做覆盖度审计**：未扩展代码、未接 API、未训练模型、未购买 GPU、未搭建前端、未修改已冻结的 `protocol.md`、未把合成数据读数写成真实金融有效性结论。

### v1.1 修订记录（第二轮审查裁定照收）

| # | 审查意见 | 本版处置 |
|---|---|---|
| 1 | H2 中「高估 N 使 DSR 偏乐观」方向反了 | 全文改为「高估 N → SR₀ 抬高 → DSR 更保守；低估 N → DSR 偏乐观」；H2 降级为口径一致性检查 |
| 2 | RLiable / PRUDEX / Conformal 三处覆盖度过度推断 | 总表与对应方法项降级为「评价工具或条件性方法存在，金融有效性待验证」；Verdict 仍 USE / EXTEND，不增加 GAP |
| 3 | H1 用双时间戳重叠代替 filtration 错配，逻辑跳跃 | 补 filtration 形式化定义、超鞅条件与五步必要链条；不再从字段重叠直接推结论 |
| 4 | 2610.09339 的金融应用范围被放大 | 明确其为序贯区间发现 / 风险度量回测，不等于一般策略回测，也不自动解决 H1 |
| 5 | 「零 GAP」表述超出证据范围 | 全文钉住：仅在**本清单及已核查证据范围内**未确认 GAP；不宣称「金融预测评估领域不存在 GAP」 |

> **结论适用范围（第二轮审查显式钉住）**：本文件证明的是「在这份覆盖清单及其已核查证据范围内，没有确认出足以支撑新方法主张的 GAP」，**不是**「金融预测评估领域不存在 GAP」。两个命题差得相当远，不得互换。

## 0. 证据分级与铁律

- **已核**：直接读取一手页（arXiv 摘要页 / 出版社书目页 / 官方 proceedings PDF / 官方 repo README / PyPI / Bioconductor / ReadTheDocs / CITATION.cff）并保留可逐字复核的原文。
- **待核**：仅有二手转述（新闻站、博客、聚合页、书目转录），**不得作为判定的唯一依据**。
- **UNCERTAIN**：一手锚点缺失，已逐条写明缺什么。
- 每条文献必须挂一手锚点：arXiv ID / DOI / 官方 proceedings 页 / 官方 repo URL / 出版社书目页。**GAP 不凭感觉填写**：须有论文、官方实现或可复现反例支持。
- 「本项目已有」只表示**已落盘且可复跑的行为证据**，不等于公式已逐符号对一手原文销案，也不等于在真实行情上有效。F1–F6 与 D1 六项均未闭。
- **主动纠偏**：此前对话里「purgedcv 通过 pyOpenSci 同行评审」的说法，本轮未取到 pyOpenSci 官方评审页，标**待核**，不作任何判定依据；purgedcv 的一手锚点改用官方 `CITATION.cff`（版本 1.0.4、发布日期 2026-12-02、Zenodo DOI 10.5281/zenodo.20312695、MIT、repo `eslazarev/purged-cross-validation`）。
- **主动纠偏**：PRUDEX-Compass 一手摘要逐字为「6 axes ... with a total of **17** measures」；TradeMaster 官方文档曾写「6 axes and 16 measures」。两处口径不一致，本文件以 arXiv 摘要 17 为准，16 标待核，不影响判定。

---

## 1. 九项方法逐项审计

### Method: Purged / Embargo CV

- Original paper: López de Prado, *Advances in Financial Machine Learning*, Wiley, Feb 2018, **ISBN 978-1-119-48208-6**；Wiley 官方书目页目录逐字给出「**7 Cross-Validation in Finance 103**」。已核（出版社书目页）。
- Official implementation: `purgedcv` 1.0.4（`pip install purgedcv` / conda-forge），sklearn 原生；提供 `purge`、`apply_embargo`、`WalkForwardSplit`、`PurgedKFold`、`PurgedGroupKFold`、`CombinatorialPurgedCV`、`audit_splitter`。已核（PyPI 页 + 官方 repo + CITATION.cff）。
- Problem addressed: 金融标签由未来窗口构造，训练/验证时间区间天然重叠；purging 删除标签区间与测试窗相交的训练样本，embargo 在测试窗后加隔离带阻断序列相关残余泄漏。
- Core assumptions: 观测可按 bar index / 时间戳全序；每条观测有明确 label 起止区间；embargo 长度以 bar 计足以覆盖自相关；切分不依赖测试期结果。
- Inputs: 带时间戳或标签区间的样本、`n_splits`、purge/embargo 长度、是否单向 walk-forward。
- Outputs: `(train_idx, test_idx)` 折叠序列；CPCV 额外给出可重组的回测路径；`audit_splitter` 给出逐折泄漏/重叠审计。
- Existing implementation in our project: D4 封板件已实现 Purged KFold + 单向 walk-forward 四路对拍、双时间戳 `pred/eval`、四冻结字段（`business_day` / `closed` 区间 / `leak.count=obs` / `embargo.unit=bar_index`）、CI 首条不变量 `leak_obs == |naive| - |kf0|`、AST oracle 独立性红线、`gate_integrity` 绊线、刺客金丝雀、M1/M2 自检。**功能面与 purgedcv 高度重合，属行为证据，非公式销案。**
- What our project does not cover: CPCV 回测路径重组与多路径聚合（purgedcv 原生支持）；与 sklearn `cross_val_score` 生态即插即用；Adaptive/Bagged CPCV 变体；F1–F6 逐符号销案。
- Potential gap: **无方法学缺口**。四冻结字段 + 不变量 + 变异电池是「实现审计与防错机制」，不是新统计方法；purgedcv 的 `audit_splitter` 已覆盖「切分器审计」这一功能，差别只在粒度。
- Evidence: Wiley 书目页（ISBN + ch.7）；purgedcv PyPI 组件清单逐字含 `PurgedKFold`、`CombinatorialPurgedCV`、`audit_splitter`；CITATION.cff 逐字写明「algorithms are due to Marcos Lopez de Prado (2018) and Bailey and Lopez de Prado (2012, 2014)」。Adaptive/Bagged CPCV 见第 6 节（出版社页已核、DOI 待核）。
- Verdict: **USE**（自研 splitter 止步；补 CPCV 路径重组直接接 purgedcv，属 EXTEND 的工程动作，不新增方法）。

  独立复核路径：`pip install purgedcv==1.0.4`，用同一组带 pred/eval 双时间戳的合成样本分别调 `PurgedKFold` / `audit_splitter` 与本项目 D4，比对索引集合与不变量；再取 Wiley 书目页核对 ch.7。若索引集合一致，「自研 splitter 有新意」即被否证。

### Method: CSCV / PBO

- Original paper: Bailey, Borwein, López de Prado, Zhu, *The Probability of Backtest Overfitting*, **Journal of Computational Finance 20(4), 2017, 39–69, DOI 10.21314/JCF.2016.322**。已核（LBNL eScholarship 官方 PDF 页给出期刊卷期与 DOI；Google Scholar 给出页码 39–69）。
- Official implementation: purgedcv `CombinatoriallySymmetricCV` + `probability_of_backtest_overfitting`（PyPI 原文：「CSCV: symmetric IS/OOS folds, **the PBO substrate**」）。已核。
- Problem addressed: 在 N 组配置中挑样本内最优者，其样本外排名常低于中位数；PBO 量化「样本内冠军在样本外跌破中位数」的概率，CSCV 用等长对称划分使 IS/OOS 夏普可比。
- Core assumptions: T×N 收益矩阵按同一时间轴对齐且已 purge；S 为偶数、子块等长；各列来自同一研究过程（否则 N 不代表真实试验数）；收益近似平稳使夏普可比。
- Inputs: T×N 收益矩阵、子块数 S。
- Outputs: λ（样本外相对排名）经验分布、PBO 标量、逐组合 IS/OOS 明细。
- Existing implementation in our project: `eval_smoke v1.1` 已有 CSCV S=4→S=16（6→12,870 组合）、PBO 行为路径、S8 构造性哨兵夹具（3 策略×T=4，手算期望 PBO=0.0，v1.0 错位版读 1.0）、kill ledger 双视图。**行为证据，非公式销案。**
- What our project does not cover: `effective_n_trials` 联动；小 S / 强序列相关下的 PBO 偏差修正；策略列高度相关时 PBO 低估的诊断。
- Potential gap: 无。2017 年定型方法，2026 年已有 MIT 许可的 sklearn 原生实现。
- Evidence: eScholarship 官方 PDF；purgedcv PyPI 组件清单；本项目 S8 哨兵只证明「实现错位可被构造性夹具抓到」，不证明方法缺口。
- Verdict: **USE**。

  独立复核路径：同一 T×N 合成矩阵（含一个注入的过拟合列）分别跑 purgedcv `probability_of_backtest_overfitting` 与本项目 PBO 路径，比对 λ 分布与 PBO 在 1e-6 容差；用 JCF 官方页核对 C(S,S/2) 组合枚举与 λ 定义。一致则本项目无方法增量。

### Method: Reality Check（White 2000）

- Original paper: Halbert White, *A Reality Check for Data Snooping*, **Econometrica 68(5), September 2000, 1097–1126, DOI 10.1111/1468-0262.00152**。已核（Wiley Online Library 官方页逐字给出卷期页码与 DOI）。
- Official implementation: **`arch.bootstrap.SPA`**（`arch` 官方 ReadTheDocs）逐字写明「Test of Superior Predictive Ability (SPA) of White and Hansen. **The SPA is also known as the Reality Check or Bootstrap Data Snooper**」，参数为 `benchmark` / `models` / `block_size`（缺省 √T）/ `reps` / `bootstrap='stationary'|'cbb'|'mbb'` / `studentize`，并给出 lower / consistent / upper 三种 p-value 的重中心化口径。已核。
- Problem addressed: 同时比较多个策略相对同一基准时，取最大统计量因数据窥探高估显著性；RC 用 stationary bootstrap 给出 max-statistic 临界值，控制「至少一个策略优于基准」的族级错误。
- Core assumptions: 收益差序列满足使 block bootstrap 有效的混合/平稳条件；基准固定外生；策略集合研究前确定；块长相对依赖长度足够大。
- Inputs: 策略相对基准的收益差矩阵、block length、bootstrap 次数、α。
- Outputs: RC 统计量、bootstrap p 值、是否拒绝「无策略优于基准」。
- Existing implementation in our project: `eval_smoke v1.1` 有 RC 行为路径 + stationary bootstrap 块长网格（ℓ=1/2/5/10/20）；无真数据回传（D1 六项未做）；S6 给出依赖长度判据（ρ=0.85 → 依赖长度≈6.7，ℓ≤5 反保守、ℓ≥10 逼近校准）。**行为证据。**
- What our project does not cover: 块长自动选择规则；RC 相对 SPA 的低功效诊断；与 DSR/PBO 的联合解释；`arch` 三种重中心化口径的对接。
- Potential gap: 无。方法 2000 年定型，且已有权威 Python 实现；本项目缺的是真数据与公式对拍，不是方法。
- Evidence: Wiley 官方页；`arch` 官方文档（含 White 2000 与 Hansen 2005 两条参考文献）；本项目 S6 块长读数只作行为证据。
- Verdict: **USE**。

  独立复核路径：在 Wiley 页核对 68(5):1097–1126 与 DOI；用 `arch.bootstrap.SPA(..., studentize=False)` 的三种 p-value 与本项目 RC 路径在同一合成矩阵上对拍；在 CRAN/Bioconductor 无需另找实现。数值一致则无缺口。

### Method: SPA Test（Hansen 2005）

- Original paper: Peter R. Hansen, *A Test for Superior Predictive Ability*, **JBES 23(4), 2005, 365–380, DOI 10.1198/073500105000000063**。已核（书目页 + Google Scholar 卷期页码 + DOI）。摘要逐字：「more powerful and less sensitive to poor and irrelevant alternatives... studentized test statistic... sample-dependent null distribution」。
- Official implementation: **`arch.bootstrap.SPA`**（同上，官方 ReadTheDocs）；`onlineFDR` 与 e-GAI 是另一条在线 FDR 线，不替代 SPA。已核。
- Problem addressed: RC 把劣于基准的策略也计入统计量分布导致功效偏低；SPA 用 studentized 统计量 + 样本依赖零分布，在控数据窥探同时提升功效。
- Core assumptions: 与 RC 同（block bootstrap 有效、基准外生、策略集合预设）；额外要求对「差策略」的重中心化不破坏 bootstrap 一致性；`studentize` 与 `nested` 影响有限样本 size。
- Inputs: 策略相对基准收益差矩阵、block length、reps、`studentize`、`nested`、α。
- Outputs: SPA 统计量、lower/consistent/upper 三种 p 值、`better_models()` 拒绝集。
- Existing implementation in our project: `eval_smoke v1.1` 有 SPA 行为路径（与 RC 同走 stationary bootstrap 块长网格）、C3 金丝雀（统计量符号翻转）与 C4（bootstrap 改 iid）；无公式级对拍、无真数据。**行为证据。**
- What our project does not cover: studentized / unstudentized 双口径区分；`nested` 方差估计；`c`（log(log t) 界）参数敏感性；与 RC 的功效对比实验。
- Potential gap: 无。
- Evidence: JBES 书目页 + `arch` 官方文档（逐字列出 White 2000 与 Hansen 2005、三种重中心化口径）。
- Verdict: **USE**。

  独立复核路径：在 tandfonline 的 JBES 23(4) 卷期页核对 DOI；用 `arch.bootstrap.SPA` 的 `studentize=True/False` 与本项目 SPA 路径对拍；检查 C3/C4 金丝雀是否只翻转对应检验（隔离性已在 21/21 内）。一致则无缺口。

### Method: DSR / PSR

- Original paper: Bailey & López de Prado, *The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality*, **JPM 40(5), 2014, 94–107; SSRN 2460551; DOI 10.2139/ssrn.2460551**。已核（SSRN 摘要页逐字给出卷期页码与 DOI）。
- Official implementation: purgedcv `probabilistic_sharpe_ratio`、`deflated_sharpe_ratio`、`deflated_sharpe_ratio_full`、`effective_n_trials`、`min_track_record_length`、`minimum_backtest_length`、`optuna_integration.TrialSharpeRecorder`。已核（PyPI 组件清单）。
- Problem addressed: 观测夏普是多次试验后的最大值，且收益非正态（偏度/峰度）使标准误低估；DSR 把试验次数 N、偏度、峰度、样本长度折进显著性概率；PSR 给出「真实 SR > 目标」的概率。
- Core assumptions: 收益近似 iid 或经块处理；**N 可被如实估计**（相关试验需 `effective_n_trials`）；偏度峰度可由样本稳定估计；试验之间独立同分布是朴素 N 有效的前提。
- Inputs: 观测 SR、样本长度、N（或 effective N）、偏度、峰度、目标 SR。
- Outputs: DSR / PSR 概率值；`DSRDiagnostics` 中间量。
- Existing implementation in our project: `eval_smoke v1.1` 有 DSR/PSR 行为路径、S4 双因子 2×2（Gap₁⟸N、Gap₂⟸矩，两轴正交；N=1 特判 SR₀=0 且 DSR≡PSR）、C1 金丝雀（喂 N=1）、kill ledger 双视图 `dsr_N / cscv_rows / sets_equal`。F1–F6 逐符号销案未做；`dsr_N` 来自 ledger 朴素计数，**未与 `effective_n_trials` 对拍**。**行为证据。**
- What our project does not cover: `effective_n_trials` 估计；非 iid 收益下 DSR 的 bootstrap 变体；DSR 与 e-process 证据的合并语义（见 H2）；Optuna 调参流与 `TrialSharpeRecorder` 对接。
- Potential gap: 无方法学缺口；`dsr_N` 与 `effective_n_trials` 的对拍是**正确性项**，不是新方法。
- Evidence: SSRN 页；purgedcv PyPI 同包列出 `deflated_sharpe_ratio` 与 `effective_n_trials`；本项目 S4 只证明「双因子正交」这一行为性质。
- Verdict: **USE**。

  独立复核路径：用 purgedcv `deflated_sharpe_ratio` 对 ledger 中同一组 (SR, T, N, skew, kurt) 复算；再对相关试验序列跑 `effective_n_trials` 核对 N 口径。**方向（v1.1 修正）**：按 SR₀ ≈ σ_SR·[(1−γ)Φ⁻¹(1−1/N) + γΦ⁻¹(1−1/(Ne))]（第二轮审查给出，与本项目 F2 待核清单一致），N 增大 → 随机最优基准 SR₀ 抬高 → PSR(SR₀) 下降 → **DSR 更保守**；**低估 N 才使 DSR 偏乐观**。公式本身仍属 F2 待核，此处仅取单调性方向，不作公式销案。故朴素计数高估 N 的风险是过度保守与功效损失，低估 N 的风险是假阳性；两者均为必须修的正确性问题，不是研究问题。

### Method: e-BH

- Original paper: Wang & Ramdas, *False discovery rate control with e-values*, **arXiv:2009.02824**（v5, Dec 2021）。摘要逐字：「the e-BH procedure controls the FDR at the desired level — **with no correction — for any dependence structure** between the e-values」。已核。
- Official implementation: 作者公开仓库「e-BH」（Ruodu Wang / Aaditya Ramdas，含 R codes for multi-armed bandit、correlated z-tests、CoinGecko 数据与结果表）；仓库完整 URL 本次未解析出，**标待核**。`onlineFDR`（Bioconductor，DOI 10.18129/B9.bioc.onlineFDR）覆盖 LORD++/SAFFRON 在线 FDR，是相邻但不同的线。
- Problem addressed: 传统 BH 在 p 值独立或 PRDS 下才有 FDR 保证；金融多策略回测中策略高度相关（同源数据、共用特征），e-BH 在任意依赖下无修正控 FDR。
- Core assumptions: 每个假设输入是合法 e-value（H0 下 E[e]≤1）；e-value 构造须在**当时 filtration** 下有效；停止时刻与全局/局部 filtration 一致（见 arXiv:2502.08539）。
- Inputs: 每策略一个 e-value（或 e-process 某时刻取值）、目标 FDR α。
- Outputs: 拒绝集。
- Existing implementation in our project: **未实现**。kill ledger 多策略判定走 DSR/PBO/RC/SPA 的 p 值型路径，无 e-value 通道。
- What our project does not cover: 从回测收益构造合法 e-value；e-BH 拒绝集；stopped e-BH 的 local/global filtration 检查；在线 FDR（e-GAI / e-LOND / e-SAFFRON）。
- Potential gap: 不是「e-BH 本身缺」，是「本项目缺 e-BH 通道」。生态已成熟，接进来属适配。
- Evidence: arXiv:2009.02824 摘要；arXiv:2502.08539 指出 e-BH 与 e-process 联用时的全局/局部 filtration 陷阱；arXiv:2506.01452（e-GAI，提出 e-LORD / e-SAFFRON，任意依赖下 online FDR 且动态分配检验水平）；Bioconductor `onlineFDR` 官方页。
- Verdict: **EXTEND**（接现成 e-BH / stopped e-BH / onlineFDR，先查 filtration 条件；不新造多重检验方法）。

  独立复核路径：构造 N 个相关策略（部分纯噪声），为每个策略构造已知合法的 e-value，10,000 次重复比较 BH(p) 与 e-BH 的实测 FDR；再按 arXiv:2502.08539 的 causal condition 逐条检查本项目多策略流是否 local=global。若不满足，「每步重跑 e-BH」写法无效，应改全局停止规则而非发新论文。

### Method: Betting / e-process

- Original paper: Waudby-Smith & Ramdas, *Estimating means of bounded random variables by betting*, **arXiv:2010.09686**（JRSSB **86(1)**, published 2023-02-16；NSF PAR 页给出卷期）；理论基础 Howard, Ramdas, McAuliffe, Sekhon, *Time-uniform, nonparametric, nonasymptotic confidence sequences*, **arXiv:1810.08240**（摘要逐字：「uniformly valid over an unbounded time horizon」）。已核。
- Official implementation: `confseq`（Steve Howard，PyPI 0.0.11，含 `betting.py` / `predmix.py` / `conjmix_bounded.py`，Home-Page `github.com/gostevehoward/confseq`）——经 Wheelodex 元数据指向，官方 repo 页**标待核**。e-BH 作者仓库、onlineFDR 为相邻实现。
- Problem addressed: 固定样本 p 值不允许「看着数据决定何时停」；betting/e-process 把证据做成非负超鞅，配 Ville 不等式可在任意数据依赖停止时刻保持 Type-I 控制，并给出 time-uniform 置信序列。
- Core assumptions: 观测有界（betting CS 原始形式）或满足 sub-Gaussian / Bernstein 条件；下注规则是**过去**的可测函数；停止时域相对同一 filtration；厚尾收益必须 clip（clip 改变被检验对象，须预注册并做敏感性）。
- Inputs: 逐期收益流（有界或裁剪）、下注/财富更新规则、α。
- Outputs: e-process 轨迹、财富过程、time-uniform CS、任意时刻可停止的拒绝决定。
- Existing implementation in our project: **未实现 e-process**。已有 append-only kill ledger 与固定样本路径；ledger 形态具备，但上面跑的不是超鞅。
- What our project does not cover: e-process 构造与财富更新；Ville 型 anytime-valid 阈值；与 e-BH / stopped e-BH 组合；与 purged/embargo 切分器的 filtration 对齐（H1）。
- Potential gap: **「把 e-process 接进金融风险度量回测」已被先行占据**，arXiv:2610.09339（sequential resetting）用 e-value + test supermartingale 给出 anytime-valid FDR 界并明确列出 financial backtesting 应用，arXiv:2609.05089（On E-Backtesting）给出风险度量回测的 e-process 与样本量确定；arXiv:2502.08539 已形式化 stopped e-BH 的 filtration 条件。**适用范围（v1.1 收窄）**：第二轮审查指出，2610.09339 的金融示例聚焦**序贯区间发现 / 风险预测模型在特定时期低估损失**，2609.05089 聚焦**风险度量回测**；二者都不等于「一般多策略回测的跨策略 filtration 对齐」，也不覆盖全部金融策略评估问题（实验段原文范围**待核**）。它们压缩了本方向的创新空间，但**不自动解决 H1**，更不能据此宣称「整个金融策略评估领域已被覆盖」。剩的是「按条件接进来」的适配层。
- Evidence: arXiv:2010.09686 / 1810.08240 摘要；arXiv:2610.09339 摘要逐字含「applications ... to **financial backtesting**」；arXiv:2609.05089（test supermartingale、Ville 不等式、`α_obs`、betting process 优化 e-power）；arXiv:2502.08539 摘要逐字：「each stopped e-process is an e-value only for stopping times in its own local filtration, but the se-BH procedure employs a stopping time with respect to a global filtration. This can cause information to leak across time」。
- Verdict: **EXTEND**。边界：若声称「提出面向金融风险度量回测的序贯检验」，会被 2610.09339 / 2609.05089 先行占据；但它们先行的是**风险度量/区间发现**这一支，不是一般多策略回测（见 H1 形式化部分）。本版不因此新增 GAP。

  独立复核路径：读 2610.09339 的 financial backtesting 实验段，逐字核对其对象是风险度量回测还是多策略回测（**本项待核**）；读 2502.08539 的 causal condition，逐条检查本项目 ledger 各流 filtration（重点：全局停止时刻是否读了其他流的已实现信息——若是，`M^i_{τ^G}` 不再是合法 e-value，se-BH 失效）；H0 纯噪声合成流跑 10,000 次检验随时停止下误拒率 ≤α。不满足时正确做法是改停止规则，不是发新论文。

### Method: RLiable

- Original paper: Agarwal, Schwarzer, Castro, Courville, Bellemare, *Deep Reinforcement Learning at the Edge of the Statistical Precipice*, **arXiv:2108.13264**, NeurIPS 2021。摘要/官方页主张 interval estimates、performance profiles、IQM。已核（arXiv 编号 + 官方 repo README）。
- Official implementation: **`github.com/google-research/rliable`**（README 逐字列出 Stratified Bootstrap CIs、Performance Profiles、IQM、Optimality Gap、Probability of Improvement、`reps=50000` 用法）。已核。「NeurIPS 2021 Outstanding Paper Award」经二手页转录，**标待核**（不影响判定）。
- Problem addressed: RL 用少量种子报点估计会系统性误判算法优劣；rliable 把种子间方差纳入结论。
- Core assumptions: 各 run 可交换/近独立；任务集合代表目标分布；分层 bootstrap 按任务重采样（跨任务独立）；**不处理单条回测内的时序自相关**。
- Inputs: 算法×任务×种子回报矩阵（金融场景即 策略×市场/时期×种子 的 SR/收益矩阵）。
- Outputs: IQM ± CI、median ± CI、performance profile、P(A>B)、optimality gap、sample efficiency curve。
- Existing implementation in our project: **未实现多种子聚合层**。`eval_smoke` 是单种子确定性行为路径；D4 比的是切分器不是策略排序。
- What our project does not cover: 多种子训练/评估；IQM 与 stratified bootstrap CI；performance profile；跨任务（跨时间/跨资产/市场状态）聚合报告。
- Potential gap: **聚合统计量层无方法缺口**，但不能据此推出「跨时间/跨资产泛化已解决」（v1.1 降级）。RLiable 估计的是**给定实验设计下**的统计不确定性：它把是否对 task 维度重采样作为显式选项，不自动解决金融时序自相关、时间窗口间依赖、市场结构变化、训练/测试时间泄漏、跨资产结果的统计代表性；也不替研究者设计合理的金融任务总体。PRUDEX-Compass（arXiv:2302.00586，作者一手 PDF `personal.ntu.edu.sg/boan/papers/TMLR23-PRUDEX.pdf`）给出金融 RL 专用 **6 轴 17 度量**，Universality 轴包含国家/资产类型/时间尺度，但需区分「**评价维度**」「**具体指标**」「**实际实验是否报告了这些指标**」三层：它是系统化评价框架，**不是证明跨市场泛化成立的统计检验**。二者均为「评价工具或条件性方法存在，金融有效性待验证」，属验证项，不新增 GAP。
- Evidence: rliable 官方 README（分层 bootstrap 按任务重采样为显式选项）；arXiv:2302.00586 摘要逐字「6 axes ... with a total of 17 measures」；NTU 作者 PDF 摘要（4 个真实市场数据集、8 个 FinRL 方法、可视化工具公开）。
- Verdict: **USE，缩小覆盖表结论**（仅聚合统计层可复用；金融任务设计与外推有效性须独立验证，不是统计方法缺口）。

  独立复核路径：用 rliable 官方 notebook 对「策略×时期×种子」矩阵算 IQM CI，与手算分层 bootstrap 比对；在 arXiv:2302.00586 核对 6 轴 17 度量与 Universality 定义，并核对论文实际报告了哪些指标；显式检查：rliable 的 task 重采样是否处理了单条回测内的自相关（答案：否）。若只复用了聚合工具而未设计金融任务总体，则「跨时间/跨资产泛化已完整覆盖」的主张被否证——**但这否证的是覆盖度措辞，不构成新方法缺口**。

### Method: FinRL-Meta / FinRL Contests

- Original paper: **FinRL-Meta**, Liu et al., *FinRL-Meta: Market Environments and Benchmarks for Data-Driven Financial Reinforcement Learning*, **arXiv:2211.03107**, NeurIPS 2022 Datasets & Benchmarks。已核官方 proceedings PDF（`papers.nips.cc` hash `0bf54b80686d2c4dc0808c2e98d430f7`）：摘要逐字三挑战为「low signal-to-noise ratio of financial data, **survivorship bias of historical data**, and **backtesting overfitting**」。配套期刊版 DOI 10.1007/s10994-023-06511-w（Machine Learning 113(5), 2024: 2795–2839），经书目转录，**标待核**。
- Official implementation: `github.com/AI4Finance-Foundation/FinRL-Meta`（arXiv 摘要页给出 repo 链接）。**FinRL Contests** 一手论文 **arXiv:2504.02281**（2025-04-03，*FinRL Contests: Benchmarking Data-driven Financial Reinforcement Learning Agents*）：摘要逐字给出 2023–2025 系列、200+ participants / 100+ institutions / 20+ countries、任务含 stock trading / order execution / crypto trading / **LLM-engineered signals**，并明写「task formulations, data curation pipelines, environment implementations, **evaluation protocols**」。已核（arXiv 一手页）；ICAIF 官方 proceedings 条目**待核**。
- Problem addressed: 金融 RL 缺统一、无幸存者偏差、可复现的数据—环境—评测流水线；Contests 把统一评测协议做成公开竞赛规则（含提交截止后收集 OOS 数据、滚动窗口 paper trading、防未来泄漏）。
- Core assumptions: 数据层已处理退市/幸存者偏差；交易成本、滑点、可执行性显式固定；评测在留出期；同环境与同种子集合下比较。
- Inputs: 市场数据（含已退市标的）、环境配置、算法与超参、训练/验证/测试期划分。
- Outputs: 统一口径回测指标、排行榜、可复现配置。
- Existing implementation in our project: **无**。本项目刻意不接数据、不训练 agent，只在评测统计层工作；D4 的双时间戳/闭区间检查在语义上对应「数据—环境时间对齐」，但不是其环境实现。
- What our project does not cover: 数据层幸存者偏差处理；RL 环境（订单执行、成本模型）；Contests 式统一评测协议与提交校验；跨市场/跨时期基准集。
- Potential gap: 本项目与 FinRL-Meta 是**互补分层**（在其评测层之下做统计有效性门禁），不是竞争。可做的增量是「把 D4 泄漏门禁作为环境前置校验钩子」，属工程整合。
- Evidence: NeurIPS 2022 官方 PDF；arXiv:2504.02281 摘要；arXiv:2505.07078（FINSABER，一手摘要页：更长窗口 + 100+ symbols 的系统回测显示此前 LLM 优势显著劣化，明确点名 survivorship 与 data-snooping biases）——这是「现有报告不可信」的已发表反例，但**不是方法缺口**。
- Verdict: **EXTEND**（接入其数据/环境/评测协议，不重建基准）。

  独立复核路径：在 NeurIPS proceedings 页核对收录；在 arXiv:2504.02281 核对 evaluation protocols 原文；在 dl.acm.org 的 ICAIF 2023/2024 proceedings 检索 FinRL Contest 条目；若协议已含留出期与统一成本，本项目门禁只能作为实现加固，不构成新基准。

---

## 2. 总覆盖表

> 「尚未验证 / 尚未建立」**只代表本项目尚未完成证据核查或真数据回传，不代表别人没有解决**。凡生态已成熟者，判断列一律给 USE / EXTEND 并注明「直接接入」。

| 研究能力 | 现有方法覆盖程度 | 本项目现状 | 初步判断 |
|---|---|---|---|
| 时间序列防泄漏 | 完整：purgedcv `PurgedKFold` / `apply_embargo` / `CombinatorialPurgedCV` / `audit_splitter`；AFML ch.7 为原始出处 | 已有部分实现（D4 封板件，行为证据） | **USE**：自研 splitter 止步；补 CPCV 路径重组走 EXTEND 工程动作 |
| 多重检验 | 完整：e-BH 任意依赖控 FDR；`arch.bootstrap.SPA` 覆盖 RC/SPA；onlineFDR（Bioconductor）覆盖 LORD++/SAFFRON；e-GAI 覆盖在线 FDR | 已有部分实现（DSR/RC/SPA 行为路径，无 e-value 通道） | **EXTEND**：接现成实现，先查 stopped e-BH 的 filtration 条件 |
| 回测过拟合检测 | 完整：CSCV/PBO + DSR + `effective_n_trials` 同包覆盖（purgedcv 1.0.4） | 已有部分实现（CSCV S=4→16、PBO/DSR 路径、S8 哨兵） | **USE**：公式对拍后销案，不新增方法 |
| 跨时间泛化 | **评价工具存在，金融有效性待验证**：rliable 分层 CI / performance profile（给定实验设计下的不确定性）；PRUDEX Universality 维度；FinRL Contests 留出期协议；FINSABER 滚动窗口复现。均不自动处理时序自相关、窗口间依赖、市场结构变化与训练/测试泄漏 | 尚未验证（无跨时期真数据回传，D1 六项未做） | **USE（仅聚合统计层）+ 验证项**：补真数据与任务总体设计，判 GAP 不成立 |
| 跨资产泛化 | **评价视角存在，非统计保证**：rliable 跨任务聚合；PRUDEX Universality/Diversity（维度 ≠ 实际报告的指标 ≠ 泛化成立的检验）；FINSABER 100+ symbols；FinRL-Meta 动态 universe | 尚未建立（无跨资产任务矩阵） | **USE（评估层）+ EXTEND**（接入 FinRL-Meta 数据层）；跨资产统计代表性待验证 |
| 市场状态变化 | **条件性方法存在**：FINSABER bull/bear/sideways 分层；Adaptive/Bagged CPCV（ScienceDirect 官方页，DOI 待核）；conformal 的 distribution-shift 扩展（需重新审查交换性条件）；TradeMaster 市场状态标注 | 尚未验证（无状态切分与状态条件化读数） | **EXTEND**：状态作为「任务」分层报告，不自研检测法；覆盖保证须按状态条件单独验 |
| 预测到决策的价值转化 | **方法存在，金融链路未验证**：SPO / SPO+ 决策损失与 Fisher 一致性（arXiv:1710.08005，含 portfolio optimization 实验）；FinRL 决策层环境。「有决策损失」≠「金融 RL 的 reward→决策价值转化已建立」 | 尚未建立（本项目停在回测统计层） | **USE（方法现成）+ 验证项**：若要转化直接接 DFL/SPO，不判 GAP |
| 预测能力可信域 | **条件性方法存在**：conformal prediction 在 **i.i.d./exchangeability** 下的无分布假设非渐近边际覆盖（arXiv:2107.07511，文中列 distribution shift / time series 扩展）；time-uniform CS（arXiv:1810.08240）。基础覆盖定理的条件在金融时间依赖与结构漂移下须重新审查 | 尚未建立（无预测区间 / 置信序列输出） | **USE（接现成方法）+ 验证项**：接 conformal + betting CS 时须声明所用覆盖类型，不判 GAP |

> **conformal 覆盖的四层必须分开（v1.1 新增）**：① 标准交换性条件下的**边际覆盖**；② covariate shift 下的**加权覆盖**；③ 时间序列依赖下的覆盖；④ 非平稳环境下的**在线/自适应覆盖**。四者不能统称「conformal 已覆盖」。金融市场的时序依赖与分布漂移恰好落在 ③④，基础定理不直接搬到。

**读表结论（范围限定）**：**在这份覆盖清单及其已核查证据范围内**，八行**没有一行满足 GAP 判定条件**（「找到现有方法没有解决的问题，并有文献或实验依据」）。五行 USE、三行 EXTEND；RLiable / PRUDEX / conformal / SPO 四行的「完整覆盖」措辞按第二轮审查降级为「评价工具或条件性方法存在，金融有效性待验证」。把 EXTEND 包装成「新方法」正是停止规则②要拦的情况；把「本清单内零 GAP」写成「领域内零 GAP」同样是越权结论。

---

## 3. 三条停止规则（原文，不得临时修改）

①如果现有方法已经完整覆盖研究问题，不重复开发。

②如果只剩接口整合、工程封装，就把项目定位为评估工具，不宣称方法创新。

③只有发现明确缺口，并能写出可证伪的研究假设，才进入下一阶段。

**逐条对照本轮结果**

- 规则①命中：Purged/Embargo CV、CSCV/PBO、RC、SPA、DSR/PSR、RLiable 六项。purgedcv 单包覆盖切分 + CPCV + CSCV + PBO + DSR + `effective_n_trials` + `audit_splitter`；`arch.bootstrap.SPA` 单类覆盖 RC 与 SPA；继续自研属违反规则①。
- 规则②命中：全部 EXTEND 项（e-BH / stopped e-BH / onlineFDR 接入、e-process 接入、FinRL-Meta 钩子、rliable + PRUDEX 报告层、conformal / SPO 接入）。产物是「更可靠的评估流水线」，正确定位是**评估工具 / 基准适配层**；论文形态最多 benchmark/tool 类，且须明确致谢与对比现成包，不得写成方法创新。
- 规则③**未满足**：第 4 节唯一保留的候选 H1 标 UNCERTAIN，反例本轮只给构造、未实测（用户约束「先不要扩展代码」），缺 filtration 审计实测与对 arXiv:2610.09339 **适用范围**的正面对比；H2 已按第二轮审查降级为口径一致性检查，不再是研究假设。**因此不进入下一阶段，不进入模型训练。**

### 3.1 第二轮审查裁定表（v1.1 照收，不改写）

| 审查对象 | 判定 | 处理 |
|---|---|---|
| Purged / Embargo CV | 方法重复风险成立 | USE |
| CSCV / PBO | 方法重复风险成立 | USE |
| RC / SPA | 现成实现覆盖主要检验 | USE |
| DSR / PSR | 方法重复风险成立，但 N 口径要核对 | USE（v1.1 已修方向） |
| e-BH | 已有方法可接入，filtration 要检查 | EXTEND |
| Betting / e-process | 已有方法可接入，不能宣称原创 | EXTEND（2610 范围已收窄） |
| RLiable | 聚合统计可复用，金融任务设计未解决 | USE，缩小覆盖表结论 |
| FinRL-Meta / Contests | 数据环境和基准可复用 | EXTEND |
| PRUDEX / Conformal / SPO | 评价框架或方法存在，不等于金融可信域已验证 | 修正总表措辞（已办） |
| H1 | 理论问题成立，反例链条未建立 | UNCERTAIN，保留待证伪 |
| H2 | 方向性错误，检验对象不一致 | **降级重写**（已办） |

> 项目定位（第二轮裁决，未推翻）：**金融回测统计有效性评估工具 / 现成方法的严格适配、实现审计与证据验收层**。研究创新性：尚未证明方法创新。模型训练：暂不启动。API：暂不接入。

---

## 4. 候选研究缺口与降级检查项

> 本节保留**一个候选（H1，UNCERTAIN）**与**一项降级后的正确性/语义一致性检查（原 H2）**，**均不构成已确认 GAP**。按铁律，GAP 必须有论文、官方实现或可复现反例支持；H1 当前支撑是「现成方法的适用条件在本项目结构下未被验证」，属 UNCERTAIN；原 H2 因 N 方向错误与检验对象不一致，按第二轮审查**降级重写，不再作为研究假设**。
> **本轮不执行反例**：用户明确「先不要扩展代码」，故只给可复现步骤与预期读数，不写脚本、不跑数。反例未实测 ⇒ H1 不能升 GAP ⇒ 停止规则③门槛未过。

### 候选 H1（主）：多策略回测全局停时与本流 filtration 的对齐（原表述：双时间戳切分器与 stopped e-BH 错配）

- **可证伪研究假设 H（v1.1 重写）**：当多策略回测的停止时刻 `τ^G` 由**全局** append-only ledger 聚合所有流决定，而各策略的 e-process 只在**本流** filtration 下才是超鞅时，`M^i_{τ^G}` 不自动是合法 e-value，把全局停时处的取值直接送入 stopped e-BH（se-BH）会使实测 FDR 超过名义 α；若改成本流停时（只在本流 eval 边界停）后合并做 e-BH，或按 2502.08539 的 causal condition 构造全局合法的停止规则，则 FDR 回到 ≤α 且不显著损失功效。**H 不预设 D4 双时间戳必然导致错配**——这正是反例要检验的对象。
- **形式化定义（v1.1 新增，第二轮审查要求；不再用双时间戳重叠代替 filtration 错配）**：
  - `F_t^{local,i} = σ(策略 i 截至 t 可获得的信息)`；`F_t^{global} = σ(∪_i F_t^{local,i}, ledger 停止决策历史)`；恒有 `F_t^{local,i} ⊆ F_t^{global}`。
  - **local 合法性**：下注 `λ_t^i` 为 `F_{t-1}^{local,i}`-可测；`E[M_{t+1}^i | F_t^{local,i}] ≤ M_t^i`；停时 `τ^i` 为 `F^{local,i}`-停时 ⇒ `E[M_{τ^i}^i] ≤ 1`；Ville 不等式给 `P(∃t: M_t^i ≥ 1/α) ≤ α`。
  - **全局停时**：`τ^G = inf{t: ∃i, M_t^i ≥ 1/α}`，由 ledger 聚合所有流决定，是 `F^{global}`-停时而**非** `F^{local,i}`-停时 ⇒ `M^i_{τ^G}` **不自动**是合法 e-value。这是 2502.08539 的 causal condition 要排除的情形；错配的载体是**停止规则**，不是下注规则。
  - **三个概念分层**：`pred_time` / `eval_time` 是**数据时间语义**（标签窗口起止）；purged/embargo 是**索引集合运算**；filtration 是**随时间增长的信息集**。区间重叠不自动推出 `F^{local,i} ≠ F^{global}`，更不自动推出 `E[M_{t+1}^i | F_t^{global}] > M_t^i`。
  - **反例成立的五步必要链条（缺一不可）**：① 每条流在自身信息集满足超鞅；② 全局信息集包含额外信息；③ 该额外信息使某条流在 `τ^G` 之后的增量可预测；④ 条件期望因此违反超鞅约束 / `E[M^i_{τ^G}] > 1`；⑤ 该违反进一步导致 se-BH 实测 FDR > α。仅做到 ①② 或仅展示字段重叠，不构成反例。
- **支持证据（一手锚点）**：arXiv:2502.08539 摘要逐字指出「each stopped e-process is an e-value only for stopping times in its own **local** filtration, but the se-BH procedure employs a stopping time with respect to a **global** filtration. This can cause information to leak across time」，并给出使 local e-process 成为 global e-process 的 causal condition；arXiv:2009.02824 保证 e-BH 在任意依赖下控 FDR，但输入须为合法 e-value；arXiv:2610.09339 给出 anytime-valid FDR 界（一般依赖情形多一个对数因子），但其金融应用聚焦序贯区间发现 / 风险度量回测，未针对「多策略回测的全局停时 × 本流 filtration 对齐」这一结构，**故不能据其存在宣称 H1 已被解决，也不能宣称所有金融策略评估问题已被覆盖**。
- **可复现反例构造（合成数据，不碰真实行情；本轮不执行）**：
  1. 取 N=64 条策略收益流、T=2,000 bar；56 条 H0 纯噪声（零均值高斯，裁剪到 [-1,1] 满足 betting CS 有界条件），8 条注入固定小正漂移。
  2. 用 D4 `PurgedKFold`（`embargo.unit=bar_index`）为每条流生成 train/test 索引并保留 `pred_time` / `eval_time`，作为**本流 eval 边界**（数据时间语义，仅为后续 local 停时提供刻度；**区间重叠本身不写作 filtration 错配的证据**）。
  3. 构造**流间相关**：56 条噪声流共享一个公共因子（相关 ρ>0，模拟同源数据/共用特征），使策略 B 的已实现收益对策略 A 的未来增量有预测力。
  4. 每条流用 betting 型财富过程构造 e-process，**下注 `λ_t^i` 只依赖本流过去**（保证 ① local 超鞅合法性）；但把停止规则设为全局 `τ^G = inf{t: ∃i, M_t^i ≥ 1/α}`，由 ledger 聚合所有流触发 ⇒ `τ^G` 对 `F^{global}` 可测、对 `F^{local,i}` 不可测（构造 ②③）。逐项实测 `E[M^A_{τ^G+1} | F^G_{τ^G}] > M^A_{τ^G}`（构造 ④），再检查 se-BH 实测 FDR（构造 ⑤）。
  5. 对照三组停止规则：(a) 全局 `τ^G` + 每步 se-BH；(b) 本流停时（只在自身 eval 边界停）后合并做 e-BH；(c) sequential resetting（arXiv:2610.09339）。每组重复 10,000 次，估计实测 FDR 与对 8 条 alternative 的检出功效。**(c) 只是对照组，不预设它自动解决 H1**：第二轮审查指出 2610.09339 的金融示例是「风险预测模型在特定时期低估损失」的区间发现，与多策略回测的跨策略 filtration 对齐不是同一问题（实验段原文范围**待核**）。
  6. **预期（待实测）**：(a) 在步骤 3–4 的流间相关 + 全局停时排布下 FDR > α；(b) ≤ α；(c) 不预设。若 (a) 也 ≤ α，H 前半被证伪，只剩工程意义；若 (a) 超 α 但 (b) 也超 α，则「本地化停止可修复」这半被证伪。
- **H 被证伪的条件**：(a) 在 10,000 次重复下实测 FDR 的 95% 上界仍 ≤α；或 2502.08539 的 causal condition 在本结构下被证明自动成立（`τ^G` 恰为每条流的 local 停时）；或检索到已发表工作 X 已针对「带 purge/embargo 的多策略回测中的全局停时 filtration 对齐」给出合法 e-value 构造与算法（2610.09339 后续版本若把 CPCV 切分器纳入 filtration 定义即属此类）。任一成立 ⇒ H1 降级为 EXTEND/USE。
- **当前 Verdict：UNCERTAIN**（第二轮审查：理论问题成立，反例链条未建立；保留待证伪，不升级 GAP、不放弃）。缺的是步骤 3–4 的实测结果与针对「切分器 → 全局停时」这一专门接口的文献核查结论。2610.09339 / 2609.05089 先行的是**风险度量回测与序贯区间发现**一支，压缩创新空间，但**不自动覆盖 H1**。

### 检查项（原 H2 降级）：`dsr_N` 口径与 e-process 的语义一致性核查

> **v1.1 降级说明**：第二轮审查判定原 H2「方向性错误，检验对象不一致」，**论证不成立**。故从候选研究假设中撤下，改写为**正确性与语义一致性检查**（清单 B 的既有条目，非新研究假设、非 GAP、不进入停止规则③的判定）。本节候选缺口只剩 H1 一个。

- **错误一：N 的方向（已全文纠正）**。按 SR₀ ≈ σ_SR·[(1−γ)Φ⁻¹(1−1/N) + γΦ⁻¹(1−1/(Ne))]（第二轮审查给出，与 F2 待核清单一致；此处仅取单调性，不作公式销案）：N 越大 → SR₀ 越高 → 观测 SR 相对随机最优基准越不突出 → **DSR 越保守**。

  | N 的估计错误 | 对 DSR 的典型影响 |
  |---|---|
  | 高估试验次数 | 更高的随机最优基准，DSR **更保守**（功效损失） |
  | 低估试验次数 | 更低的随机最优基准，DSR **偏乐观**（假阳性） |

  原文「高估 N 使 DSR 偏乐观」方向反了；相应地，原「构造目标 = DSR(朴素 N) 判可信 ∧ e-BH 拒绝集为空」在相关试验朴素计数通常**高估** N 的前提下自相矛盾，若真要构造该组合须改为**低估** N 的设定——但见错误二，该组合本身也不构成反例。

- **错误二：两个检验未必在检验同一个原假设**。DSR 处理「经策略选择后，观测 Sharpe 是否超过选择偏差调整后的基准」；e-process 处理「在指定 filtration 与原假设下，序贯证据是否足以拒绝」。二者结论不同（例如一个策略没有足够证据证明期望收益为正，但 DSR 仍可能较高，或反过来）**只是不同检验产生不同判断，不等于统计矛盾，更不等于「双重计数」**。要判断是否存在冲突，必须先统一五项：**① 被检验的原假设；② 数据生成机制；③ 策略选择过程；④ 停止规则；⑤ 决策阈值**。五项未统一前，任何「结论不一致」的观察都没有可解释的语义。

- **保留的检查清单（正确性项，本轮不执行）**：① 用 purgedcv `effective_n_trials` 与 kill ledger 的 `dsr_N` 对拍，判定朴素计数是**高估还是低估**，并按上表记录对 DSR 方向的影响；② 在协议/ledger 中显式标注 DSR 为**描述性诊断**、e-BH/e-process 为**决策依据**，避免两种口径并列展示被误读为可相加的证据；③ 若未来确要合并两者，先销 F2 并逐项统一上述五项，再谈语义。

- **Verdict：降级为正确性 / 语义一致性检查**（非研究假设、非 GAP、不计入候选缺口）。

### 明确保留为「待核」、不作 GAP 依据的线索

- **PROMOTE「Can We Stop the Backtest Yet」**（e-process + append-only ledger + promotion≠profit）：概念与 H1（及降级前的 H2）同构，来源权威极低，缺 arXiv ID / DOI / 官方 repo，**标待核，不作任何判定依据**。若后续核实其已公开预印本含相同主张，H1 新颖性需重评。
- **purgedcv 的 pyOpenSci 评审状态**：本轮未取到官方评审页，**待核**，不作依据。
- **Adaptive / Bagged CPCV**：ScienceDirect 官方文章页（PII `S0950705124011110`）已核标题与摘要（逐字含 Bagged CPCV / Adaptive CPCV / non-stationarity / regime shifts / Walk-Forward 缺陷），但 DOI、卷期、作者解析缺失，**标待核**；不影响基础 CPCV 的 USE 判定。

---

## 5. 已有能力与尚未实现能力区分

### 清单 A：已有能力（已落盘、可复跑，**仅行为证据**）

| 层 | 已有能力 | 证据性质 | 对应生态成熟方法 |
|---|---|---|---|
| 切分 | Purged KFold + 单向 walk-forward 四路对拍 | 行为证据 | purgedcv `PurgedKFold` |
| 切分 | 双时间戳 `pred/eval`、`closed` 区间、`embargo.unit=bar_index` | 冻结字段，CI 不变量已挂 | purgedcv `audit_splitter` |
| 切分 | `leak.count=obs`、`business_day`、`leak_obs==\|naive\|-\|kf0\|` | CI 首条不变量 | purgedcv `audit_splitter` |
| 门禁 | AST oracle 独立性红线、`gate_integrity` 绊线、刺客金丝雀 | 结构性检查 | 无直接对应（**工程加固**） |
| 门禁 | M1/M2 开关级自检、源码级变异电池 | 自检 | 无直接对应（**工程加固**） |
| 统计 | DSR/PSR、PBO/CSCV(S=4→16)、RC/SPA 行为路径 | 行为证据，非公式销案 | purgedcv DSR/PBO、`arch.SPA` |
| 统计 | kill ledger 双视图 `dsr_N/cscv_rows/sets_equal` | 一致性检查 | 无直接对应（工程加固） |
| 统计 | stationary bootstrap 块长网格、S4 2×2 正交轴 | 行为证据 | RC/SPA 标准做法 |
| 测试 | 四个代码级金丝雀、S8 构造性哨兵夹具、`eval_smoke` 21/21 | 合成数据，非金融有效性 | 无直接对应（工程加固） |
| 协议 | `protocol.md` 注1→注5补3、五站读数通道、七笔账、双轨、Q1/Q2 队列 | 已冻结，本轮未修改 | 无对应 |

> 右列「无直接对应（工程加固）」几行是本项目相对现成包唯一可能称得上自有贡献的部分，但性质是**审计与防错机制，不是统计方法**。按停止规则②，正确表述是「提供更严格的实现审计与门禁」，不是「提出新方法」。

### 清单 B：尚未实现 / 尚未验证

| 能力 | 状态 | 现成可接方法 | 是否构成方法缺口 |
|---|---|---|---|
| F1–F6 公式逐符号对一手原文销案 | 未做 | purgedcv 源码 + 原论文 | 否，正确性项 |
| D1 六项真数据回传 + exception schema v2 | 未做 | FinRL-Meta 数据层 | 否，数据项 |
| CPCV 回测路径重组与多路径聚合 | 未实现 | purgedcv `CombinatorialPurgedCV` | 否 |
| `effective_n_trials` 与 `dsr_N` 对拍 | 未实现 | purgedcv `effective_n_trials` | 否，正确性项 |
| e-value 构造与 e-BH / stopped e-BH | 未实现 | arXiv:2009.02824、2502.08539、作者 e-BH 仓库 | 否（filtration 对齐待验，H1） |
| e-process / betting CS / time-uniform CS | 未实现 | arXiv:2010.09686、1810.08240、`confseq` | 否 |
| sequential resetting 用于回测 | 未实现 | arXiv:2610.09339 | 否，**风险度量回测 / 序贯区间发现一支已被先行**；一般多策略回测的 filtration 对齐见 H1 |
| e-backtesting 与样本量确定 | 未实现 | arXiv:2609.05089 | 否 |
| 在线 FDR（LORD++/SAFFRON / e-GAI） | 未实现 | Bioconductor `onlineFDR`、arXiv:2506.01452 | 否 |
| rliable 多种子聚合（IQM / 分层 CI / profile） | 未实现 | `github.com/google-research/rliable` | 否 |
| PRUDEX-Compass 六轴报告 | 未实现 | arXiv:2302.00586 + TradeMaster | 否 |
| 跨时间 / 跨资产 / 市场状态分层报告 | 尚未验证 | rliable 任务分层 + FinRL-Meta 留出期 + FINSABER | 否 |
| 预测到决策价值（SPO / SPO+） | 尚未建立 | arXiv:1710.08005 | 否 |
| 预测可信域（conformal / 分布偏移） | 尚未建立 | arXiv:2107.07511 | 否 |
| FinRL Contests 评测协议对齐 | 部分核实 | arXiv:2504.02281；ICAIF proceedings 页待核 | 否 |
| Adaptive / Bagged CPCV 对接 | 未实现 | ScienceDirect PII S0950705124011110（DOI 待核） | 否 |

**结构性判断**：本项目当前不是「方法不够」，是「方法都没接、证据都没回传」。十六项未实现/未验证能力中，十三项有明确一手锚点的现成方法可接，三项因锚点缺失标待核。这种结构下先立研究假设风险很高——先接方法、先回传真数据、再看残留问题是否还在，比现在就宣称创新更稳。

---

## 6. 关键论文与官方实现链接清单

> 逐条带一手锚点。状态口径见第 0 节。「待核」项不作判定唯一依据。

| 对象 | 一手锚点 / 链接 | 状态 |
|---|---|---|
| AFML ch.7（purge/embargo 原始出处） | Wiley 官方书目页 `https://www.wiley.com/en-us/Advances+in+Financial+Machine+Learning-p-9781119482086`；ISBN 978-1-119-48208-6；目录「7 Cross-Validation in Finance 103」 | 已核 |
| PBO / CSCV 原论文 | LBNL eScholarship 官方 PDF `https://escholarship.org/content/qt4w1110bb/qt4w1110bb.pdf`；JCF 20(4), 2017, 39–69；DOI `10.21314/JCF.2016.322` | 已核 |
| White Reality Check | Wiley `https://onlinelibrary.wiley.com/doi/10.1111/1468-0262.00152`；Econometrica 68(5), 2000, 1097–1126 | 已核 |
| Hansen SPA | DOI `10.1198/073500105000000063`；JBES 23(4), 2005, 365–380 | 已核（书目页） |
| DSR / PSR 原论文 | SSRN `https://ssrn.com/abstract=2460551`；DOI `10.2139/ssrn.2460551`；JPM 40(5), 2014, 94–107 | 已核 |
| Bailey 作者主页（第二轮审查提供） | `https://davidhbailey.com`（LBNL 退休高级科学家；主页自述与 López de Prado 等合著 backtest overfitting 系列；**主页本身不含 SR₀ 公式**，公式方向以第二轮审查与 F2 待核清单为据，不把主页当公式出处） | 已核（用户文档），仅作作者与系列工作锚点 |
| RC + SPA 权威实现 | `arch.bootstrap.SPA` 官方文档 `https://arch.readthedocs.io/en/latest/multiple-comparison/generated/arch.bootstrap.SPA.html` | 已核 |
| purgedcv（切分/CPCV/CSCV/PBO/DSR/审计） | PyPI `https://pypi.org/project/purgedcv/`；repo `https://github.com/eslazarev/purged-cross-validation`；CITATION.cff：v1.0.4 / 2026-12-02 / Zenodo DOI `10.5281/zenodo.20312695` / MIT | 已核 |
| purgedcv 的 pyOpenSci 评审声明 | 官方评审页未取到 | **待核，不作依据** |
| e-BH 原论文 | `https://arxiv.org/abs/2009.02824`（Wang & Ramdas） | 已核 |
| e-BH 作者实现 | GitHub「e-BH」（Ruodu Wang / Aaditya Ramdas，含 R codes for MAB / correlated z-tests）— 完整 repo URL 未解析 | 待核 |
| Betting CS | `https://arxiv.org/abs/2010.09686`；JRSSB 86(1), 2023-02-16（NSF PAR 页） | 已核 |
| Time-uniform CS | `https://arxiv.org/abs/1810.08240`（Howard, Ramdas, McAuliffe, Sekhon） | 已核 |
| `confseq` 实现 | PyPI `confseq` 0.0.11，Home-Page `https://github.com/gostevehoward/confseq`（经 Wheelodex 元数据指向） | 待核（官方 repo 页未直读） |
| stopped e-BH 的 filtration 条件 | `https://arxiv.org/abs/2502.08539`（Wang, Dandapanthula, Ramdas） | 已核 |
| E-Backtesting | `https://arxiv.org/abs/2609.05089` | 已核 |
| Sequential resetting（含 financial backtesting） | `https://arxiv.org/abs/2610.09339` | 已核 |
| Online FDR / e-GAI | `https://arxiv.org/abs/2506.01452`；Bioconductor `https://bioconductor.org/packages/onlineFDR/`，DOI `10.18129/B9.bioc.onlineFDR`，Bioinformatics 2019 DOI `10.1093/bioinformatics/btz191` | 已核 |
| RLiable 论文 | `https://arxiv.org/abs/2108.13264`；NeurIPS 2021 | 已核（arXiv）；Outstanding 奖项待核 |
| RLiable 实现 | `https://github.com/google-research/rliable` | 已核（README） |
| PRUDEX-Compass | `https://arxiv.org/abs/2302.00586`；作者 PDF `https://personal.ntu.edu.sg/boan/papers/TMLR23-PRUDEX.pdf`（6 轴 **17** 度量） | 已核；TradeMaster 文档「16」待核 |
| FinRL-Meta | `https://arxiv.org/abs/2211.03107`；NeurIPS 2022 D&B 官方 PDF `https://papers.nips.cc/paper_files/paper/2022/file/0bf54b80686d2c4dc0808c2e98d430f7-Paper-Datasets_and_Benchmarks.pdf`；repo `https://github.com/AI4Finance-Foundation/FinRL-Meta` | 已核 |
| FinRL-Meta 期刊版 | DOI `10.1007/s10994-023-06511-w`（Machine Learning 113(5), 2024: 2795–2839） | 待核（书目转录） |
| FinRL Contests | `https://arxiv.org/abs/2504.02281`（2025-04-03，含 evaluation protocols / LLM-engineered signals / 200+ 参赛者 / 100+ 机构 / 20+ 国家） | 已核（arXiv）；ICAIF proceedings 待核 |
| FINSABER | `https://arxiv.org/abs/2505.07078`（*Can LLM-based Financial Investing Strategies Outperform the Market in Long Run?*，滚动窗口、100+ symbols、survivorship 与 data-snooping biases） | 已核（摘要页）；作者字段解析缺失待核 |
| SPO / SPO+（预测到决策） | `https://arxiv.org/abs/1710.08005`（Elmachtoub & Grigas，含 portfolio optimization 实验） | 已核（arXiv）；Management Science 卷期待核 |
| Conformal prediction（可信域） | `https://arxiv.org/abs/2107.07511`（Angelopoulos & Bates，distribution-free / non-asymptotic，扩展至 distribution shift 与 time series） | 已核（摘要页） |
| Adaptive / Bagged CPCV | ScienceDirect 官方文章页 `https://www.sciencedirect.com/science/article/pii/S0950705124011110` | 已核（出版社页）；DOI / 卷期 / 作者待核 |
| PROMOTE「Can We Stop the Backtest Yet」 | 无一手锚点 | **待核，不作依据** |

---

## 7. 当前结论（按停止规则）

**现在能不能宣称方法创新：不能。**

**九项方法中六项判 USE（Purged/Embargo CV、CSCV/PBO、RC、SPA、DSR/PSR、RLiable），三项判 EXTEND（e-BH、betting/e-process、FinRL-Meta/Contests），零项 GAP；八行总覆盖表同样零 GAP——但仅在「这份覆盖清单及其已核查证据范围内」成立，不推出「金融预测评估领域不存在 GAP」**（v1.1 范围限定，第二轮审查要求）。

关键压制来自 2025–2026 年文献与成熟实现：arXiv:2610.09339 把 e-value + test supermartingale 用于 **financial backtesting（序贯区间发现 / 风险度量回测一支）**并给 anytime-valid FDR 界；arXiv:2609.05089 解决 **e-backtesting（风险度量）**样本量；arXiv:2502.08539 形式化 stopped e-BH 的 filtration 陷阱；purgedcv 1.0.4 与 `arch.bootstrap.SPA` 把 2014–2017 年的检验工程化。**但 2610/2609 不等于覆盖所有金融策略评估问题，也不自动解决 H1**；RLiable / PRUDEX / SPO / conformal 提供的是评价工具或条件性方法，「预测到决策」与「可信域」的**金融有效性仍待验证**（v1.1 已降级总表措辞）。

本项目相对现成包的增量是**审计不变量、门禁绊线、双时间戳冻结字段、五站读数通道**，性质是实现审计与工程加固。按规则②，当前唯一定得住的定位是：

> **金融回测统计有效性评估工具 / 现成方法的严格适配层**——不宣称方法创新。

**是否进入下一阶段：不进入。** 按规则③，唯一保留的候选 H1 仍 UNCERTAIN（反例只给构造、本轮不执行），原 H2 已降级为核查清单；不进入代码扩展、不接 API、不训练模型。本阶段到此收口，等待对 v1.1 的复核。

**若复核通过，建议的下一阶段顺序（供审查，不本轮执行）**：① 补第 6 节剩余待核锚点（pyOpenSci、DOI、ICAIF proceedings、confseq repo、PRUDEX 17v16、2610.09339 金融实验段范围）；② 用 purgedcv 与 `arch.SPA` 对 D4 / `eval_smoke` 做公式级对拍（消 F1–F6 与 `dsr_N`/`effective_n_trials` 正确性风险；对拍时按 v1.1 修正后的 N 方向记录高估/低估对 DSR 的影响）；③ 接 rliable + PRUDEX 报告层与 FinRL-Meta 留出期协议，**同时显式设计金融任务总体并声明所用 conformal 覆盖类型**，把「跨时间/跨资产/市场状态/可信域」从「尚未验证」变成有读数的验证项；④ 最后才用 H1 的合成反例（流间相关 + 全局停时）检验 filtration 错配是否真实存在。只有反例在 10,000 次重复下稳定成立、且确认无已发表工作先占，才满足规则③。

**一句话（v1.1 范围限定）**：项目还有值得做的工程与验证工作，但**在这份覆盖清单及已核查证据范围内，没有确认出足以支撑新方法主张的 GAP**；这不等于「金融预测评估领域不存在 GAP」。把现有东西包装成新方法会撞上 2025–2026 年的 e-process 回测文献与 2026 年的成熟开源包。诚实定位为评估工具，是当前证据下唯一站得住的选择。

---

## 8. 独立复核说明（验收要求）

本文件每个 Verdict 后均附「独立复核路径」：给出具体页面/命令/比对夹具与「若一致则主张被否证」的判定式。第 6 节每条链接可直接打开核对；第 4 节保留一个候选 H1（含 filtration 形式化定义、五步必要链条、6 步可复现反例构造、预期读数与证伪条件）与一项降级后的口径一致性检查（原 H2）。凡「待核」项均未用作判定唯一依据；凡「尚未验证」均指本项目未完成证据核查，不代表生态未解决。**本轮 v1.1 未产生任何新的合成读数**，只修改研究判断层措辞与方向；分工、协议冻结状态、历史审计记录、停止规则原文、九项 Verdict 与零 GAP 判定均未改动，因此不存在把合成结果写成真实金融有效性的风险，也不存在借修订新增 GAP 的情况。
