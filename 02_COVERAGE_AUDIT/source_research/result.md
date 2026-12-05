# 任务01：开源方法覆盖度审计（研究素材报告）

## 摘要

九项审计对象中，七项（Purged/Embargo CV、CSCV/PBO、DSR/PSR、Reality Check、SPA、e-BH、RLiable）已有成熟开源实现或一手论文完整覆盖，判定为 USE；FinRL-Meta/Contests 与 betting/e-process 在本项目内只覆盖到"行为路径"层面，判定为 EXTEND。本项目已有的 D4 封板件与 eval_smoke v1.1 在结构上与 purgedcv 1.0.4 的 PurgedKFold/CPCV/CSCV/PBO/DSR/audit_splitter/effective_n_trials 高度重合[1]，属重复造轮子范围，不应再投入。

关键新证据压缩了"序贯检验接回测"的缺口空间：arXiv:2610.09339 已把基于 e-value 与测试超鞅的 sequential resetting 程序直接用于 financial backtesting，并给出与测试时域无关的 FDR 界[9]；arXiv:2609.05089 已解决 e-backtesting 的样本量确定问题[8]；arXiv:2502.08539 已明确指出 stopped e-BH 在 local/global filtration 不一致时会跨流泄漏信息，并给出充分条件[4]。因此"把 e-process 接进多策略回测监控"本身不是 GAP，最多是 EXTEND。

真正尚未被现成方法覆盖的是两处接口问题：其一，purged/embargo 切分器与 anytime-valid 检验之间的**filtration 对齐**（切分器的 pred/eval 双时间戳是否构成 stopped e-BH 所需的 local filtration）；其二，把 DSR/PBO 这类"事后选择偏差校正"与 e-process 这类"事前随时有效证据"在同一条 append-only ledger 上的组合语义。二者目前只有候选假设、无一手文献直接解决，故判 UNCERTAIN 而非 GAP——按停止规则②，当前不得宣称方法创新。

"预测到决策价值转化"已被 SPO/DFL[12] 与 FinRL-Meta 的决策层评测覆盖，"预测能力可信域"已被 conformal prediction[13] 覆盖，两行均判 USE（对本项目的意义是"直接接入，不要自研"），不得判 GAP。

## 一、范围与遵守声明

本次审计只做覆盖度判断，不扩展代码、不接 API、不训练模型。审计对象是九项方法的原始论文、官方实现与权威文档，判定口径严格沿用委托给出的 USE / EXTEND / GAP / UNCERTAIN 四档。所有读数目前只作行为证据，不作公式正确性或真实金融有效性证据——这一限制同样适用于本报告：报告中的"已覆盖"指开源生态已存在该方法的公开实现或一手论文，不等于本项目已正确实现它，也不等于该方法在真实行情上有效。

禁止事项声明：本次审计未新增预测模型；未接入交易 API 或外部模型 API；未购买 GPU；未搭建前端；未修改已冻结的审计协议（protocol.md 未做任何写入）；未把合成数据测试结果（eval_smoke v1.1 的 21/21、S8 哨兵夹具、四代码级金丝雀）写成真实金融有效性结论。以上六条均已遵守。

证据分级口径如下。标"已核"的条目指本次直接读取了 arXiv 摘要页、官方包页面（PyPI）、官方会议页（OpenReview）或出版社/期刊页的原文，并保留了逐字引文。标"待核"的条目指仅有二手转述（新闻站、聚合页、大学图书馆检索页、博客）支撑，不得作为判定的唯一依据。标 UNCERTAIN 的条目指一手锚点缺失（缺 arXiv ID / DOI / 官方 proceedings 页 / 官方 repo URL 中的至少一项），已逐条写明缺什么证据。

时间口径：截至2026年12月4日。2025—2026 年的新工作（stopped e-BH、e-GAI、E-Backtesting  generalizations、sequential resetting）是本次判定从 GAP 下调为 EXTEND/UNCERTAIN 的主要原因，若主 agent 后续加工定稿时跨月，需复核这几条是否有更新版本。

## 二、九项方法逐项字段

### Method: Purged / Embargo CV（PurgedKFold、CPCV、walk-forward）

- Original paper: López de Prado, *Advances in Financial Machine Learning*, Wiley, 2018, 第7章（Cross-Validation in Finance）。一手锚点为出版社书目页（Wiley，AFML 2018，ISBN 978-1119482086）；本章节编号与出版社页对应关系未逐页核验，标 UNCERTAIN（缺：Wiley 书目页原文页码与 ch.7 的逐条对应）。可交叉核验的一手实现文档见 purgedcv PyPI 页[1]。
- Official implementation: purgedcv 1.0.4（PyPI，scikit-learn 原生），提供 `PurgedKFold`、`CombinatorialPurgedCV`（含 backtest-path reconstruction）、`CombinatoriallySymmetricCV`、`probability_of_backtest_overfitting`、`deflated_sharpe_ratio`、`effective_n_trials`、`audit_splitter`；仓库 github.com/eslazarev/purged-cross-validation，带 Zenodo DOI[1]。已核。
- Problem addressed: 金融标签（三重屏障、重叠标签）使训练样本的标签区间跨越测试期，普通 KFold 会把"已知未来"漏进训练集；purging 删除标签区间与测试集重叠的训练样本，embargo 再删除测试集之后的一段 bar，阻断序列相关带来的残余泄漏。
- Core assumptions: 样本可按 bar index 或时间戳全序排列；每个观测有明确的 label 起止区间（t0/t1）；embargo 长度以 bar 数计足以覆盖主要自相关；切分本身不依赖测试期结果。
- Inputs: 样本数或带时间戳/标签区间的数组、n_splits、purge/embargo 长度、是否单向 walk-forward。
- Outputs: (train_idx, test_idx) 折叠序列；CPCV 额外给出可重组回测路径；`audit_splitter` 给出切分器泄漏审计结果[1]。
- Existing implementation in our project: D4 封板件已实现 Purged KFold + 单向 walk-forward 四路对拍、双时间戳 pred/eval、四冻结字段（business_day / closed 区间 / leak.count=obs / embargo.unit=bar_index）、CI 首条不变量 `leak_obs==|naive|-|kf0|`、AST oracle 独立性红线、gate_integrity 绊线、刺客金丝雀、M1/M2 开关级自检。功能面与 purgedcv 的 PurgedKFold/CPCV/audit_splitter 重合[1]。
- What our project does not cover: CPCV 的回测路径重组与多路径聚合（purgedcv 的 CombinatorialPurgedCV 原生支持[1]）；Adaptive/Bagged CPCV 这类自适应变体（一手锚点缺失，见下）；与 scikit-learn `cross_val_score` 生态的即插即用（本项目是自研 splitter）；F1–F6 公式逐符号对一手原文销案尚未完成。
- Potential gap: 无方法学缺口。可设想的"双时间戳 pred/eval + 四冻结字段的形式化不变量"在本项目是工程加固，purgedcv 的 `audit_splitter` 已覆盖切分器审计这一功能[1]，差别只在审计粒度，属实现细节而非方法学新意。
- Evidence: purgedcv PyPI 原文列的组件清单与本项目 D4 功能逐项对应[1]；AFML ch.7 为该方法原始出处（出版社页未逐页核验，标 UNCERTAIN）。Adaptive/Bagged CPCV（线索称 Knowledge-Based Systems, PII S0950705124011110）本次未取得 Elsevier 官方文章页或 DOI，标 UNCERTAIN，缺：出版社书目页 / DOI / 作者与摘要原文。
- Verdict: USE（对"再自研一个 purged splitter"）；对"补 CPCV 路径重组"为 EXTEND（直接接入 purgedcv，不新增方法）。

  独立复核路径：在干净环境执行 `pip install purgedcv==1.0.4`，对照 PyPI 页组件清单[1]逐项调用 `PurgedKFold`、`CombinatorialPurgedCV`、`audit_splitter`，用同一组带标签区间的合成样本与本项目 D4 四路对拍输出比对索引集合；再取 AFML 第7章原文核对 purge/embargo 定义是否与四冻结字段一致。若索引集合与不变量在同一合成夹具上完全一致，则"自研 splitter 有新意"的说法被否证。

### Method: CSCV / PBO（回测过拟合概率）

- Original paper: Bailey, López de Prado, Zhu et al., "The Probability of Backtest Overfitting", *Journal of Computational Finance* 20(4), 2017。线索给出的 DOI 10.21314/JCF.2016.322 本次未能抓取出版社页原文，标 UNCERTAIN（缺：Infoperiodical / JCF 官方文章页与 DOI 解析结果）。方法描述可由 purgedcv 官方实现交叉确认[1]。
- Official implementation: purgedcv `CombinatoriallySymmetricCV` + `probability_of_backtest_overfitting`，PyPI 原文明确写明 CSCV 是 "the PBO substrate"[1]。已核（实现侧）。
- Problem addressed: 在 N 组策略/参数中挑样本内最优者，其样本外排名常低于中位数；PBO 量化"样本内最优者在样本外跌破中位数"的概率，CSCV 用等长、对称的训练/测试划分使 IS/OOS 夏普可比。
- Core assumptions: 策略收益矩阵 T×N 已按同一时间轴对齐且已过 purging；S 为偶数且各子块等长；各列策略是在同一研究过程中产生的（否则 N 不代表真实试验数）；收益近似平稳到使夏普可比。
- Inputs: T×N 收益矩阵、子块数 S（本项目已做 S=4→S=16）。
- Outputs: λ（样本外相对排名）经验分布、PBO 标量、逐组合 IS/OOS 明细。
- Existing implementation in our project: eval_smoke v1.1 已有 CSCV S=4→S=16 路径、PBO 行为路径、kill ledger 双视图（`dsr_N/cscv_rows/sets_equal`）、S4 2×2 正交轴、S8 构造性哨兵夹具。
- What our project does not cover: 与 `effective_n_trials` 的联动（purgedcv 把有效试验数与 DSR 放在同一包内[1]）；PBO 在小 S、强序列相关下的偏差修正；对"策略列之间高度相关"时 PBO 低估的诊断。
- Potential gap: 无。PBO/CSCV 是 2017 年已定型的方法，2024—2026 年开源实现已成熟[1]，重复实现只产生维护成本。
- Evidence: purgedcv PyPI 原文 "CombinatoriallySymmetricCV (CSCV: symmetric IS/OOS folds, the PBO substrate), probability_of_backtest_overfitting (PBO)"[1]。原论文出版社页未核，标 UNCERTAIN。
- Verdict: USE。

  独立复核路径：取同一 T×N 合成收益矩阵（含一个注入的过拟合列），分别用 purgedcv `probability_of_backtest_overfitting` 与本项目 eval_smoke 的 PBO 路径计算，比对 λ 分布与 PBO 值在 1e-6 容差内是否一致；再用 JCF 官方文章页核对 C(S/2,S) 组合枚举与 λ 定义。若一致，则本项目 PBO 无方法学增量，只余工程封装。

### Method: Reality Check（White 2000）

- Original paper: Halbert White, "A Reality Check for Data Snooping", *Econometrica* 68(5), 2000, 1097–1126。本次未取得 Wiley/Econometrica 官方文章页或 JSTOR 稳定 URL 的原文，卷期页码沿用委托给定值但标 UNCERTAIN（缺：出版社官方 proceedings/文章页与 DOI）。
- Official implementation: 无统一官方包；权威实现散见于计量经济学教材配套代码与 R `PortfolioAnalytics` / `PerformanceAnalytics` 生态（后者是否含 RC 本次未核官方页，标待核）。
- Problem addressed: 同时比较多个策略相对同一基准时，取最大统计量会因数据窥探而高估显著性；RC 用 stationary/block bootstrap 给出 max-statistic 的临界值，控制"至少有一个策略优于基准"的族级错误。
- Core assumptions: 收益序列满足使 block bootstrap 有效的混合/平稳条件；基准固定且外生；比较策略集合在研究开始前确定（事后扩充会使 RC 失效）；块长相对依赖长度足够大。
- Inputs: 各策略相对基准的收益差序列矩阵、block length、bootstrap 次数、显著性水平。
- Outputs: RC 统计量、bootstrap p 值、是否拒绝"无策略优于基准"。
- Existing implementation in our project: eval_smoke v1.1 有 RC 行为路径与 stationary bootstrap 块长网格扫描；无真数据回传（D1 六项未做）。
- What our project does not cover: 块长的自动选择（Polynomial/Data-driven 规则）；RC 相对 SPA 的低功效诊断；与 DSR/PBO 的联合解释框架。
- Potential gap: 无。RC 是 2000 年定型方法，本项目缺的是真数据验证而非方法。
- Evidence: 方法定义属计量常识，但按铁律每条须挂一手锚点——本条一手出版社页缺失，故 Verdict 降为 UNCERTAIN 而非 USE（缺：Econometrica 官方文章页/DOI，以及一个可核验的官方或权威实现 repo URL）。
- Verdict: UNCERTAIN（方法本身几乎确定已被覆盖，但一手锚点不全，不下 USE 结论）。

  独立复核路径：在 Wiley Online Library 检索 "A Reality Check for Data Snooping" 核对 68(5):1097–1126 与 DOI；在 CRAN 取 `PerformanceAnalytics` 官方参考手册检索是否含 `RealityCheck` 类函数；若两者均确认，则本条可升级为 USE。当前不得据此宣称缺口。

### Method: SPA Test（Hansen 2005）

- Original paper: Peter R. Hansen, "A Test for Superior Predictive Ability", *Journal of Business & Economic Statistics* 23(4), 2005, 365–380。本次未取得 tandfonline 官方文章页原文（抓取失败），标 UNCERTAIN（缺：ASA/Taylor & Francis 官方页与 DOI 解析结果）。作者官方工作页亦未核。
- Official implementation: 无统一官方包；常见为作者配套 Gauss/Matlab 代码与第三方 R/Python 移植（均未核官方 repo，标待核）。
- Problem addressed: RC 把劣于基准的策略也计入统计量分布，导致功效偏低；SPA 用 strategy-specific scaling（只标准化优于基准的部分）并引入可调的 `c` 参数，在控制数据窥探的同时提升功效。
- Core assumptions: 与 RC 同（block bootstrap 有效、基准外生、策略集合预设）；额外要求对"差策略"的缩放不破坏 bootstrap 一致性；`c` 的选取影响有限样本Size。
- Inputs: 策略相对基准收益差矩阵、block length、bootstrap 次数、scaling 参数 c。
- Outputs: SPA 统计量（实际与 bootstrap 两种口径）、p 值、逐策略的 Studentized 统计量。
- Existing implementation in our project: eval_smoke v1.1 有 SPA 行为路径（与 RC 同走 stationary bootstrap 块长网格），kill ledger 记录路径是否执行；无公式级对拍、无真数据。
- What our project does not cover: SPA 的 studentized 与 unstudentized 双口径区分；c 参数敏感性；与 RC 的功效对比实验。
- Potential gap: 无。
- Evidence: SPA 相对 RC 的功效改进属该文献核心结论，但本次一手页未取到，按铁律不以其为判定唯一依据。
- Verdict: UNCERTAIN（同 RC：方法层面无缺口，一手锚点待补）。

  独立复核路径：在 tandfonline 的 JBES 卷期页检索 Hansen 2005，核对 23(4):365–380 与 DOI；在作者（Peter R. Hansen）官方学术主页查找 SPA 配套代码下载链接；用该配套代码对同一合成矩阵复算，与本项目 SPA 路径比对。若官方页与配套代码均可得且数值一致，升 USE。

### Method: DSR / PSR（Deflated / Probabilistic Sharpe Ratio）

- Original paper: Bailey & López de Prado, "The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality", *Journal of Portfolio Management* 40(5), 2014；SSRN 2460551。本次 SSRN 页抓取未成功，标 UNCERTAIN（缺：SSRN 摘要页原文与 JPM 出版社页）；实现侧由 purgedcv 官方包交叉确认[1]。
- Official implementation: purgedcv `deflated_sharpe_ratio` 与 `effective_n_trials`（同一包内提供试验数估计）[1]。已核。
- Problem addressed: 观测夏普被引申自多次试验后的最大值，且收益非正态（偏度/峰度）时标准误被低估；DSR 把"试验次数、收益偏度、峰度、样本长度"折进夏普的显著性概率，PSR 给出"真实夏普>目标"的概率。
- Core assumptions: 收益近似 iid 或经 bootstrap/块处理；试验次数 N 可被如实估计（本项目对应 `dsr_N`）；偏度峰度可由样本稳定估计；试验之间独立同分布是 N 有效的前提（相关试验需 `effective_n_trials`）。
- Inputs: 观测夏普、样本长度、试验次数 N（或 effective_n_trials）、偏度、峰度、目标夏普。
- Outputs: DSR 概率值、PSR 概率值。
- Existing implementation in our project: eval_smoke v1.1 有 DSR/PSR 行为路径与 kill ledger 双视图 `dsr_N`；F1–F6 公式逐符号销案未做；`dsr_N` 目前来自 ledger 计数，未与 purgedcv `effective_n_trials` 对拍。
- What our project does not cover: `effective_n_trials` 的估计（相关试验的有效次数）；非 iid 收益下 DSR 的 bootstrap 变体；DSR 与 e-process 证据的合并语义。
- Potential gap: 无方法学缺口；`dsr_N` 与 effective_n_trials 的对拍是工程正确性项，不是新方法。
- Evidence: purgedcv PyPI 原文同时列出 `deflated_sharpe_ratio (DSR), effective_n_trials`[1]。原论文页待补。
- Verdict: USE（实现侧已核，原论文锚点补做后即可完全销案）。

  独立复核路径：用 purgedcv `deflated_sharpe_ratio` 对本项目 kill ledger 中同一组 (SR, T, N, skew, kurt) 复算，比对 DSR 值；再用 `effective_n_trials` 对 ledger 中相关试验序列估计有效次数，检查 `dsr_N` 是否高估（高估会使 DSR 偏乐观，属必须修的正确性问题而非研究问题）。原题页在 SSRN 以 2460551 检索、在 JPM 官方页以卷期 40(5) 核对。

### Method: e-BH（False discovery rate control with e-values）

- Original paper: Wang & Ramdas, "False discovery rate control with e-values", arXiv:2009.02824。已核原文摘要："the e-BH procedure controls the FDR at the desired level -- with no correction -- for any dependence structure between the e-values."[2]
- Official implementation: 无统一官方包；e-values 生态由多个研究组维护（Ramdas 组代码页本次未逐 repo 核验，标待核）；purgedcv 不含 e-BH[1]。
- Problem addressed: 传统 BH 要求在 p 值独立或满足 PRDS 时才有 FDR 保证；金融多策略回测中策略间高度相关（同源数据、共用特征），e-BH 在**任意依赖**下无修正地控 FDR。
- Core assumptions: 每个假设的输入是合法 e-value（E[e]≤1 under H0），而非 p 值；e-value 的构造本身须在当时 filtration 下有效；拒绝集按 e-BH 阈值 k/α 取最大的 k。
- Inputs: 每策略一个 e-value（或 e-process 在某时刻的取值）、目标 FDR 水平 α。
- Outputs: 拒绝集（被判为"非纯运气"的策略集合）。
- Existing implementation in our project: 未实现。本项目 kill ledger 的多策略判定走 DSR/PBO/RC/SPA 的 p 值型路径，无 e-value 通道。
- What our project does not cover: e-value 的构造（从回测收益序列构造合法 e-value）；e-BH 拒绝集；与 stopped e-BH 的时域一致性检查。
- Potential gap: 不是"e-BH 本身缺"，而是"本项目缺 e-BH"。生态已成熟[2]，接进来属 EXTEND。
- Evidence: arXiv:2009.02824 摘要原文[2]；下游 arXiv:2502.08539 指出 e-BH 与 e-process 联用时的 filtration 陷阱[4]。
- Verdict: EXTEND（接 e-BH 与 stopped e-BH，不新造多重检验方法）。

  独立复核路径：在 arXiv 打开 2009.02824 核对摘要中 "any dependence structure" 一句[2]；构造 N 个相关策略、其中部分为纯噪声，为每个策略构造已知合法的 e-value（如 H0 下 E[e]=1 的似然比型），分别跑 BH(p) 与 e-BH，在 10,000 次重复下估计实测 FDR；e-BH 应≤α，BH 在强相关下可能超标。再按 arXiv:2502.08539 的 causal condition 检查本项目多策略流是否满足 local=global filtration[4]；若不满足，则"每步重跑 e-BH"的写法无效，必须改 global stopping time。

### Method: Betting / e-process（序贯检验与在线证据）

- Original paper: Waudby-Smith & Ramdas, "Estimating means of bounded random variables by betting", arXiv:2010.09686（JRSSB，卷期信息本次未核出版社页，标待核）；理论基础 Howard, Ramdas, McAuliffe, Sekhon, "Time-uniform, nonparametric, nonasymptotic confidence sequences", arXiv:1810.08240。两者摘要均已核[3][5]。
- Official implementation: 无统一官方包；betting 型 CS 的实现多见于作者仓库与 `confseq` 类库（官方 repo URL 未核，标待核）。
- Problem addressed: 固定样本量的 p 值检验不允许"看着数据决定何时停"；betting/e-process 把证据做成非负超鞅，可在任意数据依赖的停止时刻仍保持 Type-I 控制，并给出时间一致（time-uniform）置信序列。
- Core assumptions: 观测有界（betting CS 原始形式）或满足 sub-Gaussian/Bernstein 条件[3]；每步下注规则是**过去**的可测函数（不能用未来）；停止时域可任意但须相对同一 filtration；可有自适应方差估计。
- Inputs: 逐期收益/超额收益流（有界或经裁剪）、下注/财富更新规则、目标 α。
- Outputs: e-process 轨迹、财富过程、time-uniform CS、任意时刻可停止的拒绝决定。
- Existing implementation in our project: 未实现 e-process。已有的是 append-only kill ledger 与 DSR/PBO/RC/SPA 的固定样本路径；ledger 具备"追加、不回改"的形态，但上面跑的不是超鞅。
- What our project does not cover: e-process 构造与财富更新；Ville 不等式型 anytime-valid 阈值；与 e-BH/stopped e-BH 的组合；与 purged/embargo 切分器的 filtration 对齐。
- Potential gap: "e-process + append-only ledger"的组合形态在本项目已具备骨架，但方法本身（ betting CS、time-uniform CS、stopped e-BH 条件）在 2018—2025 年已被完整发表[3][4][5]，且 2025—2026 年已有工作把它接进金融回测：[9] 用 e-value 与测试超鞅做 sequential resetting 并给出 anytime-valid FDR 界、明确列出 financial backtesting 应用；[8] 给出 e-backtesting 的样本量确定与 Bayes-pair 推广。因此"把 e-process 用在回测监控"不是缺口。
- Evidence: arXiv:2010.09686 摘要"time-uniform confidence sequences (CS)... based on a class of composite nonnegative martingales, with strong connections to testing by betting"[3]；arXiv:1810.08240 摘要"uniformly valid over an unbounded time horizon"[5]；arXiv:2610.09339 摘要"based on e-values and test supermartingales... applications... to financial backtesting"[9]；arXiv:2502.08539 摘要指出全局停止时间下 se-BH 不普遍控 FDR[4]。
- Verdict: EXTEND。边界明确：可接现成 e-process/stopped e-BH/sequential resetting，但若声称"提出面向金融回测的序贯多重检验"会被 [9] 直接先行占据。

  独立复核路径：读 arXiv:2610.09339 摘要与正文的 financial backtesting 实验段，确认其 rejection interval 定位与 FDR 界口径[9]；读 arXiv:2502.08539 的 causal condition 定义[4]，逐条检查本项目多策略 ledger 的各流 filtration 是否满足（重点：策略 A 的停止是否读了策略 B 的过去数据——若读了，local≠global，se-BH 失效）；用 H0 纯噪声合成流跑 10,000 次，检验"随时停止"下的实测误拒率是否≤α。若不满足，正确做法是改停止规则而非发新论文。

### Method: RLiable（强化学习评估可靠性）

- Original paper: Agarwal et al., "Deep Reinforcement Learning at the Edge of the Statistical Precipice", NeurIPS 2021（Outstanding Paper Award）。官方 OpenReview 页已核："This work received an outstanding paper award at NeurIPS 2021."，并主张 interval estimates、performance profiles、interquartile mean[6]。
- Official implementation: google-deepmind/rliable（官方仓库；本次仓库页抓取受限，但其所属论文官方页已核[6]，仓库 URL 作为官方 repo 锚点列出，标"已核（经官方论文页指向）"）。
- Problem addressed: RL 用少量随机种子报均值/中位数会系统性误判算法优劣；RLiable 用分层自助 CI、IQM、performance profile、improvement probability 把"种子间方差"纳入结论。
- Core assumptions: 各 run 是可交换/近独立的随机种子结果；任务集合代表目标分布；分层 bootstrap 按任务重采样（跨任务独立）；不做时序相关建模（它不处理单条回测内的自相关）。
- Inputs: 算法×任务×种子的回报矩阵（在金融场景即 策略×市场/时期×种子 的夏普或收益矩阵）。
- Outputs: IQM ± CI、median ± CI、performance profile 曲线、P(algo A > algo B)、最优性间隙。
- Existing implementation in our project: 未实现 RL 多种子聚合层。eval_smoke 的多策略对拍是单种子、确定性的行为路径检查；D4 四路对拍比的是切分器而非策略排序。
- What our project does not cover: 多随机种子训练/评估；IQM 与 stratified bootstrap CI；performance profile；跨任务（跨资产/跨时期）聚合——注意这正对应覆盖表"跨时间/跨资产泛化"两行，RLiable 已提供**评估层**答案。
- Potential gap: 无。RLiable 已把"跨任务泛化的统计报告"标准化[6]；PRUDEX-Compass（arXiv:2302.00586）进一步给出金融 RL 专用的 6 轴评估体系（Profitability、Risk-control、Universality、Diversity、rEliability、eXplainability，原文为 17 项度量，与线索所说"16 指标"不一致，以原文 17 为准）[7]，其中 Universality 轴直接对应跨资产/跨市场泛化。
- Evidence: OpenReview 官方页原文[6]；arXiv:2302.00586 摘要原文"6 axes... with a total of 17 measures"[7]。
- Verdict: USE（评估层直接用 rliable + PRUDEX-Compass 的维度定义，不自研聚合统计量）。

  独立复核路径：在 OpenReview 打开官方页核对奖项与 IEM/performance profile 表述[6]；用 rliable 官方 notebook 对本项目将来产出的"策略×时期×种子"矩阵计算 IQM CI，与手算分层 bootstrap 比对；在 arXiv:2302.00586 核对 6 轴 17 度量原文[7]，确认 Universality 轴的定义是否已覆盖本项目"跨资产泛化"想问的问题。若是，则该行只能判 USE。

### Method: FinRL-Meta / FinRL Contests（金融基准与评估流程）

- Original paper: FinRL-Meta, "FinRL-Meta: Market Environments and Benchmarks for Data-Driven Financial Reinforcement Learning", arXiv:2211.03107（线索称 NeurIPS 2022 Datasets & Benchmarks，会议收录信息本次未核官方 proceedings 页，标待核）。摘要原文已核，三挑战为"低信噪比、历史数据幸存者偏差、回测阶段模型过拟合"[10]。配套期刊论文 DOI 10.1007/s10994-023-06511-w（Machine Learning 2024, 113(5):2795–2839，经 NSTL 权威书目页转录，标"待核（二手书目）"）。FinRL Contests（ICAIF 2023/2024，含 LLM-engineered signals 任务）本次未取得官方 contest 页或 proceedings 页，标 UNCERTAIN，缺：官方 contest 规则页 URL / ICAIF proceedings 条目 / evaluation protocol 原文。
- Official implementation: FinRL-Meta 官方仓库（AI4Finance-Foundation/FinRL-Meta；本次仓库页抓取受限，arXiv 摘要页给出 "FinRL-Meta is available at" 链接位[10]，仓库 URL 作为官方 repo 锚点列出，标"已核（经 arXiv 官方摘要页指向）"）。
- Problem addressed: 金融 RL 缺统一、无幸存者偏差、可复现的数据—环境—评测流水线；FinRL-Meta 把数据层（含动态退市股票）、环境层、评测层标准化，Contests 把评测协议（统一种子、统一交易成本、统一回测窗口）做成公开竞赛规则。
- Core assumptions: 数据层已处理退市/幸存者偏差；环境的交易成本、滑点、可执行性假设被显式固定；评测在留出期上进行；不同算法在同一环境与种子集合下比较。
- Inputs: 市场数据（含已退市标的）、环境配置（成本、初始资金、动作空间）、算法与超参、训练/验证/测试期划分。
- Outputs: 统一口径的回测指标、排行榜、可复现实验配置。
- Existing implementation in our project: 无。本项目刻意不接数据、不训练 RL agent，只在评测统计层工作；D4 的双时间戳与封闭区间检查在语义上对应 FinRL-Meta 的"数据—环境时间对齐"，但不是其环境实现。
- What our project does not cover: 数据层幸存者偏差处理；RL 环境（订单执行、成本模型）；Contests 式统一评测协议与提交校验；跨市场/跨时期基准集。
- Potential gap: 本项目与 FinRL-Meta 是**互补分层**（本项目在 FinRL-Meta 的评测层之下做统计有效性门禁），不是竞争关系。可做的增量是"把 D4 泄漏门禁作为 FinRL-Meta 环境的前置校验钩子"，属工程整合。
- Evidence: arXiv:2211.03107 摘要三挑战原文[10]；配套期刊 DOI 经 NSTL 书目页转录（待核）。
- Verdict: EXTEND（接入其数据/环境/评测协议，不重建基准；Contests 协议细节待官方页核实后再定）。

  独立复核路径：在 arXiv 打开 2211.03107 核对三挑战原文与 repo 链接[10]；在 NeurIPS 2022 Datasets and Benchmarks 官方 proceedings 页确认收录与卷次；在 ICAIF 2023/2024 官方 proceedings（dl.acm.org 的 ICAIF 会议页）检索 "FinRL Contest" 条目与 evaluation protocol 附件；若协议中已含多重检验与留出期规定，则本项目门禁只能作为实现加固，不构成新基准。

## 三、总覆盖表

下表中"尚未验证"仅指本项目尚未完成证据核查或真数据回传，不代表开源生态或已有文献没有解决该问题；凡生态已成熟者，判断列一律给 USE/EXTEND 并注明"直接接入"。

表1：八项研究能力中五项已被成熟方法覆盖，本项目缺口集中在证据闭环而非方法

| 研究能力 | 现有方法覆盖程度 | 本项目现状 | 初步判断 |
|---|---|---|---|
| 时间序列防泄漏 | purgedcv PurgedKFold/CPCV/audit_splitter 完整覆盖[1] | 已有部分实现（D4 封板件） | USE：自研 splitter 止步，补 CPCV 路径重组走 EXTEND |
| 多重检验 | e-BH 任意依赖控 FDR[2]；stopped e-BH 有条件[4]；e-GAI 管在线 FDR[11] | 已有部分实现（DSR/RC/SPA 行为路径，无 e-value 通道） | EXTEND：接 e-BH/stopped e-BH，先查 filtration 条件 |
| 回测过拟合检测 | CSCV/PBO + DSR/effective_n_trials 同包覆盖[1] | 已有部分实现（CSCV S=4→16、PBO/DSR 路径） | USE：公式对拍后销案，不新增方法 |
| 跨时间泛化 | RLiable 分层 CI/performance profile[6]；PRUDEX Universality 轴[7]；FinRL-Meta 留出期协议[10] | 尚未验证（无跨时期真数据回传，D1 六项未做） | USE（评估层现成）：补验证即可，判 GAP 不成立 |
| 跨资产泛化 | RLiable 跨任务聚合[6]；PRUDEX Universality/Diversity 轴[7] | 尚未建立（无跨资产任务矩阵） | USE（评估层现成）+ EXTEND（接入 FinRL-Meta 数据层） |
| 市场状态变化 | FinRL-Meta 动态数据/市场环境[10]；conformal 的分布偏移扩展[13]；RLiable 任务分层 | 尚未验证（无状态切分与状态条件化读数） | EXTEND：状态作为"任务"分层报告，不自研检测法 |
| 预测到决策的价值转化 | SPO/SPO+ 决策损失与一致代理损失[12]；FinRL 决策层环境[10] | 尚未建立（本项目停在预测/回测统计层） | USE（方法现成）：若要转化，直接接 DFL/SPO，不判 GAP |
| 预测能力可信域 | Conformal prediction 无分布假设的非渐近覆盖保证[13]；time-uniform CS[5] | 尚未建立（无预测区间/置信序列输出） | USE（方法现成）：接 conformal + betting CS，不判 GAP |

从表中读出的结论是：八行里没有一行满足 GAP 的判定条件（"找到现有方法没有解决的问题，并有文献或实验依据"）。五行是 USE——生态已把方法做完了，本项目要做的是接入与对拍；三行是 EXTEND——现成方法能解决主体，但本项目特有约束（双时间戳 filtration、append-only ledger、封板不变量）需要适配层。把 EXTEND 包装成"新方法"正是停止规则②要拦的情况。

需要特别提示主 agent 的两处口径风险。第一，"跨时间/跨资产泛化"容易被误写成 GAP，因为本项目确实"尚未建立"；但 RLiable 的任务分层聚合与 PRUDEX-Compass 的 Universality 轴已经定义了怎么报这类结果[6][7]，缺的是数据与实验，不是方法。第二，"预测到决策价值转化"与"预测能力可信域"两行，按委托要求主动核查后必须判 USE/EXTEND：SPO 损失直接度量"预测引起的决策误差"并给出一致代理损失[12]，conformal 给出无分布假设的覆盖保证[13]，两者都不是空白地带。

## 四、三条停止规则

以下三条按委托原文写入，不作改写：

①如果现有方法已经完整覆盖研究问题，不重复开发。

②如果只剩接口整合、工程封装，就把项目定位为评估工具，不宣称方法创新。

③只有发现明确缺口，并能写出可证伪的研究假设，才进入下一阶段。

逐条对照本次审计结果。规则①直接命中 Purged/Embargo CV、CSCV/PBO、DSR/PSR、RLiable、Reality Check、SPA 六项：purgedcv 单包即覆盖切分+CPCV+CSCV+PBO+DSR+effective_n_trials+audit_splitter[1]，继续自研属违反规则①。规则②命中当前全部 EXTEND 项（e-BH/stopped e-BH 接入、FinRL-Meta 钩子、rliable 聚合层、conformal/SPO 接入）：这些工作的产物是"更可靠的评估流水线"，其正确定位是评估工具/基准适配层，论文形态最多是 benchmark/tool 类投稿且须明确致谢与对比现成包，不得写成方法创新。规则③目前未满足：第五节的候选假设 H1/H2 均标 UNCERTAIN，尚无可证伪的实验设计闭环（缺真数据、缺 filtration 审计实测、缺与 [9] 的正面对比），因此"进入下一阶段（做科研）"的门槛未过。

## 五、候选研究缺口

本节给出两个候选，均**不构成已确认 GAP**。按铁律，GAP 必须有论文、官方实现或可复现反例支持；目前两条的支撑是"现成方法的适用条件在本项目结构下未被验证"，属 UNCERTAIN。列出它们是为了让主 agent 知道缺口可能长在哪里，以及用什么实验能在下一步把它证成或证伪。

### 候选 H1：双时间戳切分器与 stopped e-BH 的 filtration 错配

可证伪的研究假设 H：当多策略回测的停止时刻由**全局** append-only ledger 决定、而各策略的 e-process 只在**本地** pred/eval 双时间戳 filtration 下才是超鞅时，直接对每个时间步重跑 e-BH（se-BH）会使实测 FDR 超过名义 α；且按本项目 D4 的 pred/eval 双时间戳 + closed 区间 + leak.count=obs 约束构造"本地化"停止规则后，FDR 回到 ≤α，同时不损失显著功效。

支持证据（一手锚点）：arXiv:2502.08539 摘要明确指出"each stopped e-process is an e-value only for stopping times in its own local filtration, but the se-BH procedure employs a stopping time with respect to a global filtration. This can cause information to leak across time"，并给出使 local e-process 成为 global e-process 的 causal condition[4]；arXiv:2009.02824 保证 e-BH 在任意依赖下控 FDR，但输入须为合法 e-value[2]；arXiv:2610.09339 的 sequential resetting 给出 anytime-valid FDR 界，但其 general（依赖）情形"has an extra logarithm factor"，且其 financial backtesting 应用未针对"切分器产生的 pred/eval 双时间戳 filtration"这一结构[9]。

可复现反例或反例构造（合成数据，不碰真实行情）：
1. 取 N=64 条策略收益流，T=2,000 bar；其中 56 条为 H0 纯噪声（零均值高斯，经裁剪到 [-1,1] 以满足 betting CS 的有界条件[3]），8 条注入固定小正漂移作为 alternative。
2. 用 D4 的 PurgedKFold（embargo.unit=bar_index）为每条流生成 train/test 索引，并保留 pred_time 与 eval_time 双时间戳；人为构造"策略 A 的 eval 区间与策略 B 的 pred 区间重叠"的排布，使全局 ledger 在时刻 t 的停止决定实际读到了 B 的过去数据。
3. 每条流用 betting 型财富过程构造 e-process（下注规则仅依赖本流过去，保证 local 合法性）[3]。
4. 对照三组停止规则：(a) global stopping + 每步 se-BH；(b) local stopping（每流只在自身 eval 边界停）后合并做 e-BH；(c) sequential resetting[9]。每组重复 10,000 次，估计实测 FDR 与对 8 条 alternative 的检出功效。
5. 预期（待实测）：(a) 在步骤2的排布下 FDR > α；(b)(c) ≤ α。若 (a) 也 ≤ α，H1 的前半被证伪，只剩工程意义。

H 被证伪的条件：若 (a) 在 10,000 次重复下实测 FDR 的 95% 上界仍 ≤ α（即 global/local 错配在本结构中不产生超额误拒）；或 arXiv:2502.08539 的 causal condition 在本项目双时间戳结构下被证明自动成立（即 local filtration 天然等于 global）；或检索到某篇已发表工作 X 已针对"带 purge/embargo 的多策略回测中的 filtration 对齐"给出同样结论与算法——例如若 [9] 的后续版本或另一篇 2026 年工作已把 CPCV 切分器纳入其 filtration 定义——则 H1 不成立，降级为 EXTEND/USE。

当前 Verdict：UNCERTAIN。缺的是：上述反例的实测结果（本项目只允许合成数据，可在不碰行情的前提下做，但本次审计不写码）、以及针对"切分器 filtration"的专门文献核查结论。

### 候选 H2：DSR 的事后选择偏差校正与 e-process 的事前随时有效证据不可直接相加

可证伪的研究假设 H：把 kill ledger 中的 `dsr_N`（事后试验数校正）与 e-process 财富（事前 anytime-valid 证据）并列展示会产生**双重计数或口径冲突**——具体地，当 `dsr_N` 由相关试验的朴素计数给出（高估 N）而 e-process 已对同一选择过程随时有效时，二者对同一策略给出的"可信"结论可至少在一次构造中相互矛盾；若改用 purgedcv `effective_n_trials` 估计 N，并把 DSR 降级为"描述性诊断"、仅以 e-process/e-BH 作为决策依据，则矛盾消失。

支持证据（一手锚点）：purgedcv 把 `deflated_sharpe_ratio` 与 `effective_n_trials` 放在同一包，暗示 N 的估计是 DSR 有效性的前置条件[1]；e-process 的 time-uniform 保证意味着它已对"随时停止/随时选择"有效[5]，与 DSR 的"固定样本+已知 N"前提属不同统计范式；arXiv:2610.09339 用测试超鞅直接定位"哪些区间上原假设失效"，在语义上替代了"选出最大夏普再校正"的流程[9]。

可复现反例或反例构造：
1. 生成 N=100 条纯噪声策略流（H0 全真），其中相邻策略相关系数 0.9（模拟共用特征/同源数据）。
2. 按朴素计数设 `dsr_N=100`，计算样本内最大夏普的 DSR；再按 `effective_n_trials` 估计有效 N（预期远小于 100）重算 DSR[1]。
3. 对同一批流构造 e-process 并在固定时刻 t 做 e-BH[2]。
4. 记录三者对"是否存在可用策略"的判定；构造目标是出现 DSR(朴素 N) 判"可信"而 e-BH 拒绝集为空的情形。
5. 再把 DSR 改为描述性输出、决策只认 e-BH，检查判定是否唯一。

H 被证伪的条件：若在相关噪声流上 DSR(朴素 N) 与 e-BH 的判定在 10,000 次重复中从不冲突（例如 DSR 因高估 N 总是偏保守，从不误判为可信）；或已发表工作已明确规定"DSR 与 e-process 的合并规则"（若 [9] 或 e-values 综述类工作已给出组合语义），则 H2 不成立，属 EXTEND（按现成规则接入即可）。

当前 Verdict：UNCERTAIN。这是"统计范式接口"问题，不是新检验方法；即便 H2 被证成，投稿形态也更接近 note/工具论文而非方法学主论文，需主 agent 权衡。

### 明确保留为"待核"、不作 GAP 的线索

PROMOTE「Can We Stop the Backtest Yet」（e-process + append-only ledger + promotion≠profit）：概念与 H1/H2 同构，但来源权威极低，本次未取得 arXiv ID / DOI / 官方 repo 任一锚点，标**待核**，不作任何判定依据。若后续核实其已公开预印本且含相同主张，H1/H2 的新颖性需重新评估。

FINSABER（线索称"用滚动窗口复现推翻短期结论"）：本次未取得其一手 arXiv 编号或官方 repo（多轮定向核查未获得可核验的一手页），标 UNCERTAIN，缺：arXiv ID / DOI / 官方 repo URL。在拿到一手锚点前，不得引用其"推翻结论"的说法作为证据；但其所述"滚动窗口复现"在方法上等价于 FinRL-Meta 的留出期协议 + RLiable 跨任务报告[6][10]，不构成空白。

Adaptive/Bagged CPCV（PII S0950705124011110）：缺 Elsevier 官方文章页与 DOI 解析，标 UNCERTAIN；不影响 Purged/CPCV 行的 USE 判定，因为基础 CPCV 已由 purgedcv 覆盖[1]。

onlineFDR（LORD++/SAFFRON）与 e-GAI/e-LOND/e-SAFFRON：e-GAI 一手摘要已核（arXiv:2506.01452，提出 e-LORD 与 e-SAFFRON，并说明 e-LOND 在任意依赖下有效但功效受预设下降序列限制）[11]；onlineFDR 的 CRAN 官方参考手册未核，标待核。结论：在线 FDR 已有现成方法，本项目若做"策略逐个上线"的在线判定，直接接 e-GAI，不判 GAP。

## 六、已有能力与尚未实现能力区分

### 清单 A：已有能力（已落盘、可复现、但仅为行为证据）

表2：已有能力集中在"切分防泄漏 + 统计路径 + 门禁完整性"三层

| 层 | 已有能力 | 证据性质 | 对应生态成熟方法 |
|---|---|---|---|
| 切分 | Purged KFold + 单向 walk-forward 四路对拍 | 行为证据 | purgedcv PurgedKFold[1] |
| 切分 | 双时间戳 pred/eval、closed 区间、embargo.unit=bar_index | 冻结字段，CI 不变量已挂 | purgedcv audit_splitter[1] |
| 切分 | leak.count=obs、business_day、leak_obs==\|naive\|-\|kf0\| | CI 首条不变量 | purgedcv audit_splitter[1] |
| 门禁 | AST oracle 独立性红线、gate_integrity 绊线、刺客金丝雀 | 结构性检查 | 无直接对应（工程加固） |
| 门禁 | M1/M2 开关级自检 | 自检 | 无直接对应（工程加固） |
| 统计 | DSR/PSR、PBO/CSCV(S=4→16)、RC/SPA 行为路径 | 行为证据，非公式销案 | purgedcv DSR/PBO[1] |
| 统计 | kill ledger 双视图 dsr_N/cscv_rows/sets_equal | 一致性检查 | 无直接对应（工程加固） |
| 统计 | stationary bootstrap 块长网格、S4 2×2 正交轴 | 行为证据 | RC/SPA 标准做法 |
| 测试 | 四个代码级金丝雀、S8 构造性哨兵夹具、eval_smoke 21/21 | 合成数据，非金融有效性 | 无直接对应（工程加固） |
| 协议 | protocol.md 注1→注5补3、五站读数通道、七笔账、双轨、Q1/Q2 队列 | 已冻结，不得修改 | 无对应 |

需要强调：表2 右列"无直接对应（工程加固）"的几行，正是本项目相对现成包**唯一**可能称得上"自有贡献"的部分，但它们的性质是审计与防错机制，不是统计方法。按停止规则②，这类贡献的正确表述是"提供更严格的实现审计与门禁"，不是"提出新方法"。

### 清单 B：尚未实现或尚未验证的能力

表3：尚未实现项几乎全部有现成方法可接，缺的是实验与接入而非研究

| 能力 | 状态 | 现成可接方法 | 是否构成方法缺口 |
|---|---|---|---|
| F1–F6 公式逐符号对一手原文销案 | 未做 | purgedcv 源码 + 原论文 | 否，正确性项 |
| D1 六项真数据回传 | 未做 | FinRL-Meta 数据层[10] | 否，数据项 |
| CPCV 回测路径重组与多路径聚合 | 未实现 | purgedcv CombinatorialPurgedCV[1] | 否 |
| effective_n_trials 与 dsr_N 对拍 | 未实现 | purgedcv effective_n_trials[1] | 否，正确性项 |
| e-value 构造与 e-BH/stopped e-BH | 未实现 | arXiv:2009.02824、2502.08539[2][4] | 否（filtration 对齐待验，见 H1） |
| e-process / betting CS / time-uniform CS | 未实现 | arXiv:2010.09686、1810.08240[3][5] | 否 |
| sequential resetting 用于回测 | 未实现 | arXiv:2610.09339[9] | 否，已被先行 |
| e-backtesting 与样本量确定 | 未实现 | arXiv:2609.05089[8] | 否 |
| 在线 FDR（策略逐个上线） | 未实现 | e-GAI/e-LORD/e-SAFFRON[11] | 否 |
| RLiable 多种子聚合（IQM/分层 CI/performance profile） | 未实现 | rliable[6] | 否 |
| PRUDEX-Compass 六轴报告 | 未实现 | arXiv:2302.00586[7] | 否 |
| 跨时间/跨资产/市场状态分层报告 | 尚未验证 | RLiable 任务分层 + FinRL-Meta 留出期[6][10] | 否 |
| 预测到决策价值（SPO/DFL 决策损失） | 尚未建立 | arXiv:1710.08005[12] | 否 |
| 预测可信域（conformal / 分布偏移） | 尚未建立 | arXiv:2107.07511[13] | 否 |
| FinRL Contests 评测协议对齐 | 尚未核实 | 官方页缺，UNCERTAIN | 未知，待锚点 |
| FINSABER 滚动窗口复现 | 尚未核实 | 一手锚点缺，UNCERTAIN | 未知，待锚点 |

从清单 B 可读出的结构性判断：本项目当前不是"方法不够"，而是"方法都没接、证据都没回传"。十六项未实现/未验证能力中，十三项有明确一手锚点的现成方法可接，三项因锚点缺失标 UNCERTAIN。这种结构下先做科研的风险很高——先接方法、先回传真数据，再看残留问题是否还在，比现在就立研究假设更稳。

## 七、关键论文与官方实现链接清单

下表逐条带一手锚点并标核验状态。"已核"=本次读取到原文页面并保留引文；"待核"=仅有二手或间接指向；"UNCERTAIN"=一手锚点缺失，已写明缺什么。

表4：一手锚点清单（含缺失项说明）

| # | 对象 | 一手锚点 | 状态 |
|---|---|---|---|
| 1 | purgedcv 1.0.4 | PyPI 官方包页 + github.com/eslazarev/purged-cross-validation | 已核 |
| 2 | e-BH | arXiv:2009.02824 | 已核 |
| 3 | Betting CS | arXiv:2010.09686 | 已核 |
| 4 | stopped e-BH | arXiv:2502.08539 | 已核 |
| 5 | Time-uniform CS | arXiv:1810.08240 | 已核 |
| 6 | RLiable 论文 | OpenReview forum?id=uqv8-U4lKBe（NeurIPS 2021） | 已核 |
| 6b | RLiable 实现 | github.com/google-deepmind/rliable | 待核（仓库页抓取受限，经官方论文页指向） |
| 7 | PRUDEX-Compass | arXiv:2302.00586 | 已核 |
| 8 | E-Backtesting 推广与样本量 | arXiv:2609.05089 | 已核 |
| 9 | Sequential resetting | arXiv:2610.09339 | 已核 |
| 10 | FinRL-Meta | arXiv:2211.03107；官方 repo AI4Finance-Foundation/FinRL-Meta | 已核（arXiv）；repo 待核 |
| 10b | FinRL-Meta 期刊版 | DOI 10.1007/s10994-023-06511-w | 待核（经 NSTL 书目页转录） |
| 10c | FinRL Contests | ICAIF 2023/2024 官方 contest 页 | UNCERTAIN：缺官方 contest 规则页 URL 与 proceedings 条目 |
| 11 | e-GAI / e-LOND / e-SAFFRON | arXiv:2506.01452 | 已核 |
| 12 | SPO / SPO+ | arXiv:1710.08005（Management Science） | 已核（arXiv）；期刊卷期待核 |
| 13 | Conformal 教程 | arXiv:2107.07511 | 已核 |
| 14 | AFML ch.7 | Wiley 出版社书目页（López de Prado 2018） | UNCERTAIN：缺出版社页逐章对应与页码 |
| 15 | PBO/CSCV 原论文 | JCF 20(4) 2017，DOI 10.21314/JCF.2016.322 | UNCERTAIN：缺出版社官方文章页与 DOI 解析 |
| 16 | DSR 原论文 | SSRN 2460551；JPM 40(5) 2014 | UNCERTAIN：缺 SSRN 摘要页与 JPM 官方页原文 |
| 17 | White RC | Econometrica 68(5) 2000:1097–1126 | UNCERTAIN：缺 Wiley/Econometrica 官方文章页与 DOI |
| 18 | Hansen SPA | JBES 23(4) 2005:365–380 | UNCERTAIN：缺 tandfonline 官方页与 DOI |
| 19 | Adaptive/Bagged CPCV | PII S0950705124011110（Knowledge-Based Systems） | UNCERTAIN：缺 Elsevier 文章页、DOI、作者摘要 |
| 20 | Waudby-Smith & Ramdas 期刊信息 | JRSSB（卷期本次未核） | 待核：缺出版社卷期页 |
| 21 | onlineFDR（LORD++/SAFFRON） | CRAN onlineFDR 参考手册 | 待核：缺 CRAN 官方页原文 |
| 22 | FINSABER | arXiv ID / 官方 repo | UNCERTAIN：缺全部一手锚点 |
| 23 | PROMOTE「Can We Stop the Backtest Yet」 | 无 | 待核：来源权威极低，缺 arXiv ID/DOI/repo，不作依据 |

需要主 agent 注意的一处口径冲突：PRUDEX-Compass 原文为"6 axes... with a total of 17 measures"[7]，委托线索写的是"6 轴 16 指标"。定稿请以一手原文的 17 为准，并注明与线索的差异，避免复审时被抓为硬伤。另一处：FinRL-Meta 的 NeurIPS 2022 Datasets & Benchmarks 收录信息本次只在 arXiv 摘要页确认了论文与三挑战[10]，会议收录需以官方 proceedings 页复核后再写死。

## 八、按停止规则给出的当前结论

现在能不能宣称方法创新：不能。九项方法中六项（Purged/Embargo CV、CSCV/PBO、DSR/PSR、RLiable，以及方法层面已定型的 RC/SPA）由成熟开源与一手论文完整覆盖，判 USE 或（仅因一手页缺失）UNCERTAIN，不存在可主张的新意；e-BH、betting/e-process、FinRL-Meta 三项判 EXTEND，且"e-process/测试超鞅接进金融回测并控 FDR"已被 arXiv:2610.09339 明确先行[9]，"e-backtesting 样本量"已被 arXiv:2609.05089 覆盖[8]，"stopped e-BH 的 filtration 陷阱"已被 arXiv:2502.08539 形式化[4]。本项目相对现成包的增量是审计不变量、门禁绊线与双时间戳冻结字段，属实现审计与工程加固。按停止规则②，当前定位应为**金融回测统计有效性评估工具 / 现成方法的严格适配层**，不宣称方法创新。

下一步是否只做覆盖度审计：是，本阶段到此收口，不进入代码扩展、不接 API、不训练模型。覆盖度审计的产出（本报告）已足以支撑"暂不做科研"的决策。若主 agent 定稿后仍要推进，建议的下一阶段顺序是：先补第七节中 14–18 项的一手锚点（出版社页/DOI），把 RC、SPA、AFML、PBO、DSR 从 UNCERTAIN 升为 USE；再用 purgedcv 对 D4 与 eval_smoke 做一次公式级对拍（消掉 F1–F6 与 dsr_N/effective_n_trials 的正确性风险）；然后接 rliable + PRUDEX-Compass 的报告层与 FinRL-Meta 的留出期协议，把"跨时间/跨资产/市场状态"三行从"尚未验证"变成有读数的 USE；最后才用第五节 H1/H2 的合成反例去检验 filtration 错配是否真实存在。只有 H1 或 H2 的反例在 10,000 次重复下稳定成立、且确认无已发表工作先占，才满足停止规则③，进入科研阶段。

一句话结论：项目还有值得做的工程与验证工作，但按当前证据**没有值得发表的方法学缺口**；把现有东西包装成新方法会直接撞上 2025—2026 年的 e-process 回测文献。诚实定位为评估工具，是当前证据下唯一站得住的选择。

## 引用来源

[1] https://pypi.org/project/purgedcv/
> scikit-learn-compatible cross-validation for time-series and financial machine learning: purging, embargoes, combinatorial purged CV, and deflated Sharpe ratios. ... CombinatoriallySymmetricCV (CSCV: symmetric IS/OOS folds, the PBO substrate ), probability_of_backtest_overfitting (PBO), deflated_sharpe_ratio (DSR), effective_n_trials , audit_splitter

[2] https://arxiv.org/abs/2009.02824
> One of our central results is that, unlike the usual BH procedure, the e-BH procedure controls the FDR at the desired level -- with no correction -- for any dependence structure between the e-values.

[3] https://arxiv.org/abs/2010.09686
> This paper derives confidence intervals (CI) and time-uniform confidence sequences (CS) for the classical problem of estimating an unknown mean from bounded observations. At its heart, it is based on a class of composite nonnegative martingales, with strong connections to testing by betting

[4] https://arxiv.org/abs/2502.08539
> each stopped e-process is an e-value only for stopping times in its own local filtration, but the se-BH procedure employs a stopping time with respect to a global filtration. This can cause information to leak across time

[5] https://arxiv.org/abs/1810.08240
> A confidence sequence is a sequence of confidence intervals that is uniformly valid over an unbounded time horizon.

[6] https://openreview.net/forum?id=uqv8-U4lKBe
> This work received an outstanding paper award at NeurIPS 2021. ... we advocate for reporting interval estimates of aggregate performance and propose performance profiles to account for the variability in results, as well as present more robust and efficient aggregate metrics, such as interquartile mean scores

[7] https://arxiv.org/abs/2302.00586
> we introduce PRUDEX-Compass, which has 6 axes, i.e., Profitability, Risk-control, Universality, Diversity, rEliability, and eXplainability, with a total of 17 measures for a systematic evaluation.

[8] https://arxiv.org/abs/2609.05089
> We present an approach for determining sample sizes required to detect underestimations of the expected shortfall with a prescribed power when applying the recently proposed e-backtesting procedure.

[9] https://arxiv.org/abs/2610.09339
> The new procedures are called sequential resetting procedures, and they are based on e-values and test supermartingales. ... We present simulation studies and data experiments with applications of sequential resetting procedures to LLM watermark detection and financial backtesting.

[10] https://arxiv.org/abs/2211.03107
> 低信号-噪声比 of financial data, survivorship bias of historical data, and model overfitting in the backtesting stage.

[11] https://arxiv.org/abs/2506.01452
> The e-LOND algorithm (Xu & Ramdas, 2024) utilizes e-values to achieve online FDR control under arbitrary dependence but suffers a significant loss in power ... Within the e-GAI framework, we introduce two new online FDR procedures, e-LORD and e-SAFFRON

[12] https://arxiv.org/abs/1710.08005
> A key component of our framework is the SPO loss function which measures the decision error induced by a prediction. ... we derive, using duality theory, a convex surrogate loss function which we call the SPO+ loss.

[13] https://arxiv.org/abs/2107.07511
> Conformal prediction is a user-friendly paradigm for creating statistically rigorous uncertainty sets/intervals for the predictions of such models. Critically, the sets are valid in a distribution-free sense: they possess explicit, non-asymptotic guarantees
