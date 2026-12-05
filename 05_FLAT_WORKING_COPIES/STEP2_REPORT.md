# 第二步执行报告 — 封板复现 + 三项新实验

日期 2026-12-04｜工作目录 `/data/workspace`｜所有读数均为本机 stdout 逐字存档

## 0. 第一步：封板脚本本地复现（全绿）

`unzip rl_finance_audit_archive.zip` → 22 文件；`numpy 2.5.5 / pandas 2.3.3 / python 3.12.12`。

| 命令 | 结果 |
|---|---|
| `seal/d4_crosscheck.py` | 门禁 main 7/7 + tie 6/6 + 夹具全绿 |
| `seal/mutation_battery.py` | 3 运行时变异全灭 + share-pred 三段 + 刺客隔离击杀 |
| `seal/mutation_battery_v31.py` | 同上，逐字一致 |
| `smoke/eval_smoke_v11.py` | **ALL GREEN (21/21)** |
| `src_axis/hash_ladder.py ../smoke/eval_smoke_v11.py` | `R0 ed529148e942ec12` / `R4 df3805dc2ad18177` |

两处如实项：`unzip` 报 22 条 `cannot set modif./access times`（沙盒权限，`rc=0`，文件内容未受影响）；`eval_smoke_v11.py` ledger 头印 `numpy 2.5.5`，与归档时 1.26.1 的差异按注5补3 归**环境指纹层**，不归字节层。

## 1. 实验一：H1 全 H₀ 多流 Monte Carlo → **停止创新叙事**

预注册顺序严格：`h1_prereg.md`（写死参数）→ `h1_samplesize.py`（算 N）→ `h1_config.json`（冻结）→ `h1_montecarlo.py`（只读配置）。

```
α=0.05  Δ_min=0.03  η=0.02  δ=0.05  1−β=0.90
p_0=0.08  p_design=0.10
N*=2153  k_min=198  power(p_design)=0.900642  power(p_0)=0.024117
```

- **实验 A（机制）**：`E[M_τ]=1.0898234` vs 解析 `1+c/4=1.0915064`；`E[X|Z=±1]≈±c`；`|X|≤1`；乘数 ≥0.5。单流 stopped e-value 失效**机器复现**。
- **实验 B（V2 唯一主检验）**：`k=0/2153`，`FDR̂=0`，双侧 95% CP `[0.000000, 0.001712]` ⇒ **证伪超标**（`U≪α`，强证伪非功效不足）。
- **对照 C（确定性停时）**：同样 `k=0`，两组分开报告未混算。

**方向判定**（预注册第 7 节）：`L=0` 远未达 `p_0=0.08`，且 V3（金融字段→信息集映射）未完成 ⇒

> **停止创新叙事。项目定位维持「金融回测统计有效性评估工具 / 现成方法的严格适配层」，不宣称方法创新。**

`coverage_v1_6.md` 的 H1 状态维持 UNCERTAIN，但「用 H1 支撑方法论文」的路径本轮起不推进。

**一处必须入档的设计观察**（`h1_findings.md`）：实验 B 在 2153 次里**一次都没触发 e-BH 拒绝**（最小阈值 `1/α=20`，单流 `M_τ≈1.09`）。所以这轮实际检验的是「财富能否达到 e-BH 阈值」，而非「停止规则是否破坏 FDR」。按预注册纪律**不改判据、不重跑、不换配置**，记为下一版实验设计待处理项。

## 2. 实验二：F 门公式对拍 → **不销 F1–F6，新增 F2 首要项**

真装成功：`purgedcv 1.0.4` / `arch 9.0.0`（`install_rc=0`）。同一批确定性数据 `seed=20261204, shape=(10,240)`。

| 对拍 | 读数 | 判定 |
|---|---|---|
| **F-A 切分器** | d4 `kfE=41` vs `PurgedKFold` `train=44`；对称差 `[34,35,36]` | 口径差异**已归因**：`34`=共享端点（closed 判交叠 / 半开不判）；`35,36`=d4 按 `last_idx=34` 的 `(34,36]` embargo；purgedcv `audit_splitter` 显示 `rows_removed_by_embargo=0` |
| **F-B PBO** | 两边 `0.000000` | **相等 ≠ 验真**：阳性夹具饱和巧合，归 F3 待核 |
| **F-C DSR** | `smoke.dsr_p=0.000055` vs `purgedcv=0.999948` | **互补量**：`smoke = 1−PSR`，包返回 `PSR`。不是实现写错，但论文里混用会报反的数 ⇒ **F2 首要项** |
| **F-C 单调性** | `DSR(12)=0.999846 < DSR(10)=0.999948` | **第二轮 N 方向纠正实证**：高估 N ⇒ 更保守（包文档亦明写） |
| **F-D N 口径** | `dsr_N=12`、`cscv_rows=10`、`effective_n_trials=10` | **`dsr_N` 相对两者均高估**；后果是 DSR 更保守/功效损失，不是「偏乐观」 |
| **F-E SPA** | smoke `p=0.6575`；`arch.SPA` `consistent=0.5525` | 输入（losses vs 收益差分）、重中心化、studentize、bootstrap 块长与随机流全不同 ⇒ **不可直接比**；只确认两条路径都跑通 |

结论：数值不等一律归「口径待核」，**不写成「实现写错」，也不写成「实现已验真」**。F1–F6 逐符号销案仍等一手原文。

## 3. 实验三：D 门真实行情 → **BLOCKED（如实，不冒充跑过）**

- `Yahoo query1/query2` 全 403 `policy_default_denied`；`stooq` 403；`raw.githubusercontent` 超时；只有 `github.com` 与 pypi 镜像可用。
- `yfinance 1.8.0` 装上了，但 `AAPL`（在世股）也 `rows=0`，且被误报 `"possibly delisted; no price data found"`；`LEH/SHLDQ/ENRNQ` 同样空 ⇒ 连在世/退市都区分不了。
- FinRL-Meta **一手 README 数据源表**（`finrl_meta_readme_raw.md` L89–L103）：Alpaca / WRDS / YahooFinance。免费 Yahoo 不提供退市状态与点对点 universe 成分；「含退市股」需 WRDS/CRSP 一类机构库 ⇒ **结构性限制，不是代码问题**。

**替代动作（明确标注合成、非 D 门）**：`d_gate_adaptation.py` 只 import 冻结件、未修改，在均匀轴 / 节假日缺口轴 / 缺口+末端截断轴三轴上复跑，四字段门禁**全绿**，`A4` 不变量恒真。三个未覆盖边界与 `exception schema v2` 预填模板（字段留空待 D1，不填假值）见 `d_gate_status.md`。

**D 门未开**。`observed` / `source` / `env_commit_hash` 一律留空 —— 这一步只有你侧的 D1 六项回传能填。

## 4. 审计层崩溃记账（如实）

F 门归因脚本首跑崩 3 次：① 多余右括号 `SyntaxError`；② `from scipy.stats import NormalDist` 错误导入；③ `probabilistic_sharpe_ratio` 真实参数名是 `benchmark_skill` 不是 `sr_star`。**全部为审计层、逐次修订重跑、工件层未动、未披露数 = 0**。按已立规则：工件层崩溃阻塞签名，审计层崩溃只阻塞审计交付且必须入档。

## 5. 关于「计算机 + 统计学」的定性

确认，且这轮给了它新的实证：

- **计算机（形式化验证）**：AST 红线、源码级变异电池、门禁完整性绊线、构造性哨兵、确定性种子、SHA 账目；本轮新增「包 API 真实签名探测 → 对拍脚本」，仍是程序分析而非业务代码。
- **统计学（序贯推断 / 多重检验 / 实验设计）**：filtration 与塔性、非负超鞅与 Ville、e-BH 任意依赖 FDR、Clopper–Pearson 与功效规划、`p_0` vs `p_design`、RC/SPA stationary bootstrap、DSR/PBO 选择偏差。本轮 `power(p_0)=0.024` 是这条线最干净的一次自我验证。
- **金融**：只提供时间结构与数据语义（`pred_time`/`eval_time`、purge/embargo、幸存者偏差）。**F 门与 D 门正是「参照层」动作**：F 裁「工件对原文」，D 裁「universe 对现实」——两台机器互证不了，只有外部世界能回答。D 门阻塞恰恰再次说明这一点。

## 6. 停止规则执行结果

| 规则 | 本轮 |
|---|---|
| ① 现有方法已完整覆盖 → 不重复开发 | **触发**：H1 未发现可证伪 GAP，停止创新叙事 |
| ② 只剩接口整合/工程封装 → 定位评估工具，不宣称方法创新 | **触发**：项目定位照此维持 |
| ③ 只有明确缺口 + 可证伪假设才进下一阶段 | **未触发** |

未训练模型、未接交易/行情 API（仅探测被拒）、未购买 GPU、未搭前端、未修改冻结的 `protocol.md`、未把合成读数写成真实金融有效性结论。
