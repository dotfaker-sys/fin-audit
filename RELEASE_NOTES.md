# RELEASE NOTES — v1.9.0（2026-12-07，最新）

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
