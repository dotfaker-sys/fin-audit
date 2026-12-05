# 从这里开始

**一句话**：这不是一个交易策略，也不是一篇论文。这是一套「凭什么相信回测结果」的**验收协议**，外加一次「这个方向还有没有研究空白」的**开源覆盖度审计**，以及三项验证实验。

给别人看，先读这一页；再按编号挑感兴趣的看。

---

## 结论先说（2026-12-04）

| 问题 | 答案 |
|---|---|
| 有没有发现足以支撑新方法论文的研究空白？ | **没有**。九类成熟方法逐项核对后，没有确认出一个可证伪的 GAP |
| 那还做不做？ | **做，但换定位**：不宣称方法创新，定位为「金融回测统计有效性评估工具 / 现成方法的严格适配层」 |
| H1（序贯检验 filtration 缺口）怎么样了？ | 单流数学机制**机器复现**；指定配置下 R>0 频率未超标（`U=0.0017`），且实验 B 的 e-BH 阈值 2153 次一次未触发——实际检验的是「财富能否达到阈值」而非「停止规则是否破坏 FDR」（见 `03_EXPERIMENTS/h1/h1_findings.md`）⇒ 停止创新叙事 |
| 公式实现写对了吗？ | **未销案**。与 `purgedcv 1.0.4` / `arch 7.2.0`（锁定组合）对拍后，差异全部归「口径待核」，F1–F6 仍等一手原文 |
| 上真数据了吗？ | **没有**。行情 API 被拒（403），D 门 BLOCKED；含退市股的 universe 需要机构库 |
| 训练模型 / 接 API / 买 GPU 了吗？ | **都没有** |
| 工具链做完了吗？ | **做完了（v1.0.0）**，但**验收没完成**：F 门 / D 门仍关着 |

一句话收口：**代码可以零 bug 地实现一个错的公式，通道可以零泄漏地输送一份偏的数据。这套东西管的是「内部一致性」，管不了「对不对外部世界」——后两扇门还开着。**

---

## 包里四块，按这个顺序看

> **v2 增量（阶段一止血）**：包根新增 `pyproject.toml` 与 `fin_audit/`（路径解析唯一真源）。
> `03_EXPERIMENTS/` 的 5 个脚本已解除 `_verify_unzip/...` 硬编码与 CWD 依赖，
> 现在**任意目录**都能一键跑通；`01_SEALED_PROTOCOL/` 全部双签件**字节未动**。

> **v3 增量（蓝图修订 + 行动清单 01/02 开工）**：新增
> `fin_audit_blueprint_rev1.html`（8 处证词/口径修订后的升级计划）、
> `fin_audit/splitter.py`（O(T log T) 快路径 + 契约参数）、`fin_audit/guards.py`、
> `tests/`（4 文件，**24 passed**）、`04_DELIVERY_HISTORY/PATCH_NOTES_v3.md`。
> **v4 增量（行动清单 03 完成）**：`fin_audit/metrics.py`（双字段 / 三值并列 / SPA 三档 /
> PBO 余数告警 / CPCV）、`tests/test_metrics_alignment.py`（19 条）、
> `03_EXPERIMENTS/f_gate/implementation_alignment.md`（实现差异声明表）、
> `fin_audit_blueprint_rev2.html`（当前状态）、`PATCH_NOTES_v4.md`（含 ⑧ 号账）。
> **`pyproject` 当时升 `0.2.0`**（后续 v5/v6/v7 依次升至 `1.0.0`，见下）。
>
> **v5 增量（行动清单 04 完成 / v0.3.0）**：`fin_audit/prereg.py`（预注册阈值）、
> `fin_audit/panel.py`（多资产不等长面板 + 双口径覆盖率 + append-only kill_ledger）、
> `fin_audit/d_gate.py`（**四冻结值从 `protocol.md` 机器解析的零字面量守卫** + 自动
> exception schema v2）、`03_EXPERIMENTS/panel_fixture/`（合成夹具 5 资产）、
> `tests/test_panel_dgate.py`（12 条）、`fin_audit_blueprint_rev3.html`（当前状态）、
> `PATCH_NOTES_v5.md`。**`pyproject` 已升 `0.3.0`**；
> `rev1`/`rev2` 双快照指纹写死在断言里，均不回改。
> **行动清单 05（真实含退市股行情 / D1 六项）仍 BLOCKED，合成夹具不冒充真数据。**
>
> **v6 增量（行动清单 06 完成 / v0.4.0）**：`fin_audit/aggregate.py`
> （封装 `rliable 1.2.0`：IQM + 分层 Bootstrap CI + Performance Profile；
> **两个 rliable API 的 RNG 行为经机器实测并种子化**）、`fin_audit/ebh.py`
> （纯 e-BH step-up 拒绝集 + 描述性/决策**双通道物理隔离**）、
> `tests/test_aggregate_ebh.py`（16 条，含自相关不可见构造性哨兵）、
> `fin_audit_blueprint_rev4.html`（当前状态）、`PATCH_NOTES_v6.md`。
> **`pyproject` 已升 `0.4.0`** 并声明 `rliable>=1.2`；
> `rev1/rev2/rev3` 三快照指纹写死在断言里，均不回改。
> **05 仍 BLOCKED，07（CLI / 报告）未动。**
>
> **v7 增量（行动清单 07 完成 / v1.0.0 · 工程线收口）**：`fin_audit/cli.py`
> （`fin-audit verify` 一键串行五站）、`fin_audit/report.py`
> （**22 项 SHA-256 账目 + 自检 0 偏差 + 自指边界 + 不含 wall-clock 的确定性报告**）、
> `03_EXPERIMENTS/cli_fixture/`、`tests/test_cli_report.py`（15 条，含构造性篡改检测哨兵）、
> `fin_audit_blueprint_rev5.html`（当前状态）、`PATCH_NOTES_v7.md`。
> **`pyproject` 已升 `1.0.0`** 并注册 `[project.scripts] fin-audit`；
> `rev1`–`rev4` **四快照指纹写死**在断言里，均不回改。
> **R5 撤回「不可篡改审计报告」**：哈希只提供可独立复算的篡改检测，
> 非伪造性归第四站复跑。
> ⚠️ **四个里程碑全部走完，但 F 门 / D 门一扇都没开** —— 工具链完工不是验收完成。

### ① `01_SEALED_PROTOCOL/` — 协议封板线（三条主线之一，已双签闭线）
十几轮「交付 → 复跑 → 回套审计 → 抓到新一类错 → 铸成哨兵 → 冻结」的产物。
- `protocol.md`：四冻结字段 + 注1→注5补3 + 五站读数通道 + 七笔账
- `seal/`：切分器门禁 + CI 变异电池（AST 红线、门禁完整性绊线、刺客金丝雀）
- `smoke/`：两代合成冒烟件（v1 20/20 → v1.1 **21/21**）+ stdout 存档
- `audit/`、`src_axis/`：独立复现脚本与字节层五梯级哈希梯子

**看点**：`S8 哨兵` 如何把一个「被 20/20 绿灯盖住的静默索引错位」铸成永久击杀；七笔账从「没送达」记到「我公布的哈希自己不对」。

### ② `02_COVERAGE_AUDIT/` — 覆盖度审计线（当前 `v1_6.md`，**整份未签字**）
- `coverage_v1_1.md … coverage_v1_6.md`：七轮审查、逐代修订的完整轨迹
- `selfcheck/`：每代的哈希、锚点行号、剥离对拍机器证据
- `source_research/result.md`：最初的调研底稿（此前未单独交付过）

**看点**：`v1_6.md` 第 4 节 H1 —— filtration、塔性、全局停时、e-BH 阈值、Clopper–Pearson 与设计备择值。它**仍不通过**，包里的状态就是真实状态。

### ③ `03_EXPERIMENTS/` — 三项验证实验（本轮新增）
- `h1/`：预注册 → 样本量 → 冻结配置 → Monte Carlo 脚本 → 读数 → 方向判定
- `f_gate/`：与 `purgedcv` / `arch` 的五项数值对拍 + 精确归因
- `d_gate/`：真实行情阻塞证据、FinRL-Meta 一手 README、合成适配冒烟、`exception schema v2` 空模板
- `STEP2_REPORT.md`：一页总报告

### ④ `04_DELIVERY_HISTORY/` — 交付史与账目
`rl_finance_audit_archive.zip`（封板件 0 改动对拍基准，`guards.sealed_hashes_unchanged` 依赖）
+ 七份 `PATCH_NOTES_v*.md` 逐代修订账目。
（另两个非对拍 zip 与 `build_scripts/` 已于 2026-12-05 瘦身删除，原件见 git 历史 commit `bbf310b`。）

---

## 想复跑？最小命令

```bash
cd 01_SEALED_PROTOCOL/seal
python3 d4_crosscheck.py          # 门禁 main 7/7 + tie 6/6 + 夹具全绿
python3 mutation_battery.py       # 3 变异全灭 + 刺客隔离击杀
python3 mutation_battery_v31.py

cd ../smoke
python3 eval_smoke_v11.py         # ALL GREEN (21/21)

cd ../src_axis
python3 hash_ladder.py ../smoke/eval_smoke_v11.py
```

三项实验复跑（`numpy / pandas / scipy / purgedcv==1.0.4 / arch`）：

```bash
cd 03_EXPERIMENTS/h1 && python3 h1_samplesize.py && python3 h1_montecarlo.py
cd ../f_gate && python3 f_gate_compare.py && python3 f_gate_attribution.py
cd ../d_gate && python3 d_gate_adaptation.py     # 注意：合成轴，不是真实行情
```

完整命令与依赖见 `REPRODUCE.md`。

---

## 归属，别算错

**主体工件是对方交付的**：作战图/卡片 A、`d4_crosscheck`、两代 `eval_smoke`、变异电池、哈希梯子、protocol 定稿、七轮审查意见。

**我侧是「第二台机器 + 回套审计者」**：独立复跑、主动抓错（print 证词越权、判定集合被变异缩掉、`pos` 静默错位、stdout 哈希只差一个 numpy 版本、源轴 `T1≡T2` 结案…）、以及本轮三项实验的脚本与读数。

---

## 边界（请连这一段一起给别人看）

- ❌ 没有真实行情、没有训练模型、没有买卖信号、没有 alpha、没有实盘、没有可投稿结论
- ❌ F1–F6 公式未逐符号对一手原文销案 → 所有数字只作**行为/文本证据**，不作公式证据
- ❌ D1 六项未回传 → `exception schema v2` 的**真实** `observed` / `source` /
  `env_commit_hash` 全部留空，不填假值；夹具记录带 `fixture=True` 且 hash 读不到记 `UNKNOWN`
- ⚠️ ⑦ 号账（发布层哈希 `0b5d902c…` ≠ 送达 `ed529148…`）**在案未销**；`v1.3→v1.4` 的 `408=408` 仍仅单方证据
- ⚠️ `coverage_v1_6.md` 的 H1 仍是 **UNCERTAIN / 整份不签字**；打包不是盖章
- ⚠️ **升级计划状态**：计划由 `ROADMAP.md` 承接（原 `fin_audit_blueprint_rev1–rev5.html`
  已于 2026-12-05 瘦身删除，原件见 git 历史 commit `bbf310b`）；
  `tests/test_blueprint_claims.py` 把「计划不许冒充实现」
  与「05 真实 D 门不得冒充完成 / 两扇门一扇都没开」铸成机器断言
- ⚠️ **交付代际**：`04_DELIVERY_HISTORY/` 只保留 `rl_finance_audit_archive.zip` 对拍基准；
  以 `03_EXPERIMENTS/` 的 v2 修后版为准，差异清单见 `04_DELIVERY_HISTORY/PATCH_NOTES_v2.md`

**最难的一步仍没发生**：`单流 stopped e-value 失效 ⇏ 全 H₀ 多流 FDR 超标`。包是给别人复核用的，不是给结论用的。
