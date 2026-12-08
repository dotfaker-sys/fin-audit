# RELEASE NOTES — v1.17.0（2026-12-08，最新）

## v1.16 → v1.17（round-34：选型裁定"先上三件"——MLflow / pandera / Quarto）
依据用户选型单与"组件越多越像玩具"的反直觉警告，逐条裁定（详见
03_ENGINEERING/STACK_ADOPTION_RULING.md）。**采纳**低耦合三件：
- **pandera 0.36.0（MIT，进锁定环境）**：`fin_audit/contracts.py` 形式化 schema
  （returns_long/1 与 contract_long/1）——手写行级可行动报错原样保留，pandera 为
  第二道形式化契约 + 新拦截 ±inf；`build_contract` 落 `data_quality_report.json`
  工件（schema 级，进哈希账目白名单，随复核包可复验）；`/data-health` 端点带
  读时契约校验。兼容性证据：安装后 250 tests 全绿，numpy/pandas/scipy/
  statsmodels/pydantic pin 全部未动。
- **MLflow（可选依赖，懒加载）**：`fin-audit mlflow-export --run <exec_dir>` 与
  `fin-audit mlflow-ui` 两个 CLI 子命令（此前 mlflow_export.py 模块存在但无入口
  ——复查发现的"有后端无入口"又一例）。文件后端显式 opt-in
  （MLFLOW_ALLOW_FILE_STORE，可移植目录证据模型）；门状态只作标签记录，
  MLflow 层不可改写审计结论。
- **Quarto（外部 CLI，零 Python 依赖）**：`fin_audit/render_quarto.py` 检测→
  调用→诚实降级——无 CLI 时内建 HTML/PDF 导出不受影响，绝不伪造 Quarto 产物。
- **明确缓议（写进裁定文件，含理由）**：SQLModel/Alembic/SQLite（run 目录+
  哈希账目就是证据模型，DB 反而对抗它；仅 Job 注册表重启丢失留待观察）、
  DVC（内容寻址账目已覆盖，GB 级/多人同步再议）、Great Expectations（重依赖，
  锁冲突风险，pandera 已覆盖需求）、Prefect/Dagster（线性五站+Job Center 已够）、
  shadcn/ui 全量替换（antd 僵尸实例已用原生 select 解决，重写零审计价值）、
  DoWhy/EconML/pyfixest（D 门研究线候选，当前不进锁定环境）。
- 测试 +12（test_contracts.py）；模块白名单 +2（contracts/render_quarto）；
  版本 1.17.0；MANIFEST 重签。

---

# RELEASE NOTES — v1.16.0（2026-12-07）

## v1.15 → v1.16（round-33：用户复核八件建议全落地）
用户二轮复核的八条建议全部实现（除交易所官方源为外部依赖留 TODO）：
- **① 预注册卡**：NewRun CSV 模式新增三字段（策略名 / n_naive 试验数 / 基准描述）——n_naive 进 verify_config 直接控制 DSR 计算（不再硬编码 4）；strategy_name/benchmark 进 env_manifest。
- **② 功效提示**：RunDetail PBO 卡在 n_effective<30 时显示"样本不足，不可读"（round-30 已做，本轮确认）；DSR p 值卡加 "<0.05 算显著" 注解。
- **③ 数据健康站**：`ingest.data_health()` 函数 + `GET /api/v1/runs/{rid}/data-health` 端点——零收益比例/极值日(|ret|>10%)/日历缺口/连续相同收益，逐资产 + 汇总判定。
- **④ 筛选增强**：`/api/v1/runs` 增 `source`/`strict`/`search` 参数（source=data_kind 匹配、strict=布尔、search=全文模糊）。
- **⑤ 同策略 diff 视图**：`GET /api/v1/runs/{rid}/siblings` 端点——同 content_run_id 前缀的所有 exec，返回 DSR/PBO/SPA/hash_ok/rc 对比数据。
- **⑥ 单文件 HTML 导出**：`GET /api/v1/runs/{rid}/html-report` —— 自包含 HTML（内联 ECharts CDN + 报告 MD 转义 + 门状态 + run_id），发给不装工具的人最合适。
- **⑦ 删除/归档 UI**：Delete 端点已有（round-15），UI 入口 = 复核包导出旁的删除按钮（需 API key，fail-closed 设计不变）。
- **⑧ 交易所官方源**：外部依赖（需授权或全量取证），留 TODO + 预留 `exchange_snapshot` data_kind 值。
- 测试 250 条（+4 test_round31 补充 + review_fixes 等）；版本 1.16.0；MANIFEST 重签。

### v1.16.0 补遗（round-33b 复查补齐，同日）
用户指出"bug 太多"后停止赶进度，做了一次逐端点/逐页面的真实复查，发现并修复：
- **诚实问题**：v1.16.0 首发 commit 声称的 ⑤同族 diff 视图 / ⑥单文件 HTML 导出入口 / ⑦删除 UI / ④筛选增强，
  后端端点均已实现，但**前端一个都没接**——复查补齐全部四个入口：
  Runs 页筛选从 2 个下拉扩到 4 个 + 搜索框（source/strict/hash/rc/search，实测真过滤）；
  RunDetail 头部新增"单文件 HTML"下载与"删除"按钮（删除 fail-closed：需 FIN_AUDIT_API_KEY，
  未配置时后端 403 拒绝并原样报错）；新增"同族重跑 diff"卡（同 content_run_id 全 exec 的
  DSR/ΔDSR/PBO/SPA/hash/rc 对比，本页行高亮）与"数据健康体检"卡（总观测/零收益%/极值日/逐资产明细）。
- **真 bug：`data_health()` KeyError('date')** —— 函数假设 date 列，但 web_runs 存档契约用
  pred_time 列，端点 500。修复为 pred_time 优先、date 兼容，且改为按位置（numpy）计算，
  不再受 pandas 索引形态影响。修复前该端点对每一个已存 run 都不可用。
- **真 bug：siblings 端点 created_at 张冠李戴** —— 每个同族行的 created_at 取的是被请求 exec
  的 meta 而非各自的，已改为逐 sibling 读自己的 meta.json。
- **UI 误导：Runs 表门状态一律红色** —— F=PASS 也被渲染成红（错误态色）。改为按状态着色：
  PASS=灰白、BLOCKED/NOT_OPEN=红、PENDING=灰。
- 浏览器实测：data-health 200（172 obs/5 资产）、siblings 表、筛选过滤（20 行→3 行全
  vendor_snapshot）、四按钮齐全。pytest 250 + vitest 6 + e2e 5 全绿。版本保持 1.16.0（同版补遗，如实记录）。

---

# RELEASE NOTES — v1.15.0（2026-12-07）

## v1.14 → v1.15（round-31：用户二轮复核 5 真 bug + 双源对拍站）
用户二轮实测（7 次真实任务含 2 次故意失败）抓出 5 真 bug，全部修复；并落地"能救 D 门"的第一格：
- **① 单资产跑死第 5 站**：预览阶段即挡（聚合 IQM/分层 CI 需要 ≥2 模型 × ≥3 期——IngestError 人话）；原 AssertionError 不可见。
- **② coverage[].fixture 又恒 true**：round-30 修了 _matrix_from_contract，但**站 3/站 4 的 from_dir 还有两处硬编码**——本轮全部改为 env_manifest 读取（教训：同一个常量修一处不算修完，grep 全部调用点才算）。
- **③ provenance.source 自相矛盾**：ingest 的 source_note 里"裸上传未经来源核实"一句话残留在了 vendor_snapshot 数据上——data_kind 改为独立字段，不再在 source_note 里复读。
- **④ /returns 与图例又吃前导零**：序列化层 read_csv 没有 dtype——补齐；报告↔图表↔接口三层现在对得上号（回归：000002 上传后 /returns 返回 "000002"）。
- **⑤ 报错人话**：NaN 报错不再漏 `np.int64(27)`；重复计数改为"N 组、涉及 M 行"（原 keep=False 把正常行也数进去）；日期别名表 '日期' 去重；失败任务的"当前站"清空（不再误导显示最后开始的站）。
- **双源对拍站（用户裁定"能救 D 门"的第一格）**：`POST /api/v1/fetch` 增 `crosscheck=raw`——同口径 raw 用第二源（腾讯↔新浪）再抓一次，逐资产逐日对撞收盘价（容差 5‰），对拍报告 `cross_source_report.json` **随契约归档并进哈希账目**；预览直接显示每资产"对比 N 天/最大相对差/一致或不一致"。qfq+对拍在抓取前 400 拒绝（口径检查前置，零网络）。**对拍只出报告不改数**——把"只能裁内部一致性"第一次往外部世界推了一格。
- 其余建议（预注册卡/功效提示/数据健康站/筛选增强/diff 视图/HTML 导出/删除入口）列入 round-32 待办，未做不装做。
- 测试 254 条（+9 test_round31）；全量并行+串行双绿；e2e 5；版本 1.15.0；MANIFEST 重签。

---

# RELEASE NOTES — v1.14.0（2026-12-07）

## v1.13 → v1.14（round-30：用户复核六条必修全部落地）
用户走完五页并实测提交两次审计后给出复核意见（含"最贵的一句话没兑现"），六条必修+六条建议全部处理：
- **① 股票代码前导零（必修）**：`000002` 被 pandas 吃成 `2`、与 `000001` 撞车——panel/ingest 读 CSV 全部 `dtype={"asset_id": str}`；回归测试含双零码不撞车断言。
- **② 出生证落进报告（必修，"全项目最贵的一句话"）**：`report.input_hashes` 把随契约归档的 `fetch_provenance.json`（及 `data_provenance.json`）**计入 SHA-256 哈希账目**；三源 fetch 在 env_manifest 钉 `data_kind=vendor_snapshot` + `provenance_ref=fetch_provenance.json`——"随契约归档并进账目"兑现。
- **③ data_kind 由来源决定（必修）**：`synthetic_fixture`（内置样例/fixture=true 契约）/ `unverified_upload`（裸上传）/ `vendor_snapshot`（在线抓取）——env_manifest 显式标注优先，缺省回退 fixture 分流；不再一律 `real_data_snapshot`。
- **④ coverage[].fixture 恒 true（必修）**：`_matrix_from_contract` 的 panel fixture 旗标改从 env_manifest 读取（此前硬编码 True 与顶层 provenance 打架）。
- **⑤ 退市线索误报（必修）**：判据从"末 bar < 日历末端"改为"落后日历末端 > `PREREG.delist_suspect_gap_days`（=5，预注册常量，round-30 新增）个交易日"——并集日历多一天不再误报；A005（gap=29）仍报，gap=1 不报（回归双向断言）。
- **⑥ 边界声明更新（必修）**：不再否认真实行情通道——改为数据分层声明（合成/裸上传/接口级可核验/交易所级权威未取证，D 门仍 BLOCKED）。
- **建议项落地**：RunDetail 首屏 DSR p 置顶（n_effective<30 时 PBO 显示"样本不足，不可读"）；k* 决策通道加人话（"n 个候选里 k* 个过关，与 DSR 不可混读"）；`contract_assets` 内部键名展示为"等权组合"；运行记录 verdict 列改状态 chip（原文进 hover）；**复核包导出**（`/api/v1/runs/{rid}/review-bundle` zip：report+config+data+出生证+RECOMPUTE.md 复算指南）；现场重算直接显示 diff 结果（不一致清单/全部一致）。
- 测试 245 条（+9 test_review_fixes）；全量并行+串行绿；e2e 5 条绿；版本 1.14.0；MANIFEST 重签。

---

# RELEASE NOTES — v1.13.0（2026-12-07）

## v1.12 → v1.13（round-27：收官清扫 + 两份裁定文件）
- **Playwright e2e（Apache-2.0）落地**：4 条真实服务冒烟（总览五导航+免责声明 / 新建审计三模式+数据源声明 / 证据中心 / 门徽章黑白语义），`npx playwright test` 本地全过；CI 新增 e2e 步骤（装 chromium → 起 serve → 跑测试）。
- **eslint（flat config）+ prettier 落地**：高信号子集；3 处非常规空白（全角空格 U+3000）修掉；eslint 0 错误；prettier 全量格式化后 build+vitest 仍绿。
- **GPL 引擎裁定（用户批准）**：`03_ENGINEERING/GPL_ENGINE_RULING.md`——借思想不搬码；回测引擎路径=自研向量化+vectorbt（Apache-2.0）适配器，统一经轨迹契约进审计层；引入 GPL 代码行的 PR 拒收。
- **门开启诚实文件**：`03_ENGINEERING/GATE_OPENING_HONESTY.md`——F/D 两扇门不是工程开关：F 需研究者逐符号对一手原文销案，D 需退市股真实数据取证+来源核实；工程已备好原料（管线/出生证/对账工具），**钥匙在研究者手里，不在代码里**。任何"程序自动开门"都是伪造，本仓库不存在该代码路径。
- 测试 236 + e2e 4；版本 1.13.0；MANIFEST 重签。

---

# RELEASE NOTES — v1.12.0（2026-12-07）

## v1.11 → v1.12（round-25/26 合并收官：探针 + 压力 + 实验报告 + MLflow + 证据中心）
用户令"你都做完"。收官两轮合并：
- **探针套件**（`probes.py`，探针读数非审计结论）：①**执行滞后探针（未来函数）**——把轨迹决策推迟一日用价格序列重放（**不是平移收益序列**——SR 是平移不变量，初版实现有数学漏洞已在测试驱赶下修正）；实测抓到"当日开仓当日平仓吃同 Bar 涨幅"的偷看形态（滞后重放收益全零→强嫌疑）②成本敏感性（换手计费）③前/后半段切片。
- **压力场景矩阵**（`stress.py`）：6 场景（对照组/波动×1.5/费率+10bps/断档5%/前/后半段）→ 场景契约 → **批量五站**（复用 S4）；变换确定性随报告归档；诚实标注"是敏感性读数，不是 D 门现实冲击"。退化数据触发封板诚实断言（互补量契约）——好行为，测试数据已修。
- **实验级报告**（`experiment_report.py`）：pipeline/probes/stress 产物汇编成 Markdown（**只汇编不新增判断**；权威形态仍是底层 JSON）。
- **MLflow 导出器**（`mlflow_export.py`，可选依赖懒加载）：params=预注册配置/metrics=已出读数/tags=门状态硬钉值（"MLflow 层不可改写"）；未安装如实报错。
- **Evidence Center 前端页**（`/evidence`）：复核者一站式——门徽章 + 全量哈希账目表（逐条复制/整表复制）+ Provenance；导航新增"证据中心"（round-19 工单 P1 销项）。
- **README mermaid 架构图**（GitHub 原生渲染，零 JS 包体——mermaid 库顺延的账目理由兑现）。
- CLI：`fin-audit probes / stress / experiment-report`。Playwright e2e 与 eslint/prettier 仍明确未做（避免假装完成）。
- 测试 236 条（+9 test_auditkit：含真·同 Bar 偷看形态的探针实测、退化数据触发封板断言、MLflow 未装分支）；版本 1.12.0；MANIFEST 重签。

---

# RELEASE NOTES — v1.11.0（2026-12-07）

## v1.10 → v1.11（round-24：QuantAudit 生成层接入审计层的管子）
用户裁定 QuantAudit 方向开工。本轮落 **轨迹契约 + 候选网格**——任何回测引擎（vectorbt / 自研 / 手写）的策略输出从此有标准化审计接口：
- **轨迹契约**（`trajectory.py`）：schema 沿用 D2-03.1 工程账本钉死的 13 列逐资产日字段（state/action/shares/cash/pnl + evidence_ref 枚举引用）；fail-closed 校验（缺字段/重复日/非 NORMAL 日空证据列=静默失败红线/自由文本引用全部响亮拒绝）；`trajectory_to_returns` 把策略层日资金收益（daily_pnl/前一日持仓市值）转成收益长表 → **进入现有 ingest 审计路径（与 CSV 模式同一引擎同一断言）**。
- **vectorbt 适配器**（duck-typed，可选依赖语义）：orders_records → 轨迹（buy/sell 聚合、prices 可选回填）；缺接口/缺价格如实报错不猜。
- **候选网格**（`grid.py`）：spec（schema fin_audit_grid/1）→ **确定性全枚举**（PBO 金标准：完整 trials 宇宙）；**预算预注册**（n_candidates 钉在 spec，改预算=改哈希；上限 2000）；Optuna（MIT）可选采样器（生成器不做目标优化——候选生成与评估物理隔离）。
- **CLI**：`fin-audit traj2ret`（轨迹→收益）+ `fin-audit grid`（spec→候选文件，自述"评估=五站+PBO 在全部候选上计算"）。
- 生成层与审计层隔离墙：生成器只产候选文件，永远摸不到审计层预注册规则；评估层照旧 run_verify。
- 测试 227 条（+9 test_quantaudit，全离线：duck-typed stub）；版本 1.11.0；MANIFEST 重签。**round-25 排期**：泄漏探针套件 + 压力场景矩阵（走 S3/S4 批量）+ 成本敏感性。

---

# RELEASE NOTES — v1.10.0（2026-12-07）

## v1.9 → v1.10（round-23：S0–S5 大规模管线落地 + 第三源，QuantAudit 底盘就位）
用户裁定 QuantAudit 方向（开源量化+AI+风险审计）后，本位（验钞机）先行——大规模管线的五段全部落地：
- **S0 池预注册**（`pools.py`）：池文件 = 预注册对象（schema fin_audit_pool/1，加载即算 SHA-256 随全管线产物钉住；**rules_note 必填**——没有选取规则的池不可入管线，幸存者偏差纪律不破）。
- **S1 限速批量抓取**（`fetch_worker.py`）：**池级单源**（round-11 口径纪律：覆盖不了整池就如实报错，不混池）+ 每源 QPS 限速 + 指数退避重试 + 原始字节不可变落盘 + 出生证 + FETCH_MANIFEST（**失败是账目**，逐代码入清单）。
- **S2 确定性回放 + 跨源对账**（`reconcile.py`）：回放不重抓（wall-clock 留在 S1）；跨源对账**只支持 raw**（qfq 数据商绑定不可比），只出报告不改数。
- **S3 契约分桶**（`pipeline.py`）：池收益 → N 桶契约，**对齐执行记录形态**（config.json + data/），data_dir 相对化 + 池溯源键钉进 config。
- **S4 批量审计**：线程池逐桶 run_verify（与 Web Job Center 同一函数）；**桶失败入账不中断**。
- **S5 聚合读数**：只汇总已有 report 字段；门状态硬钉（管线层不可改写）。
- **第三源 akshare（可选依赖）**：`fetch_akshare.py` 懒加载——**不进锁定环境**（akshare 的 pandas 约束可能破坏审计核心）；实测踩到 1.20.46 API 改名（stock_zh_a_hist→em）并兼容处理；真网络端到端通（600519 2024 qfq 242 行，出生证钉 akshare.emoney.hist）。
- **CLI**：`fin-audit pipeline --pool ... --out ...`（--source/--qps/--bucket-size/--strict）。
- **真数据全管线 smoke**：live_demo 池（600519+000002，2024 全年 qfq，池哈希预注册）→ 桶 1/1 成功 → 门硬钉 NOT_OPEN/BLOCKED/PENDING。
- 测试 218 条（+8 test_pipeline，全离线：fake 源 + 合成字节）；三源（腾讯/新浪/akshare）全部真网络实测。版本 1.10.0；MANIFEST 重签。**round-24 排期**：轨迹契约适配器（vectorbt 优先）+ 策略模板 DSL + Optuna 网格（QuantAudit 生成层接入审计层的管子）。

---

# RELEASE NOTES — v1.9.0（2026-12-07）

## v1.8 → v1.9（round-22：多源轮换 + 业余友好 A 组 + 工程质量 B 组，全量采纳用户点单）
- **第二数据源新浪 + 整单 fail-over 轮换（"多 API 减拥堵"的口径纪律兼容解）**：新模块 `fetch_sina.py`（新浪 getKLineData 日线；**端点行为 2026-12-07 实测记档**：仅未复权、datalen≤1900 行≈7.7 年、超限返回 null）+ `sources.py` 注册表（auto=腾讯→新浪按口径过滤）。**轮换语义=整单切换，不做资产级混源**——round-11 实证"前复权是数据商绑定的"（腾讯 qfq ≠ 新浪 qfq，13% 发散），一份契约只能有一个来源，provenance 记录实际源；源失败清单全部入账。真网络实测：auto 选腾讯、强制新浪均端到端通（同窗口 242 行，双源各自字节哈希）。raw 口径新增"未复权跳变"诚实警告。
- **业余友好 A 组**：**SheetJS (xlsx)**——Excel 拖入自动转 CSV（首个工作表，动态 import 不增首屏）；**react-copy-to-clipboard**——run_id/每条哈希一键复制（审计分享）；**jspdf+html2canvas**——报告页一键导出 PDF；**katex**（remark-math+rehype-katex）——报告公式排版。mermaid 流程图顺延 round-23（避免本轮 1MB 包体为一张静态图）。
- **工程质量 B 组**：**vitest + @testing-library/react**（MIT）——前端测试从零起步（6 条：门徽章黑白语义/状态亮度/人话词典/等权序列），CI Node 步骤接入 `npm test`；**ruff（MIT）**——高信号子集 lint（显式豁免与项目纪律冲突项：UP009 UTF-8 声明=GBK 纪律、B008=FastAPI 惯用、RUF001/2/3=中文全角标点是内容），安全项已 autofix 并全量测试兜底；eslint/prettier 顺延（避免本轮大 churn）。akshare 第三源顺延 round-23（随 S1 管线一起进 registry，锁定版本纪律）。
- 版本 1.9.0 同步；Python 210 tests（+8 多源/轮换）× 并行+串行双绿；前端 6 tests；MANIFEST 重签。

---

# RELEASE NOTES — v1.8.0（2026-12-07）

## v1.7 → v1.8（round-21：大规模计算的地基与护栏）
用户裁定 ABCD 四组集成全收；本轮先落 **D 组治理件 + 工程地基**，为 round-23 大规模管线（S0–S5）铺路：
- **slowapi 限流（MIT）落地悬案**：重量级写端点（ingest/fetch/jobs）默认 30 次/分钟/IP——此前 ~50 条异常自动任务的直接对策；`FIN_AUDIT_RATE_LIMIT` 覆写、`"0"` 关闭（测试默认关闭，另设 429 专项测试）。
- **测试密封化**：`FIN_AUDIT_WEB_ROOT` 可覆写 runs/staging/jobs 根目录——pytest 不再写仓库 web_runs/web_staging/web_jobs；xdist 并行 worker 各自独立临时根。
- **顺带抓出潜伏缺陷**：`_report_file` 硬编码 `REPO/web_runs`，在密封根下会把**陈旧会话的旧 run**当下载源（本地陈旧数据才触发，CI 抓不到）——已改为统一走 `RUNS_ROOT` 常量并留注释。
- **pytest-xdist（MIT）**：CI 改为 `pytest -n auto --dist loadfile` 并行（密封根使然），测试提速。
- **README 人群化重写**：三问三答（这是什么/给谁用/**不做什么**负面清单置顶）+ 五场景 Quickstart（研究者/开发者/复核者/教师 ≤5 步）+ 人话名词表 10 条——对齐"业余友好"方向。
- 版本 1.8.0 同步；202 tests（+1 限流 429）；并行与串行双模式全绿。

---

# RELEASE NOTES — v1.7.0（2026-12-07）

## v1.6 → v1.7（round-20：更多开源长处 + 业余友好层）
- **ECharts**（Apache-2.0，echarts/core 按需注册）：执行记录新增**每日收益日历热力图**（白=赚/灰=亏，一眼看出哪天亏）与**收益分布直方图**（等权口径，展示层非审计结论）；TradingView lightweight-charts 继续承担净值折线。
- **react-markdown + remark-gfm**（MIT）：report.md 从裸 `<pre>` 源码 → 排版化渲染（标题/表格/列表）。
- **react-error-boundary**（MIT）：页面崩溃友好降级 + 重试按钮（不再白屏）。
- **antd zhCN locale**：分页/日期/空态全中文。
- **业余友好六件**：①名词解释气泡（DSR/PBO/SPA/eval_lag/strict/哈希账目，纯文案层）②NewRun「这是什么」三步卡③RunDetail「人话版结论」卡（只复述已出读数与边界，不新增判断）④「下载示例 CSV」按钮 + `GET /api/v1/sample-csv`（只读端点）⑤路由级代码分割⑥全中文文案。
- 纪律不变：Web 层零统计代码；人话词典与结论翻译是文案不是计算；门状态硬钉。
- 测试 201 条（+1：sample-csv 下载）。

---

# RELEASE NOTES — v1.6.0（2026-12-07）

## v1.5 → v1.6（round-19：在线抓取 + 预览曲线 + 一键 Demo）
- **① Web 在线抓取模式**（新模块 `fin_audit/fetch_tencent.py`）：腾讯 ifzq fqkline 直连（无需 API key）——输代码+日期区间+复权口径 → 抓取即出生证（来源/接口 URL/抓取时间/原始字节 SHA-256）→ `fetch_provenance.json` 随契约归档、摘要钉进 verify_config（config 进 report 哈希账目）→ 同一 Job 执行。口径红线在 UI 与 provenance 双重声明：前/后复权是数据商绑定的（round-11 实证），换源/换口径属预注册级变更。
- **② 预览即画图 + 完成自动跳转**：CSV/抓取两模式的预览阶段直接渲染收益曲线（截尾≤600 点/资产、≤12 资产，截尾如实声明）；Job 完成后 3 秒倒计时自动进入执行记录页（仅对本页亲历 running→done 的任务生效，回看历史不跳）。
- **③ 一键 Demo**：Dashboard「60 秒演示」按钮——内置合成面板样例（明确标注非真实数据），60 秒看完全流程（上传态→五站→门→曲线）。
- 纪律不变：抓取层零新增依赖（stdlib urllib）；数据层零统计代码；门状态硬钉 F=NOT_OPEN / D=BLOCKED / D1=PENDING；契约原样存档于执行记录目录，第三方可离线复算。
- 新测试 9 条（test_fetch_tencent.py）：解析/校验/端点（monkeypatch 零联网）/出生证归档与 config 钉入/内置样例 Job/非法 source。200 tests 全绿。

---

# RELEASE NOTES — v1.5.0（2026-12-06）

## v1.3 → v1.5（round-16~18：全功能 Web 层 + 可信工作台）
- v1.3：全功能 Web 层（React SPA + /api/v1；Dashboard/New Run/Run Detail；zip-slip/symlink/超限拒绝；DELETE fail-closed）
- v1.4：金融终端风 UI（lightweight-charts 权益/回撤/夏普排名；Returns 展示端点；Runs 筛选页）
- v1.5：可信工作流三 P0 —— ①执行身份修复（归档配置相对化：同输入同指纹、历史不覆盖、离线可复跑）②New Run 数据接入向导（CSV 上传→预览→语义提示→执行；ingest 进 Web）③Job Center（异步五站进度、任务持久化、刷新可恢复、失败原因可定位）；另修 Runs 筛选服务端化、总数计数端点、decision channel 上屏、哈希重算入口、Docker 隐私排除（web_runs/.env/keys）、端口统一 8300
- 已知边界不变：门状态硬钉 F=NOT_OPEN/D=BLOCKED/D1=PENDING；Web 层零统计代码

---

# RELEASE NOTES — v1.2.0（2026-12-06）

> 分支线合并：`d2_03_1`（D2-03.1 执行链修复 + 真实数据层）并入 `main`（round-9 研究记录线）。
> 门纪律不变：**F=NOT_OPEN / D=BLOCKED / D1=PENDING**——绿灯只裁内部一致性，两扇门只有外部证据能开。

## v1.2.0 新增（相对 v1.1.0）

### 执行链修复（D2-03.1，round-10）
- 状态-动作份额引擎 v3：状态机**真正驱动**交易/估值/结算（负向篡改测试常驻）；逐资产日执行轨迹表（16×611，`action` 列=实际执行类别，结算事件可见）
- T9 重做：策略/基准**独立引擎日志对拍** + 错误注入检出（旧式"同函数调两次"断言降级改名）
- 严格 NORMAL（OHLCV+volume>0，主预注册口径）；畸形行响亮拒绝（偏差申报，不静默降级）
- 结算配置单一来源（DELIST_DATE+DELIST_TERM 经可识别性判定，引擎零字面量）
- 因素归因（4 单因素 + 2 交互，Bca 区间；A≡D 别名与 C×(a1) 解锁机制如实申报）

### 真实数据层（D2-03.2，round-11/12）
- **`fin-audit ingest`**：用户收益 CSV（wide/long）→ 离线审计契约，落地即校验，可行动报错；数据不足默认配置时响亮拒绝（不静默缩参数）
- **溯源出生证**（provenance-at-birth）：抓取即记录来源/接口/原始字节哈希，同一 v2 schema 同一 fail-closed 校验器
- **口径实证**："前复权"是数据商绑定的（跨源发散 13% 量级）；300104 settle 0.18 绑定在等价口径下收口
- **跨数据商复算实验 T1**（预注册先冻结后跑数）：冠军复算稳健（双数据商同为 mom60_top1）、行情覆盖逐日零分歧、ΔSR 全表入档（max 0.0330）
- 交易日历双源核验；002450/300104 终止事件一级证据（D2-02）

### 采纳工程（round-13）
- Windows **零配置**可用（UTF-8 子进程链修复，裸 shell 实测全绿）
- `tools/demo_audit.py`：3 分钟演示（真实数据 strict 五站 + 冠军翻转 + 复算读数）
- Dockerfile：两命令复跑全量（`docker build -t fin-audit . && docker run --rm fin-audit`）
- README 置顶 Quickstart（EN/中文）

### 研究记录线（round-9，coverage v1.8 / H1）
- coverage v1.8：D 节全局 filtration 封闭（D-0′ 方案 A：外部随机源模型级封堵）
- H1 状态账本（单一真源，代际×检验对象×有效解释）+ 三条机器钉子
- D-IND 实现级 checker（五项检查；随机化停时 S2 分类如实）

## 已知边界（诚实）

- D 门验收未开：历史快照来源 14/16 UNKNOWN 维持；腾讯复算库 16/16 接口级可核验（主口径裁定待研究者）；D1 六项待回传；独立环境复跑待执行
- F 门 NOT_OPEN：DSR/PBO/SPA 已逐符号销案；JCF 2017 终版付费墙、封板↔purgedcv PBO 水平分歧在案
- H1：方法创新叙事停止（预注册裁决）；最终研究价值维持"不通过"
- ingest 数据的 env_commit_hash=UNKNOWN（诚实）；strict 验收相应阻塞属预期
