# D-GATE V2 预注册补充 v3.2（P0-2 判据统一 + 交易日历 + P0-4 因素归因，合并版）

> 版本：v3.2 · 日期：2026-12-06 · 分支：`d2_03_1` · 基线：`e83984f`
> 性质：**只增不改**——v3.1、主预注册 `D_GATE_V2_PREREG.md`、`d_gate_realdata_v2.py` 及其报告不回改。
> 依据：D2-03.1 P0 清单（FIN-AUDIT-PROJECT/02_ENGINEERING/D2_03_1_P0_INVENTORY.md，两路对抗审查定稿）。
> 本文件由 P0-2 与 P0-4 **合并起草**，防两处各写一版预注册。
> **审查披露**：本文件经本侧预注册对抗审查（prereg-critic，2026-12-06），裁定「小修后冻结」；F1–F8 共 8 条 findings 全部吸收（状态标注写死、SUSPENDED 复牌条件对齐、经验等价断言、SR 统计规格修正为双序列联合重抽、A 因素去混杂、容差写死、deviation 条款、抓取声明机械导出），F9 确认 arch 用法无误；吸收后冻结。

## 1. NORMAL 判据统一（修复主预注册 §2 与实现层的口径漂移）

**实锤漂移**（2026-12-06 fact-check）：主预注册 §2（`D_GATE_V2_PREREG.md:46`）NORMAL = 「OHLCV 齐全且 volume > 0」；v2 实现的状态入口只判「有行情」（`Q` 掩码），未校验 OHLCV 完整性与 volume>0。

**v3.2 裁定**：
1. NORMAL 判据**回归主预注册口径**：当日 OHLC 四价齐全、非 NaN、`volume > 0`，三者同时成立才判 NORMAL；任一不成立时**不判 NORMAL**，落入后续判定链（SUSPENDED / NO_QUOTE_LONGTERM / MISSING_UNRESOLVED / 退市语义）。
2. 主预注册的判定链顺序（PRE_LISTING → NORMAL → SUSPENDED → DELISTED_* → MISSING_UNRESOLVED → NO_QUOTE_LONGTERM）不变，v3 实现逐条对齐。
3. 「volume > 0 但 OHLC 缺失」等畸形行情日：不判 NORMAL，进 MISSING_UNRESOLVED 或按保守规则降级；实现须把畸形日列入轨迹表 state ≠ NORMAL 并附 evidence_ref。
4. 本裁定**不回改 v2 读数**：v2 报告按其当时口径如实留存；v3 全量重跑产生新口径读数，两版差异如实对照（这是 P0-1/P0-2 的预期产出之一）。
5. **严格判据经验等价断言（prereg-critic F3 采纳，预注册）**：2026-12-06 实测当前 16 快照全部行 OHLCV 完整且 volume>0（0 畸形行）——严格 NORMAL 对**当前快照**的状态判定零改变、F 口径读数数值不变，故本裁定不构成对已签口径的实质回改。预注册断言：**v3 全量重跑时 16×611 行必须全部通过严格 NORMAL 判据（畸形行数=0），出现任何畸形行 = 预注册偏差，走 §6.4 deviation 条款申报**。此等价性是当前快照的经验事实，不是保证——畸形行出现时按 deviation 处理，不静默降级。

## 2. 交易日历（新外部数据源，进 provenance 纪律）

**来源与获取**：
- 接口：akshare `calendar_trade_date_hist_sina`（v1.20.74），沪深交易所历史交易日聚合（新浪镜像）。
- 获取时间与哈希：见 `realdata_snapshot/trading_calendar_provenance.json`（`fetched_at_utc` + LF 归一 sha256）。
- **双源验证**：与 exchange-calendars 4.13.4 `XSHG`（上海证券交易所日历，独立实现）窗口内逐日对拍——**611 = 611 天，零差异**（`calendar_crosscheck.json`）。
- 许可与再分发：公开交易日数据，研究用途；provenance 中 `verification_status: DUAL_SOURCE_MATCH`（双独立源逐日一致，高于原 UNVERIFIED_UPSTREAM，仍非交易所官网逐日核对）。

**使用规则**：
1. 状态判定的「交易日」一律以本日历为准；快照行情并集**降级为参考**。
2. 防伪断言（进测试常驻）：**16 快照日期集 ⊆ 日历**（2026-12-06 实测：并集 611 = 日历 611，等号成立）。
3. 逐资产状态判定：资产 i 在日历日 d 无报价 ⇒ d 是 i 的**候选非 NORMAL 日**（停牌/无报价/缺失/退市），判定规则见 §3。
4. 取证范围限定：本实验窗口 2018-07-02 ~ 2020-12-31 + 两只退市股事件日期；不做全市场日历取证。

## 3. 无报价日成因判定（同症状、异成因，保守标签纪律）

**动机案例**（2026-12-06 sanity check 实测）：
- 康得新 002450：2018-11-08 ~ 11-14 无报价 = **交易所停牌**（可核验事件链）；2018-11-01 ~ 11-05 无报价 = 快照首条为 11-06，属**抓取边界**（若声明抓取自窗口起点，则为数据源缺口）——同症状不同成因。
- 乐视网 300104：最后报价 2020-07-20，其后 112 个日历交易日零报价 = **退市**。

**判定规则（按优先级，全部可判定；与主预注册 §2 判定链逐条对齐——prereg-critic F2 采纳）**：
1. `d < 上市首日`（有上市证据）→ `PRE_LISTING`；
2. OHLCV 齐全且 volume>0 → `NORMAL`（§1 严格口径）；
3. 已有可核验退市证据 → 退市语义（v3.1 的 C′/market_exit 等）；
4. 日历日 d 资产无报价，且**抓取范围声明**覆盖 d：**SUSPENDED 仅当「窗口内后续恢复报价」成立**（主预注册 §2 原条件，缺此条件不得判 SUSPENDED——康得新 2019-07-08 起至窗口末无复牌，按主口径应落 `NO_QUOTE_LONGTERM`，停牌证据只进 evidence_ref 不改变标签）；无复牌且连续 ≥20 个交易日无报价未退市 → `NO_QUOTE_LONGTERM`（**NO_QUOTE_LONGTERM 优先于 MISSING_UNRESOLVED**：≥20 日条件是更特异的规则，特异性优先）；未满 20 日且无复牌、无退市、成因不可核验 → **最保守标签** `MISSING_UNRESOLVED`（宁可不可判定也不臆断 NORMAL/SUSPENDED）；
5. d 不在日历内 → 非交易日，不入状态序列。

**抓取范围声明**：v3 运行时必须输出每资产的抓取起止与请求参数（进轨迹表 provenance 字段），否则「抓取边界 vs 停牌」不可判，全部按最保守标签处理。

**3.1 当前抓取范围声明的如实记档（v3.2 一次性披露，实现时按此核对——prereg-critic F1/F8 采纳后修订）**：
- 康得新 002450：快照首条 = **2018-11-06**（停牌 2018-06-04 起复牌日），窗口起点 2018-07-02 ⇒ **缺口 85 个交易日**（2018-07-02 ~ 2018-11-05，末=11-05）。
- **状态标注写死**：这 85 天全部落 `SUSPENDED`——满足主预注册 §2 的「窗口内后续恢复报价」条件（2018-11-06 复牌在窗口内），证据链为既有停牌/复牌事件（`lifecycle:<event_id>` 引用 2018-06-04 停牌与 2018-11-06 复牌事件），**不使用自由文本引用本文件**（v3.2 §5 枚举纪律，prereg-critic F1 采纳）。
- **抓取边界声明的防篡改锚定**：本节声明内容随本文件进入 git 不可变历史（commit 哈希即锚）；且 v3 运行时必须把「抓取起止 + 请求参数」机械导出（自请求参数生成，不得手写），并与每资产快照首/末行日期交叉核对——不一致即 BLOCKED（prereg-critic F8 采纳）。
- 该缺口在 F 冻结口径（v3.1）下的处理已签（腿按 v2 既有语义），本文件**不回改**其读数；v3 新口径下该缺口按上述 SUSPENDED 标注执行，两版差异如实对照。
- 乐视网 300104：最后报价 2020-07-20，覆盖至窗口末，无抓取边界缺口。

## 4. 价格口径与同价源约束（P0-2 专项 + C0 锚定保护）

1. **settle_px 绑定校验（容差写死——prereg-critic F6 采纳）**：乐视网结算价 0.18 不再允许裸硬编码——v3 从快照 `300104.csv` 2020-07-20 行收盘价读入，断言 `abs(px − 0.18) ≤ 0.005`（两位小数精度等价）；读数失败即 BLOCKED；快照复权口径 UNKNOWN 期间，结算价的口径含义如实标注（`termination_value_provenance`）。
2. **复权口径专项结论（当前态）**：日价 qfq 声明与 provenance UNKNOWN 并存，口径是否混用**无法判定**——如实挂起，依赖来源核实；不得在口径未定前宣称「口径一致已确认」。
3. **同价源哈希对拍**：v3 与 v2 必须消费同一价格输入——v3 启动时重算 16 快照 sha256 并与 `data_provenance.json` 对拍，不一致即 BLOCKED（保 F−C0 差的可解释性）。
4. **v2 字节冻结**：`d_gate_realdata_v2.py` sha256 销项对拍；v2 报告/结果 JSON 不回改。

## 5. 轨迹表与 BLOCKED 报告 schema（P0-1 交付物规格）

- 轨迹表字段：`schema_version, asset_id, date, state, action, observed_price, valuation_price, shares_before, shares_after, cash_before, cash_after, daily_pnl, evidence_ref`；
- `evidence_ref` 枚举：`snapshot:<file>#<row>` / `calendar:<source>#<date>` / `lifecycle:<event_id>`，禁自由文本；
- 断言（进测试常驻）：行数 = 16 × |日历窗口内交易日| = 16 × 611；非 NORMAL 日 `evidence_ref` 非空；**负向状态篡改测试**——篡改单资产单日 state，该日 valuation/action 及其后 cash/shares 链必须变化，不变 = 状态机挂名 = P0-1 不销项；
- `BLOCKED` 报告：JSON（`schema_version, asset_id, date, state, reason, evidence_ref, impact_scope`），作为正式交付物进报告目录，替代 assert。

## 6. 因素归因实验设计（P0-4，预注册先于实验）

**因素矩阵**（旧规则 → 替代规则；**A 因素限定非退市缺失腿——prereg-critic F5 采纳**）：

| 因素 | 旧规则（v1/C0） | 替代规则（F 方向） | 作用域限定 |
|---|---|---|---|
| A 缺失持仓腿 | 填零（`np.where(nan, 0, leg)`） | 冻结或有证据的结算 | **仅限非退市缺失腿**（康得新冻结腿）；乐视退市腿的填零→真实行情清仓差异归因素 C，避免 A/C 混杂 |
| B 基准权重 | 每日 skipna 权重漂移 | 月度等权再平衡，冻结份额不动 | 基准路径 |
| C 退市处理 | v1 语义（最后报价后填零） | 有证据的市场退出/终止语义（v3.1 C′） | 仅退市资产（乐视腿） |
| D 卖出可行性 | 不区分 | 可卖（F）/不可卖（CL：腿冻结至窗口末） | 调仓路径 |

**组合子集（不跑全 2⁴；措辞按 prereg-critic F5 修正为「子集分解 + 残差如实披露」）**：
- 四个单因素轴：C0 为参照点，每次翻转一个因素（A/B/C/D 四组）；
- 两个预注册交互对：**{A×B}**（缺失腿处理 × 基准权重——分别作用于策略腿估值与基准路径，可估且不与 C 混杂）与 **{B×D}**（基准权重 × 卖出可行性——均在调仓路径）；
- 其余组合**不跑**，报告如实标注「未跑，不在预注册范围」；
- **归因主张限定**：本设计只支持「子集内因素的单独贡献与指定交互」的归因 + **残差（未跑组合贡献）如实披露**；**不宣称**对总差异的完备分解。

**不确定性方法（写死，不留主观后门；统计规格按 prereg-critic F4 修正）**：
- **SR 定义写死**：主读数 = **日频 SR**，`SR_daily = mean(r) / std(r, ddof=1)`（不年化，与 v2 报告既有读数同口径）；附 `SR_ann = SR_daily × √252` 仅作展示换算（单调变换，不影响推断）。
- **配对联合重抽样**：新旧两口径的**逐日收益序列按 611 日历日对齐成对** `(r_old, r_new)`，`arch.bootstrap.StationaryBootstrap(block_size=20, r_old, r_new, seed=20261206)` 双序列联合重抽（单序列重抽**只能给出均值差区间，给不出 SR 差区间**——F4 实锤修正）；每复制内分别计算 `SR_daily` 并取差。
- `n_boot=2000`，区间方法 **显式 `method="bca"`**（arch 默认是 `"basic"`，必须显式指定——prereg-critic F9 核实结论）。
- 主读数：每组合逐策略 `SR_daily` 差的 Bca 区间是否含 0；
- 功效不足（区间退化/样本不足）的组合如实标 `not estimable`，不许硬报方向。

**归因纪律**：总差异（F − C0）在预注册子集内分解到单因素与指定交互；不把总差异随手归给单一因素；归因表进 v3 报告。

**6.4 预注册偏差条款（prereg-critic F7 采纳）**：本文件生效后，bootstrap 参数（seed/block_size/n_boot/区间方法）、组合子集、SR 定义的**任何变更 = 预注册偏差**，援引主预注册 §7 的 deviation 机制：偏差须在报告独立章节申报（改什么、为什么、影响面），且**新旧参数两版结果并行报告**、不回改原参数版；不允许静默改参重跑。

## 7. 门禁与红线（本文件不改变任何既有门禁）

- F 门 NOT_OPEN 维持；DSR/PBO/SPA 销案完成前，一切统计读数标「明确口径，非最终方法验证」。
- D 门 BLOCKED 维持；16 快照 `source: UNKNOWN` 维持 UNKNOWN。
- H1 不重启；覆盖度审计 v1.7 的审查链与本文件互不影响。
- 封板件 17 个 .py 与冻结 protocol.md 零改动。

## 8. 验收钩子（本文件生效的机器证据）

| 项 | 证据 |
|---|---|
| 日历入库 | `trading_calendar_full_cn.txt` / `trading_calendar_v2_window.txt` / `trading_calendar_provenance.json` |
| 双源对拍 | `calendar_crosscheck.json`（611=611 零差异） |
| 快照⊆日历 | 测试常驻断言 |
| 判据对齐 | v3 实现 + 测试（OHLCV+volume 用例、畸形日用例） |
| 同价源 | v3 启动对拍断言 |
| 因素归因 | v3 报告归因表（组合子集 + Bca 区间 + not estimable 如实标注） |
