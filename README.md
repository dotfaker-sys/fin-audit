# fin-audit — 回测验钞机（不是印钞机）

> **这是什么**：把回测收益交给一台"验钞机"，跑五个检查站，给你三个数字——
> 过拟合概率（PBO）、运气扣除后的夏普可信度（DSR）、策略是否真比基准强（SPA）——外加一份 SHA-256 账目齐全、可离线复算的报告。
>
> **不做什么**（先说清楚）：不荐股、不预测价格、不生成策略、不接实盘、不输出买卖信号。
> 绿灯只裁内部一致性，不代表公式验真或真实金融有效性。

## 给谁用

```mermaid
flowchart LR
    A[策略来源: 手写 / 调参 / AI 生成] --> B[生成层<br>模板 · FinRL · Optuna]
    B -->|轨迹契约 13 列| C[审计层 FIN-AUDIT<br>五站 + 门 + DSR/PBO/SPA]
    D[数据来源: CSV / 腾讯 / 新浪 / akshare<br>出生证随契约归档] --> C
    C --> E[证据层<br>报告 + 哈希账目 + 探针 + 压力]
    E --> F[复核者 / 教师 / 研究者]
    style B fill:#1a1a1a,stroke:#333
    style C fill:#262626,stroke:#e8e8e8
```
*生成层可以张扬，审计层必须冷漠——墙是砌死的。*

| 你是 | 你能得到什么 | 入口 |
|---|---|---|
| **量化研究者 / 研究生** | 回测过拟合体检：PBO/DSR/SPA + 预注册式流程 | 场景 A/B |
| **独立策略开发者** | 发出去之前先自审一遍，别把运气当能力 | 场景 A/B/C |
| **复核者 / 审计方** | 收到报告先验哈希账目，再离线复算对拍 | 场景 D |
| **老师 / 课程** | 讲数据完整性、多重检验、诚实边界的活教材 | 场景 E |

## 五个场景（每个 ≤5 步）

**场景 A · 我有收益 CSV（最常见）**
```bash
pip install -e ".[web]"
fin-audit serve --port 8300          # 浏览器打开 http://127.0.0.1:8300
# 新建审计 → ① 我的收益 CSV → 上传 → 预览（先看曲线）→ 开始审计
# 想用 Excel？页面里"下载示例 CSV"照着列名填；Excel 另存为 CSV 也可以
```

**场景 B · 我有股票代码（在线抓取 A 股，无需 key）**
```bash
# 新建审计 → ② 在线抓取 → 输入代码（如 600519, 000002）+ 日期区间 → 抓取并预览 → 开始审计
# 抓取即出生证：来源/接口/时间/字节哈希随契约归档，进报告哈希账目
```

**场景 C · 命令行（CI / 脚本）**
```bash
pip install -e .
fin-audit ingest --returns your_returns.csv --out my_contract   # CSV → 契约目录
fin-audit verify --config my_contract/verify_config.json --out my_report --strict
pytest -q                                    # 236 tests + 4 e2e
```

**场景 D · 我收到一份报告要复核**
```bash
# 对方给你的是"执行记录目录"（report.json/md + config.json + data/ + 哈希账目）
cd <执行记录目录>
fin-audit verify --config config.json --out recomputed --strict   # 离线复跑
# 对比 recomputed/report.json 与原 report.json：读数应逐字节一致
# 网页端：Runs 页点开该 run → 哈希账目 → 现场重算
```

**场景 E · 老师审学生作业**
```bash
# 学生提交"执行记录目录"；你只看三样：五站是否 5/5、哈希账目是否 ok、门三徽章
# 数据造假（改过任何一个输入文件）会在哈希账目上现形
```

## 名词表（人话版）

| 词 | 人话 |
|---|---|
| **DSR** | Deflated Sharpe——把"试很多次总能撞上一个高夏普"的运气扣掉后，夏普还剩多少可信度。p 值越小越可信（惯例 0.05 以下算显著） |
| **PBO** | 回测过拟合概率——好成绩若靠反复调参"撞"出来，这个数字会偏高。越低越好 |
| **SPA** | Hansen SPA——检验一篮子策略里是否真有比基准强的，防"全体平庸硬挑冠军" |
| **eval_lag** | 信号日到执行日的滞后（T+1 就是 1）。太小可能偷看未来 |
| **--strict** | 严格模式：数据完整性违规直接阻断（rc=4），不给带病通过的机会 |
| **哈希账目** | 每个输入文件的 SHA-256 清单；改一个字节都对不上 |
| **三扇门** | F（公式对一手原文）/ D（真实行情+来源核实）/ D1（环境提交）——绿灯只裁内部一致性 |
| **执行记录** | `<内容指纹>-<序号>` 命名；同输入追加不覆盖；契约随记录归档，第三方可离线复算 |
| **出生证** | 数据从哪来：来源/接口 URL/抓取时间/原始字节哈希，抓取即记录 |
| **五站** | 数据契约检查 → 封板件检查 → 面板与切分 → 统计读数 → 多种子聚合 |

## 工程段（开发者）

```bash
git clone https://github.com/dotfaker-sys/fin-audit.git
cd fin-audit
pip install -r REQUIREMENTS_LOCKED.txt && pip install -e ".[web]"
pytest -q                                    # 236 tests + 4 e2e（CI: Linux + 锁定依赖）
fin-audit serve --port 8300                  # 全功能工作台（React SPA + /api/v1）
fin-audit pipeline --pool pool.json --out out/  # S1→S5 大规模管线（池→抓取→回放→分桶→批量审计→聚合）
```

- 架构：**Web 只做壳，统计只在 `run_verify()` 五站**；门状态由 `report.py` 常量硬钉，任何层不得改 OPEN
- 数据纪律：抓取即出生证（provenance-at-birth）→ 随契约归档 → 进报告哈希账目
- 部署：`docker compose up`（两个服务：批处理审计 + Web :8300，rootfs 只读 + cap_drop ALL）
- 限流：写端点默认 30 次/分钟/IP（`FIN_AUDIT_RATE_LIMIT` 覆写，`"0"` 关闭）

## 边界（诚实声明，逐条）

- 不宣称防篡改保证：SHA-256 提供独立复算的篡改检测，非伪造性由第四站复跑承担
- 合成夹具不冒充真实金融结论；数据对现实归 D 门行动清单（仍 BLOCKED）
- H1 全 H₀ 实验已加强；e-BH 只是已发表规则的实现，方法创新叙事已收口
- 无 GPU / 无插桩结论 / 无交易/模型 API；F 门 NOT_OPEN——一手原文逐符号销案前不评估

---
