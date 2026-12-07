# fin-audit

**验钞机，不是印钞机。** *(A banknote checker, not a money printer.)*

**English (30 seconds):** fin-audit is a statistical-validity audit layer for financial backtests.
It does not trade, predict, or produce alpha. You feed it a backtest's return series; it runs a
five-station acceptance pipeline (leakage-safe splitting, multiple-testing correction, cross-seed
aggregation) and emits a deterministic, SHA-256-accounted report stating whether the readings are
internally consistent — while keeping honest, hard-pinned gate states for what it *cannot* answer
(formula fidelity vs. first-hand papers: NOT_OPEN; real-market data acceptance: BLOCKED).

Quickstart (Linux/macOS; Windows 10.0.19041+ needs no extra config):

```bash
git clone https://github.com/dotfaker-sys/fin-audit.git && cd fin-audit
pip install -r REQUIREMENTS_LOCKED.txt && pip install -e .
pytest -q                                    # 200 tests
fin-audit verify --config 03_EXPERIMENTS/cli_fixture/verify_config.json --out /tmp/fa_out
# → stages 5/5 · hash checked=22 mismatches=0 · gates F=NOT_OPEN D=BLOCKED D1=PENDING
```

Use **your own backtest returns** (CSV, wide `date,A,B,...` or long `asset,date,ret`):

```bash
fin-audit ingest --returns your_returns.csv --out my_contract   # 10-minute path
fin-audit verify --config my_contract/verify_config.json --out my_report
python tools/demo_audit.py                                      # 3-minute what-it-caught demo
fin-audit serve --port 8300                                     # pip install -e ".[web]" 全功能 Web 工作台（React SPA + /api/v1：CSV/在线抓取/契约三模式、Job Center、预览曲线、一键 Demo，门状态硬钉）
```

一个金融回测统计有效性评估工具 / 现成方法的严格适配与证据验收层。它不输出买卖信号、不接实盘、不预测价格、不产生 alpha、不训练模型。输入是一组回测回报与实验配置，输出一份带 SHA-256 账目的判定报告：在防泄漏切分、多重检验校正、跨种子聚合之后，这批读数内部是否自洽。

## 边界（先读这一段）

- 绿灯只裁**内部一致性**，不代表公式验真，也不代表真实金融有效性。
- **F 门** `NOT_OPEN`：F1–F6 公式逐符号对一手原文尚未销案。
- **D 门** `BLOCKED`（验收未开）：含 2 只退市股的真实 A 股快照**已入仓**并走通
  strict 契约 + CLI 五站端到端（D2-03，见 `03_EXPERIMENTS/d_gate/`），但快照
  **来源未核实**（provenance 16/16 UNKNOWN），且 D1 六项与独立环境复跑未完成——
  三个条件齐备前验收不开；`report.py` 的 `GATE_STATES` 常量保持硬钉。
- **D1** `PENDING`：真实环境提交哈希待回传。
- 三态由 `fin_audit/report.py` 的 `GATE_STATES` 常量硬钉，流水线不得改成 OPEN。
- 不宣称统计方法创新；`purgedcv` / `arch` / `rliable` 的统计能力不是本项目原创，本项目只提供严格适配与防错外壳。
- SHA-256 只提供**可独立复算的篡改检测**，不提供不可伪造性；非伪造性靠第四站复跑。

## 安装与复跑

```bash
pip install -e .
pytest -q
fin-audit verify --config 03_EXPERIMENTS/cli_fixture/verify_config.json --out /tmp/fa_out
```

依赖版本注意：`rliable 1.2.0` 要求 `arch<8`；`arch 7.2.x` 与 `statsmodels 0.15` 不兼容。已验证可跑的组合见 `REQUIREMENTS_LOCKED.txt`。

端到端预期读数：`stages=5/5`、`checked=22 / mismatches=0`、`gates: F=NOT_OPEN D=BLOCKED D1=PENDING`。

真实数据契约（D2-03）同样可复跑（读数标注"来源未核实"）：

```bash
fin-audit verify --config 03_EXPERIMENTS/d_gate/verify_config_realdata_v2.json \
  --out /tmp/fa_out_real --strict
python 03_EXPERIMENTS/d_gate/d_gate_realdata_v2.py   # 四口径实验；C0≡v1 重放断言内嵌
```

## D 门 v2 现状（2026-12-05）

- 16 只 A 股手选池（含 2 只退市股）快照入仓；收益序列由预注册 §2 数据状态机
  驱动（停牌冻结 / market_exit 结算 / 禁止"缺失→0"），逐文件 SHA-256 记账于
  `data_provenance.json`（来源全 UNKNOWN——诚实记档，不是缺陷）。
- 主口径（F）下 v1 填零缺陷的影响被量化：冠军策略在口径间翻转、个别策略年化
  夏普差达 1.0+（详见 `03_EXPERIMENTS/d_gate/d_gate_realdata_v2_report.md`）。
- 复核无需对话上下文：`03_EXPERIMENTS/d_gate/D2_REVIEW_CHECKLIST_v2.md` 8 条
  自足验证项，每条带预期输出。
- 验收仍不开：待数据来源核实 + D1 六项 + 独立环境复跑。

## 目录

| 路径 | 内容 |
|---|---|
| `fin_audit/` | 17 个模块：路径解析、切分、口径对齐、预注册阈值、面板、D 门、数据状态机（lifecycle）、数据溯源（provenance）、多种子聚合、e-BH、CLI、报告、数据接入（ingest）、Web 工作台（web）、在线抓取（fetch_tencent，出生证随契约归档） |
| `tests/` | 17 个测试文件，170 条；同环境同输入可全绿，跨环境以行为层对拍为准 |
| `tools/` | `build_manifest.py`：MANIFEST 机器生成器（公开复算）；`demo_audit.py`：3 分钟演示（真实数据五站 + 冠军翻转 + 复算读数） |
| `01_SEALED_PROTOCOL/` | 封板协议、切分门禁、变异电池、两代冒烟、哈希梯子 |
| `02_COVERAGE_AUDIT/` | 覆盖度审计（当前 v1.8 整份未签字，H1=UNCERTAIN；v1.6 为未送达的内部迭代留档，v1.7 为上一代交付件；更早代际见 git 历史） |
| `03_EXPERIMENTS/` | H1 Monte Carlo（v5）、F 门对拍、D 门 v2 实验（真实数据四口径敏感性 + 独立复核清单）、真实数据契约与溯源、合成夹具 |
| `04_DELIVERY_HISTORY/` | 封板件 0 改动对拍基准 zip + 逐代 PATCH_NOTES |
| `ROADMAP.md` | 升级计划（v1.0.x 工程修复 → F 门 → H1 修正 → D 门真实数据） |
| `MANIFEST.md` | 全量逐文件哈希（174 条 + 自身 = 175；生成器在 `tools/`；v1.8 后续交付物更新） |

> **2026-12-05 瘦身**：蓝图 HTML ×5、平铺副本目录、构建脚本、两个非对拍 zip、
> coverage 旧代际共 66 文件已删除，原件见 git 历史 commit `bbf310b`（不改写历史）。

## 四个工程里程碑

`0.1.0` 路径解耦 → `0.2.0` 切分/口径 → `0.3.0` 面板/D 门 → `0.4.0` 聚合/e-BH → `1.0.0` CLI/报告。**四个里程碑走完，两扇门一扇都没开。**

## 许可

本项目原创代码以 Apache-2.0 授权，见 `LICENSE`。第三方组件的许可与署名见 `NOTICE`。版权论文全文与扫描页不随本仓库分发。
