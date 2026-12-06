# P0-5 销案文件（三）：SPA（Hansen Reality Check / Static SPA）四对拍

> 状态：**实现级对拍完成；一手原文逐字核对未完成**——F 门维持 NOT_OPEN。
> 对拍对象：`fin_audit.metrics::spa_hansen_report`（底层 `arch.bootstrap.SPA`）；读数出处：`d_gate_realdata_v3_result.json` audit 块。

## 1. 公式（陈述口径；一手原文核对状态如实标注）

Hansen (2005) SPA：检验「存在策略优于基准」的**样本内选优修正**检验。

- 原假设：所有策略相对基准的期望超额表现 ≤ 0
- 统计量：max_n √T · (R̄_n − R̄_b) / σ̂_n，其中 σ̂_n 用 HAC（Newey-West）估计并加下限（低噪声策略重标准化处理——Hansen 的 two bootstrap estimators 设计）
- p 值：stationary bootstrap 重抽样下的大样本分布（arch 实现 block size 自动/指定，reps=400 于本项目读数）
- 三种读数：lower/consistent/upper bound（对应 σ̂ 下限三种处置）

**一手原文核对状态**：Hansen (2005, Review of Economics and Statistics 87(2)) 原文逐字核对 = **待核**。另：arch 包实现的 SPA 为 SPA-c（consistent）变体口径，其文档与原文的对应关系 = 待核。

## 2. 假设

| 假设 | 核查 |
|---|---|
| 平稳 block bootstrap 对日收益的依赖结构近似 | 611 日、reps=400——v2 曾用 reps=400；读数为近似口径 |
| 基准选择合理（bench_holdall） | 等权持有全池，基准非交易组合（如实标注） |
| max-statistic 的低噪声重标准化 | arch 内置（SPA_c）✓ |

## 3. 输入（v3 实测）

- v2 遗留：SPA consistent p=0.010（F 口径，与 DSR/PBO 一致方向）；v3 回归锚下输入逐位一致 ⇒ 可复算

## 4. 实现↔公式逐符号对照

- 统计量方向（策略−基准）、HAC σ̂、低噪声下限、bootstrap p 值：arch 侧封装正确调用（metrics.py 传参与返回三界读数）✓
- 已知差异：无新增
- 独立复算路径：同 PBO

## 5. 处置与剩余待办

- 实现级对拍：**完成**
- 一手原文逐字核对：**未完成**；arch SPA 与 Hansen 2005 原文的变体对应（SPA-c vs SPA-d）= 待核
- F 门 NOT_OPEN 维持；完成原文核对前不宣称「已销案」

## 6. P0-5 三份销案文件的合并结论（如实）

- **已完成**：DSR/PBO/SPA 三项的「公式结构↔实现↔输入↔复算路径」实现级对拍；差异清单（互补量、N 高估、S 敏感性未测）全部如实保留
- **未完成**：三篇一手原文逐字核对——F 门销案的唯一剩余前置
- **对外措辞纪律**：一切对外文本中三项读数标注「明确口径，非最终方法验证」；不宣称「已销案的标准方法」
