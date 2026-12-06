# 状态总表（2026-12-04）

> 只写机器或双方复核过的状态；不把「写了」写成「过了」。

| 项 | 状态 | 依据 |
|---|---|---|
| **CI run #19 诊断与修复：provenance 哈希基准更正（round-11b）** | ✅ 本轮完成 | **新测试在检出态首次暴露潜伏缺陷**：`data_provenance.json` 的 file_sha256 按 **CRLF 工作副本**字节记录——开发机校验自洽（preflight 全过）、但 .gitattributes `text=auto eol=lf` 使 git blob 与一切全新检出为 **LF 字节** ⇒ 16/16 记录哈希在检出态失配（CI run #19 红；#15–#18 绿是因无测试在检出态验证真实 provenance——测试做了它该做的事）。修复（内容零变化，仅换行基准）：`provenance_hash_basis_fix.py` 以 git blob 字节重写 16 个工作副本（开发机与检出一致）、file_sha256 统一按检出字节（LF）重算（与 `build_manifest` 口径对齐）、逐资产 notes 追加勘误注记（含更正前记录）、transform_steps 追加 hash_verify 留痕；strict 校验 16/16 通过；抓取层出生证（LF 原始响应）本就一致无需动。主树 149 全绿；**全新 clone 复现 CI 检出态全量测试通过**（见同 commit 验证记录） |
| **D2-03.2a：真实数据抓取 + 溯源出生证 + 口径实证（round-11）** | ✅ 本轮完成 | ① 抓取层零新增依赖（stdlib urllib 直连端点，审计核心锁定不动）：腾讯 `ifzq.gtimg.cn` fqkline 三口径（qfq/hfq/不复权）全窗口实测可达（611/225 行；端点行为记档：不复权必须尾随逗号、东财 push2his 本环境 ECONNRESET）。② **出生证（provenance-at-birth）**：抓取即记录 来源/接口 URL/抓取时间/原始字节 SHA-256 → `fetch_store/provenance_fetch.json` 与 data_provenance.json 同一 v2 schema，**通过同一 fail-closed 校验器（strict，checked=2，source_verifiable=true）**——快照 16/16 UNKNOWN 纪律维持不回填。③ **口径实证（P0-2 口径专项）**：300104 快照 ≡ 腾讯 qfq ≡ 不复权（225/225 逐日 <1e-9，窗口内无公司行为两口径等价），settle 0.18 绑定在匹配口径下成立 ⇒ 300104 结论从"无法判定"升级为"一致"；000002 快照 ≠ 腾讯三口径（611/611，max_rel 7.8e-2，snap/tqfq 比值 0.9216→1.0503 随时间变化 ⇒ 非锚定平移、是复权因子算法差异）但 ≡ 新浪 qfq（pilot 归档 611/611）⇒ **新发现："前复权"是数据商绑定的，跨源 qfq 不可互换（发散 13% 量级）**——引擎读数不受影响（哈希绑定单源），但换源/换口径重抓属预注册级变更，须走 §6.4。④ `caliber_crosscheck.py` 确定性回放（print-only 默认，--write 归档）+ 5 条测试钉住全部发现。⑤ D2-03.2 口径决策已列预注册级待裁定（新浪链扩 14 股 vs 腾讯重抓建新数据集，主口径数据集定义须先在预注册层钉死） |
| **round-10 执行链审查修复（F1–F6，用户裁定"修复 F1–F6"）** | ✅ 本轮完成 | 独立代码审查（六行验收表 + 链路追踪）后修复六项：**F1（P1）**旧式 T9 断言（同函数调两次）按 P0-3 验收条款降级为冒烟并如实改名 `test_policy_signature_smoke_totality`（docstring 注明真实 T9 = 引擎级注入检出）；**F2/F3（P2）**结算配置单一来源化——新增 `derive_settle_cfg`（只能来自 DELIST_DATE+DELIST_TERM，经 termination_semantics 可识别性判定），引擎零资产名/零结算价字面量，preflight 绑定校验改为对声明价复核，settle_day 断言改由 DELIST_DATE 派生；**F4（P2）**`DEVIATION_AD_ALIAS_v3_3.md` 补 §6：C×(a1) 结算解锁交互预申报（F−AB 残差 rev5 +0.0400/rev20 +0.0330、动量全零的机制=c1 把 a1 锁死腿转现金恢复再分配；v3.3 预申报 CD 组合 (a0,b0,c1,d1)，CD−D=纯解锁效应，本轮不执行）；**F5（P2）**轨迹表 action 列修正——非调仓日/末日用实际执行类别（settle/freeze/hold_tradable/flat，与 cls_log 同源），结算日行 action=settle（修正前全表 settle 行数=0），词表闭合测试常驻；**F6（P3）**`to_csv` 显式 `lineterminator="\n"`（CRLF 噪音消除）。回归锚全部复现（C0 <1e-12、≡v2 <1e-12、settle_day 由 DELIST_DATE 派生、T9 mismatch=0/注入=1、基底 6.797e-04）；result JSON 与 blocked.json 逐字节不变（行为等价证明）；轨迹表 9776 行、300104@2020-07-21 action=settle、无 CRLF。测试 141→**144**（新增 3 条引擎级） |
| **D2-03 v2 实验：状态机驱动 + market_exit 裁定 + 四口径敏感性（用户授权"你来全部做完"）** | ✅ 本轮完成 | ① 预注册增补 `D_GATE_V2_PREREG_SUPPLEMENT_v3_1.md`（主预注册一字未改）：第四类终止语义 `market_exit`（整理期真实行情结算）+ 前视禁令（窗口外三板价禁入窗口内收益）+ 卖出可行性假设披露；裁定 = 选项 C′（乐视网 market_exit、康得新窗口内冻结）。② 两条新事实核验（一级/多源二级）：康得新 2018-06-04 停牌筹划重组、2018-11-06 复牌（快照首日=复牌日，非抓取缺口）；2019-07-08 停牌（收到行政处罚事先告知书）——002450 快照全部边界有真实事件对应。③ `lifecycle.py` kind 集合 +`market_exit`（单调性不变）+ T11a–e 5 条测试，全量 **130 passed**。④ `data_provenance.json`：16 资产全 UNKNOWN + 逐文件 SHA-256 实测，`validate_provenance(strict)` 生成即校验闭环。⑤ `realdata_contract_v2/`（列名归一+真实收益行+`load_frozen_fields()` 机器解析声明值+交付本体指纹 env_commit_hash）：`Panel.from_dir(strict=True)` 通过；CLI `verify --strict` 五站 rc=0；`cli.py` provenance 标注按 fixture 标志分流（真实数据不再误标 synthetic_fixture，fixture 路径行为不变）。⑥ `d_gate_realdata_v2.py`：C0≡v1 原样重放（逐策略日 SR 一致 <1e-12 断言）；主口径 F 冠军 mom60_top1（日 SR 0.1405，DSR p=0.3008，PBO 0.167，SPA consistent 0.010）；**四口径翻转 = 独立发现**：冠军 C0(mom10_top1)→F(mom60_top1)、PBO 0.333→0.167；v1 填零影响量化（mom15 Δ−1.09 / mom10 Δ−0.89 年化 SR——乐视网整理期暴跌与康得新锁定被 v1 抹掉）；CN 窗口外知识下界（mom10 → 0.160）；冻结估值日显式记账（基准 460 日）。主口径窗口内 0 个 BLOCKED 日；全部读数标注"来源未核实"+HAND_PICKED_POOL_ONLY。D 门验收仍待 D1 六项+独立复跑，不因本轮销案 |
| **D2-02 终止事件证据调查（乐视网/康得新）** | ✅ 本轮完成 | `D2_DELISTING_EVIDENCE_v1.md` + `evidence/` 4 份一级来源 PDF 存档（SHA-256 记账+一致性核验）。乐视网：A 股末端 2020-07-20 收 0.18 元（四源交叉）→ 400084 三板持续交易（0.18→1.94）→ **无破产程序（年报 PDF 官方确认）**；康得新：最后交易日 2021-05-28 收 0.20 元（官方公告确认）→ 400102 三板 → 2021-11 重整受理（苏05破申15号）→ 草案"出资人权益调整为 0"**被否**（83.25% 反对）→ **截至 2025-12-31 重整未完结**。结论：康得新 DELISTED_TERMINATION_UNKNOWN 成立（BLOCKED；未生效草案的"权益归零"不作既成事实，不填 0）；**语义 gap 记档**：预注册三分未覆盖"转板继续交易"情形，乐视网证据等级高于 UNKNOWN 但语义标签不在集合内——三个裁定选项（A 增设 MARKET_PRICE_OBSERVABLE 类 / B 一律 UNKNOWN / C 混合）记档待研究者裁定，本侧不预设。未存档原件（法院裁定书 PDF 反爬）记 UNKNOWN-archived 不冒充哈希 |
| **D2-01 补充审查（收口条件，用户裁定）** | ✅ 本轮完成 | ① CLI 违规端到端 3 条：站 3 数据完整性违规（重复 bar_index / NaN 收益）→ 正式路径 rc=4 + panel_split EXCEPTION 含失败原因 + statistics/aggregation SKIP（不产出任何读数）+ verdict 覆盖为"阻断——不是成功验收"；站 1 契约冲突（篡改 declared_fields）→ d_gate EXCEPTION + strict_mode=True 可观察；贯通矩阵与站 3 同一 Panel 语义（阻断时随站 3 SKIP，无独立违规面）。附带修复：panel.py 宽松路径非法 ret（'' 字符串）曾二次崩溃 → 用 coerce 数值列构造（Notice 已记，行为修复入档）。② schema 校验器 fail-closed 化：关键字白名单（type/required/properties/items/additionalProperties/enum/const/pattern/minItems/maxItems/minimum/maximum/format(date)+元数据），白名单外关键字一律明确报错——**实测立即抓出 schema 自身使用的 minimum 未实现**（fail-closed 生效的直接证据）；enum/const/pattern/additionalProperties 逐条执行测试锁定（含 unknown_policy.statement const 防政策软化）；哈希基于真实文件字节重算测试锁定。定性标注：**项目专用 schema 子集校验器，不是完整 JSON Schema 实现**。③ 表述纠正："逐字节一致"改为"旧测试集回归通过，未发现已覆盖行为变化"（cli.py/panel.py docstring）；历史行（stdout 对拍）保留原记录。全量 **125 passed**（105+20），MANIFEST 重签 |
| **D2-01 工程入口 + D2 测试集（先红后绿）** | ✅ 本轮完成 | 交付物 4：`Panel.from_dir` 暴露 `strict`（默认 False 历史兼容）；CLI `--strict` 传播到站 1 契约（ProtocolContractError 例外清单仍进报告不静默吞）+ 站 3/贯通矩阵全部 3 处 `Panel.from_dir`（违规 → rc=2 阻断）；`strict_mode` 写入站 1 报告可观察。交付物 5：`fin_audit/lifecycle.py`（7 状态状态机按预注册 §2 优先级 + 终止三分 + 处理动作矩阵 + survivorship 声明资格）、`fin_audit/provenance.py`（SHA-256 重算比对 + 伪造来源检测 + UNKNOWN 冗余校验）；`tests/test_d2_semantics.py` 14 条（T1–T10 逐项 + X1 状态优先级 / X2 信息缺失单调性 / X3 来源真实性 + CLI 端到端）先红（ModuleNotFoundError）后绿；蓝图白名单 12→14 模块留痕修订。全量 **119 passed**（105+14），MANIFEST 重签 146 条。模式边界：真实数据正式审计=strict 开；合成测试=显式指定；默认路径=历史兼容不伪装正式验收 |
| **D2-00 规则冻结（先定规则再动代码）** | ✅ 本轮完成 | 三份规范：`D_GATE_V2_PREREG.md`（时间线/数据状态机/终止收益三分/基准月度再平衡/缺失政策矩阵/阻断规则/v1 七项缺陷源码记档/验收口径预声明）、`data_provenance.schema.json`（逐资产来源+SHA-256+字段映射+UNKNOWN 政策固定文本；v1 快照来源不可恢复一律 UNKNOWN）、`delisting_semantics.md`（停牌≠退市≠缺失三分、现金回收/强制清算/未知终止价值、填零废止记档、D2-T1..T10 测试锚、语义敏感性反例预声明）。**本轮不改代码不重跑真实数据**；v1 全部读数降级为演示读数 |
| **H1 v5：真实拒绝集合 + 真实 FDP/Power 分离 + CP 精确区间** | ✅ 本轮完成（E4 根治） | `h1_montecarlo_v5.py`（ebh_reject 返回布尔拒绝矩阵，真实 V 逐 run 定位替换 min 上界；Clopper-Pearson 区间回归预注册口径；e-BH 手算夹具 fail-closed 闭合哨兵第二失效面）。H0all 24 格与 v4 同 seed 逐格一致（断言 diff<1e-9 全过）；H0half 真实 FDP ≤0.0040 + Power 0.961–1.000（v4 的 0.999 上界伪影消失）；主裁决 C\|S3\|G=64 = 0.0000 null result 维持，违规率 0/2000（CP95 上界 0.0018——本次构造+有限样本证据，不构成对所有 DGM 下 FDR 受控的证明，表述规范见 erratum）；erratum 公式展示残留（k·G/α）已留痕更正 |
| **v1.1.0 A 阶段：外部审查 P0 修复（A1/A2/A5/A7/A8）** | ✅ 本轮完成 | A1 输入契约（splitter 类型/负 e/空轴/NaN-Inf-NaT fail-closed，含 iNaT 哨兵检测）、A2 panel strict 数据完整性（重复 bar_index/NaN 收益/重复 pred_time/未声明资产）、A5 aggregate RNG 全局状态隔离（try/finally 恢复）、A7 CLI `--strict` + EXCEPTION→退出码 4、A8 版本四方同步（`__init__`/`pyproject`/蓝图断言/README）；`tests/test_input_contracts.py` 12 条新增；全量 **105 passed**；MANIFEST 重签 136 条 + 自身 = 137 |
| **H1 大勘误 E2–E4（v3 作废 → v4 重跑）** | ✅ 已入档 | v3 e-BH 双重公式错误（thr 方向反 + cut 折算错）经 arXiv:2502.08539 定理对齐倒查抓出；v3 全部 FDP 结论作废不回改；v4 全 24 个 H0all 格经验 FDP ≤ 0.027（观测值 ≤ α，非定理式保证——表述规范见 erratum「三层读数分离」），与 Theorem 2.4 预言量级一致；主裁决 null result 入档；`h1_erratum_E2_E3_v1.md` + `arxiv_2502_08539_check_v1.md` |
| **行动清单 07：一键验收 CLI + 确定性审计报告** | ✅ 本轮完成 | `cli.py`（`fin-audit verify` 五站串行）、`report.py`（22 项 SHA-256 账目 + 自检 0 偏差 + 自指边界）、`tests/test_cli_report.py` 15 条；同环境同输入 `report.json`/`report.md` 逐字节一致 |
| **正式升版 v1.0.0 / 工程线收口** | ✅ 本轮完成 | 阶段 A(14 passed) → A′(3 处预期红) → B(升版 + **四快照指纹重签** + rev5 三处证词收窄) → C(全量全绿)；`[project.scripts] fin-audit` 已注册 |
| **R5 措辞收窄** | ✅ 撤回「不可篡改审计报告」 | 按注5补2 改为「带 SHA-256 账目、可独立复算的检测层」；哈希只提供篡改检测，非伪造性归第四站复跑；报告 `gates` 硬钉 NOT_OPEN/BLOCKED/PENDING |
| **两扇门（四个里程碑走完后）** | ⛔ **一扇都没开** | F 门：三篇一手原文核对已完成（2026-12-06，`formula_audit/P05_DSR/PBO/SPA_audit.md`——DSR 论文算例 4 锚点复现 PASS、PBO 方向性实证+S 敏感性、SPA 正式版逐符号；**门禁状态变更待人工复核**）；D 门：真实行情快照已入链（D2-03，来源未核实）且 strict 契约 e2e 通过，但 **D 门验收未开**——仍待 D1 六项回传 + 独立环境复跑 + 来源核实。工具链完工只裁内部一致性 |
| **行动清单 06：rliable 多种子聚合 + e-BH 决策通道** | ✅ 本轮完成 | `aggregate.py`（IQM + 分层 CI + Performance Profile、双 API 种子化实测）、`ebh.py`（step-up 拒绝集 + 双通道物理隔离）、`tests/test_aggregate_ebh.py` 16 条 |
| **正式升版 v0.4.0** | ✅ 本轮完成 | 阶段 A(16 passed) → A′(2 处预期红) → B(升版 + **三快照指纹重签**) → C(全量全绿)；蓝图出 `rev4`；`rev1/rev2/rev3` 均不回改 |
| **行动清单 07（v1.0.0 CLI / 报告）** | ✅ 已完成 | `cli.py` / `report.py` 在位；`fin-audit` 命令已注册 |
| **行动清单 04：多资产面板 + 离线数据契约** | ✅ 本轮完成 | `panel.py`（不等长轴 / 双口径覆盖率 / append-only kill_ledger）、`d_gate.py`（**冻结值从 protocol.md 解析，零字面量守卫** + 自动 exception schema v2）、`prereg.py`、合成夹具 5 资产、`tests/test_panel_dgate.py` 12 条 |
| **正式升版 v0.3.0** | ✅ 本轮完成 | 阶段 A(12 passed) → A′(预期红) → B(升版+双快照指纹重签) → C(全量全绿)；蓝图出 `rev3`；`rev1` `425c2345` 与 `rev2` `3a5c8e5e` 均不回改 |
| **行动清单 05（真实含退市股行情 / D1 六项）** | ⛔ **BLOCKED** | 免费 API 403、无机构数据权限；合成夹具不冒充真数据，`test_action_05_blocked_not_dressed_as_done` 铸成断言 |
| 行动清单 06 / 07 | ✅ 全部完成（v0.4.0 / v1.0.0） | `aggregate / ebh / cli / report` 四模块全在位，模块白名单精确闭合为 12 个 .py |
| **行动清单 03：metrics.py + 实现口径对齐** | ✅ 本轮完成 | 双字段 / 三值并列 / ddof 声明 / SPA 三档 / PBO 余数告警 / CPCV；`tests/test_metrics_alignment.py` 19 条；差异声明表 `implementation_alignment.md` |
| **正式升版 v0.2.0** | ✅ 本轮完成 | 阶段 A(19 passed) → A′(预期红) → B(升版+重签) → C(全量全绿)；`pyproject` `0.1.0 → 0.2.0`；蓝图出 `rev2`，`rev1` 指纹 `425c2345` 不回改 |
| **⑧ 号账（送达代际）入册** | ✅ 本轮完成 | 四条流程约束；`DELIVERY_NOTE_v3.md` 收入 `04_DELIVERY_HISTORY/`；本包改名 `FINAL_DELIVERY_v4.zip` |
| **F 门一手原文销案** | ✅ 核对完成（D2-03.1 P0-5），门状态升级待人工复核 | 三份销案文件重写（`03_EXPERIMENTS/d_gate/formula_audit/P05_DSR/PBO/SPA_audit.md`）：DSR=作者官网版散文逐字+页面图公式视读+**论文算例 4 锚点端到端复现 PASS**（0.1132/0.9004/0.9505×2）；PBO=工作稿逐字+**方向性实证**（真技能 PBO=0、构造性过拟合 PBO=1，两实现同向；修正审计文件旧公式符号笔误）+ **S 敏感性**（S=4 复现 1/6，S=6/8 本层 0.350/0.371 均 <0.5 结论稳定；封板平行读数偏高 0.667/0.950/0.986 显式申报）；SPA=JBES 正式版全文逐符号（统计量/三档重中心化/ω̂² 核/递推/p 值五组全一致；修正期刊名错误 RB87(2)→JBES 23(4)）。残留如实：JCF 2017 终版付费墙未核；封板↔purgedcv PBO 水平分歧未销案 |
| 行动清单 04 / v0.3.0 | ✅ 已完成 | 见本表顶部；05 真实行情仍 BLOCKED |
| **蓝图 rev1：8 处证词/口径修订** | ✅ 本轮完成 | `fin_audit_blueprint_rev1.html`（原 `805cb1f1` → `425c2345`）；8 处铸成 `tests/test_blueprint_claims.py` |
| **行动清单 01：pytest 门禁** | ✅ 本轮完成 | `guards.py` 子进程封装 + 4 个测试文件；**24 passed**；封板件 0 改动 |
| **行动清单 02：splitter 快路径** | ✅ 本轮完成 | O(T log T) + 两契约参数 + 非交易日显式策略；100 随机轴逐元素等价；F-A 差集被参数化分解并精确复现 purgedcv |
| 行动清单 03：metrics.py / F 门实现对齐 | ✅ 已完成（v0.2.0） | 见上；F1–F6 逐符号销案仍待一手原文，不提前开门 |
| **版本号** | `1.1.0` | v1.1.0 A 阶段（外部审查 P0：A1/A2/A5/A7/A8）完成并全量门禁通过后升版；历史升版记录见上表，不回改 |
| **阶段一止血：路径解耦 + 依赖声明** | ✅ **本轮完成** | 5 个实验脚本三种 CWD 全绿；stdout 与存档逐字节一致且与上一版 stdout 零变化；封板件 17 个 .py 对拍 **0 改动** |
| 阶段一 B：F2 正名 / O(T²) 优化 | ✅ 已走适配层完成 | `metrics.py` 拆双字段、`splitter.py` O(T log T)；封板件零改动 |
| D4 事实层 / 门禁工件 / CI 作业工件 | ✅ 双签封板 | `01_SEALED_PROTOCOL/seal/` 复跑全绿 |
| 两代冒烟件（v1 20/20、v1.1 21/21） | ✅ 双签 | `smoke/eval_smoke_v11.py` |
| 协议线（注1→注5补3、五站、七笔账） | ✅ 双签闭线 | `protocol.md` |
| stdout 字节轴 | ✅ 环境指纹归一精确命中 | 注5补3 |
| 源字节轴 | ✅ 语义级结案（R4 全等）+ ⑦ 入账 | `T1≡T2` |
| 覆盖度审计 v1.1 → v1.7 | ⚠️ **整份暂不签字**，H1 = UNCERTAIN；v1.7（八交）只修 D 节全局 filtration 封闭（D-F1/D-F2/D-0 ⇒ D-IND），以 v1.5 为基线、其余小节机器对拍零改动；仓库内 v1.6（七交未送达，交付代差）留档不作为交付证据 | 八轮审查逐项裁定；待第九轮复核 D 节 |
| ① DSR 的 N 方向 / ② H2 降级 / ④ 2610 收窄 / ⑤ 覆盖度措辞 | ✅ 第二轮起 4/5 文本验收通过 | `v1_1` 起 |
| H1 数学机制（单流） | ✅ 机器复现 | `03_EXPERIMENTS/h1/h1_results.txt`：`E[M_τ]=1.0898` |
| H1 全 H₀ 多流 FDR（V2，指定配置） | ❌ **强证伪** | `k=0/2153`，双侧 95% CP `[0, 0.0017]` |
| H1 金融字段→信息集映射（V3） | ⛔ 未做 | `h1_findings.md`；`ebh.py` 不宣称 anytime-valid，不包装成方法创新 |
| **方法创新叙事** | 🛑 **停止** | 用户预设停止规则 ①② 触发 |
| F 门（公式对一手原文） | ⚠️ 原文核对完成（2026-12-06），门禁状态待人工复核 | `formula_audit/P05_*.md` 三份销案文件（详见「F 门一手原文销案」行）；GATE_STATES 常量未动 |
| D 门（真实行情） | ⚠️ 结构性限制已解除（2026-12-05 D2-03）；D2-03.1 P0-1/P0-3/P0-4/P0-5 完成（v3 状态驱动引擎：回归锚 ≡v2 <1e-12、轨迹表 16×611、T9 注入检出、因素归因 Bca 区间；P0-5 实现级+原文级核对完成）；v3 确定性复跑=输出零漂移；来源内容交叉试点（000002 vs 新浪 qfq：611/611 逐日一致，CONTENT_MATCH——**source 仍 UNKNOWN 不升级**）；A≡D 别名分离 v3.3 偏差预申报落档；验收未开 | akshare 东财/新浪源可拉退市股完整历史；16 只快照入仓（来源未核实，provenance 全 UNKNOWN）；真实数据 strict 契约 + CLI 五站 e2e 通过；D 门验收仍待 D1 六项 + 独立复跑 + 来源核实。历史限制记录见 `d_gate_status.md` |
| D1 六项 + schema v2 | ⏳ 对方侧待跑 | `exception` 模板字段留空 |
| Excel / PPT | ⏳ 押后 D14 | — |

## 三项实验一句话

- **H1**：`N*=2153`，`power(p_design=0.10)=0.9006`，`power(p_0=0.08)=0.0241` —— 设计备择值不是形式主义。主检验 `U=0.001712 ≪ α` ⇒ 停止创新叙事。**但**实验 B 在 2153 次里一次都没触发 e-BH 拒绝（阈值 `1/α=20` vs `M_τ≈1.09`），这轮实际检验的是「财富能否达到阈值」而非「停止规则是否破坏 FDR」，已入档为下一版设计待处理项，未偷偷重跑。
- **F 门**：真装 `purgedcv 1.0.4` / `arch 9.0.0`。切分器对称差 `[34,35,36]` 精确归因；`smoke.dsr_p` 是 `1−PSR` 而包返回 `PSR`（互补量，非写错但会报反）；`dsr_N=12` 相对 `effective_n_trials=10` **高估** ⇒ DSR 更保守。F1–F6 不销。
- **D 门**：Yahoo `query1/query2` 403 `policy_default_denied`、stooq 403；`yfinance` 连 AAPL 都返回空并误报 "possibly delisted"。FinRL-Meta 一手 README 数据源表证明免费 Yahoo 不带退市状态 ⇒ 结构性限制。合成适配冒烟三轴全绿，但**明确标注非真数据**。

## 记账

审计层崩溃累计 7 次（harness `np` 未导入、`band_of` 元组、F 门归因脚本 3 次、本轮补丁脚本 2 次 + `cd` 链解析失败 1 次），全部自报、全部修订重跑，**工件层两代全程绿，未披露数 = 0**。⑦ 号账在案不销。

**v3 六次 + v4 五次 + ⑧ + v5 三次 + v6 三次 + v7 三次 = 累计 21 次**：pytest 未装、purgedcv/arch 因 HOME 漂移再次不可见、3 条蓝图断言把「引用并否定」算进主张域、非交易日夹具构造错、Timedelta warning。全部自报、全部修订重跑，`pytest -q` 终态 24 passed 零 warning，工件层与封板件未动。详见 `PATCH_NOTES_v3.md` / `PATCH_NOTES_v4.md` / `PATCH_NOTES_v5.md` / `PATCH_NOTES_v6.md` / `PATCH_NOTES_v7.md`。

**本轮新增一笔转录层缺口**：`f_gate_attribution.py` 的签名诊断行原先是单独 `print`，只进 stdout、未进 `f_gate_attribution.txt` 存档。已纳入 `out` 首项补齐；stdout 零变化，存档新增 1 行。属第⑥号第 1 笔同族（转录层），不升级为数据完整性账。
