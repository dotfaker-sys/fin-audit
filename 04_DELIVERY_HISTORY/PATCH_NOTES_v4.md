# PATCH_NOTES_v4 — 行动清单 03 完成 / 正式升 v0.2.0（2026-12-04）

> 用户在 `FINAL_DELIVERY_v3.zip` 上完成独立复核（指纹 `5ff18948aa4ae17b`、119 条目、
> `testzip=None`、封板件零改动、splitter 等价性确认），授权推进 03。
> 本轮：03 全部落地 → 全量 `pytest -q` 全绿 → **`pyproject` 0.1.0 → 0.2.0** → 重签 → 重算 MANIFEST。
> **封板件 17 个 `.py` 仍为 0 字节改动。**

## 1. ⑧ 号账结案并入册（上轮承诺兑现）

| 项 | 内容 |
|---|---|
| 编号 / 归属 | ⑧，交付层 / 送达完整性（我方） |
| 事实 | 用户侧落盘 `FINAL_DELIVERY.zip` = `90a96c9c42d828ca`（v2 / 110 条目），而我侧本体 = `5ff18948aa4ae17b`（v3 / 119 条目）；**本体已修订，送达的是上一代副本** |
| 与 ⑦ 的关系 | 同族反向：⑦ 是「公布指纹对应一份从未送达的文本」，⑧ 是「已修订本体没被送达」 |
| **复发认账** | 同类问题在 `coverage_v1_1.md` 那轮**已出现过一次**，当时写了「改用新路径重交避免同名缓存」，但**没铸成流程约束**；v2 / v3 又复用同名，于是复发。按「复跑发现之后要铸」，这次暴露的是反面：**归因了，没铸** |
| 处置 | 改名 `FINAL_DELIVERY_v3.zip` 字节复制交付（保指纹精确命中）；`DELIVERY_NOTE_v3.md` 包外记档；本版把该账**收进包内**并铸成四条硬规则 |

**四条流程约束（自 ⑧ 起执行）**
1. 交付件文件名**必须带代际后缀**，禁止复用历史文件名（`FINAL_DELIVERY.zip` 自此退役为工作区内部名）；
2. 交付前对本体独立复算 `bytes / 条目数 / testzip / sha256`，读数写进交付回复；公布指纹必须等于交付本体；
3. 交付后**不请求验收**，等对方按指纹与条目数独立复核；代际不符如实记档、不自行销案；
4. 每次交付同时核对「本体 / 指纹 / 送达代际」三样，缺一不算送达完成。

本轮执行：包名为 **`FINAL_DELIVERY_v4.zip`**（不复用 v3 名），`DELIVERY_NOTE_v3.md` 收入
`04_DELIVERY_HISTORY/` 作历史快照。该包外说明当时未进 v3 包，原因是重打包会改变容器字节
从而制造 ⑦ 号账同型复发——**代价如实记档**：v3 包内 `PATCH_NOTES_v3.md` 记的是
「审计/环境层 6 次」，不含 ⑧；由本文件补齐。

## 2. 行动清单 03 落地

### `fin_audit/metrics.py`（273 行，只读适配层）

| 项 | 实现 |
|---|---|
| F-C 双字段 | `DSRReport.psr`（置信度，对齐 purgedcv）+ `.dsr_p_value`（p 值，对齐封板件）；`__post_init__` 硬断言 `psr + dsr_p_value == 1 ± 1e-12` |
| F-D 三值并列 | `n_naive` / `n_effective`（`purgedcv.effective_n_trials`）/ `cscv_rows` + 可比性脚注；**不用单值覆盖 S1 注册双视图** |
| ddof | `DdofReport(sharpe=1, moments=0, var_sharpe=1, consistent=False)` 显式声明**不静默统一**；`psr_moment_sensitivity()` 给 ddof=1 灵敏度诊断，明确「不替换封板读数」 |
| SPA 三口径 | `SPAReport(lower, consistent, upper)` 完整暴露；符号转换 `losses = -returns.T`；基准列从 `models` 剔除，避开零方差 studentize 警告；`reps/bootstrap/studentize` 全显式 |
| CSCV / PBO | `PBOReport` 输出 `pbo / logits / n_combos / slope`，**`T % S != 0` 触发 RuntimeWarning** 并报丢弃 bar 数；`sealed_pbo` 并列保留不替换 |
| CPCV | `cpcv_folds()` 封装 `CombinatorialPurgedCV`，硬断言折数 `= comb(n_splits, n_test_groups)` |
| N 方向 | `n_monotonicity()` 机器验证 `N↑ → SR₀↑ → PSR↓`（高估 N 更保守） |

**封板件只读契约**：`importlib` 只导入 `eval_smoke_v11.py` 的纯函数，**不调用** `check()/s1()..s8()`；
测试断言模块级 `RESULTS == []`。`guards.sealed_hashes_unchanged()` → `True` / 差异 `[]`。

### 实现口径差异声明表

`03_EXPERIMENTS/f_gate/implementation_alignment.md`，据实对拍读数（seed=20261204, shape=(10,240)）：

```
null     sealed PSR=0.401761 | purgedcv DSR(n=10)=0.403736  ← 差约 0.002，不相等
positive sealed PSR=0.994040 | purgedcv DSR(n=10)=0.994243
PBO      T=240,S=4 → 两实现 0.3333 / 0.0000 相等（离散支撑与阳性饱和巧合，等同≠验真）
         T=243,S=4 → remainder=3，告警触发，丢弃末尾 3 bar
SPA      pvalues{lower, consistent, upper} ∈ [0,1]；只断言 keys 与值域，不把观测排序升格为普遍命题
```

**边界**：`sealed PSR` 与 `purgedcv.deflated_sharpe_ratio` 差约 0.002，源于 SR\* 构造不同
（封板 `sr0(srs,N)` 的 Euler 加权式 vs purgedcv 独立 trial 最大 z 基准）。
本表**只声明差异、不裁定谁对**；裁定权归 F1–F6 一手原文逐符号销案，**仍按排期、不提前开门**。

### `tests/test_metrics_alignment.py`（19 条）

psr+dsr_p 恒等式（N=1/2/5/10/20）、互补量正名、与 purgedcv 不强行相等、
三值并列与脚注、N 单调性（含 purgedcv 同向验证）、ddof 显式声明、SPA 三档、
SPA 直调 arch keys、CSCV 无余数静默 / 有余数响亮、相等不冒充验真、CPCV comb 折数、
S8 哨兵回归、封板模块只读、差异表不冒充公式销案。

## 3. 升版重签（**一次升版一次重签**）

按用户节奏「跑通全量 pytest -q 后再升 0.2.0」，但旧蓝图断言写死 `0.1.0 / metrics.py ABSENT`，
03 落地后必然红。因此分三阶段，如实报：

| 阶段 | 动作 | 读数 |
|---|---|---|
| **A** | 0.1.0 下只跑新门禁 | `tests/test_metrics_alignment.py` **19 passed** |
| **A′** | 0.1.0 下跑全量 | **1 failed**：`test_version_still_010...` — `metrics.py 不应在 0.1.0 出现`。**这是预期的升版信号，不是缺陷**，如实记档 |
| **B** | 升 `pyproject` → `0.2.0`；重签 `test_blueprint_claims.py`；出蓝图 `rev2` | — |
| **C** | 重算 MANIFEST 后全量 `pytest -q` | **全绿**（见 §5） |

**重签内容**：
- `test_version_is_020_and_only_03_modules_present`：`splitter/guards/metrics` 应 EXISTS，
  `panel/d_gate/aggregate/ebh/cli/report` 仍 ABSENT；
- `test_o_tlogt_lives_in_adapter_not_in_sealed`：封板件仍 4 处 `.index`，加速只在适配层；
  rev1 保留「当前 0.1.0 未实现」历史标注，rev2 标「v0.2.0 已落地」；
- `test_manifest_internal_consistency`：改校验 MANIFEST **表格行数 == 声明条目数**；
  zip 等式改由打包脚本终检承担（避免 pytest 自指失败）；
- `test_rev1_is_immutable_snapshot_and_rev2_is_current`：rev1 指纹写死
  `425c234571c773ac`，任何回改当场红。

**蓝图 rev2**（`fin_audit_blueprint_rev2.html`，rev1 不回改）：
hero 的 `O(T log T)` 改「v0.2.0 已落地（splitter.py）」、读数钉住「v2 包」时点；
里程碑表 v0.2.0 标 ✅；状态段改「0.2.0 / 01–03 完成 / 04 以后未动」；修订记录追加 R2 行。

> **一处自纠**：重签初稿里写过 `assert ... or True` 的恒真装饰性断言，
> 当场改为 rev1 的 SHA 指纹校验。按「主张域 > 金丝雀域」家族，不留假哨兵。

## 4. 审计 / 环境层记账

| # | 缺口 | 处置 |
|---|---|---|
| 1 | `SPA` 首次调用把 `(benchmark, models)` 顺序传反 → `ValueError: benchmark must be a 1-d array` | 先签名探明再写；`losses=-returns.T`，基准 1d、模型 T×(J−1) |
| 2 | 把基准列留在 `models` 里 → arch 报零方差 studentize 警告 | `np.delete(losses, benchmark_index, axis=1)` |
| 3 | `effective_n_trials(method='iid'/'identity')` 不存在 | 只支持 `autocorr`；`_effective_n()` 捕获异常返回 `None`，**不编数** |
| 4 | ddof 测试断言 `"不静默统一"` 但 note 写的是「不改写」 | 补 note 关键词（新文件内），重跑 |
| 5 | 阶段 A′ 全量红（旧版本断言） | 属预期升版信号，走 B/C 重签，不静默改旧断言掩盖 |

加上 v3 的 6 次与 ⑧，**累计 12 次**审计/交付/环境层事件，全部自报、全部修订重跑；
**工件层与封板件未动，未披露数 = 0**。

## 5. 终态门禁读数

```
$ cd FINAL_DELIVERY && python3 -m pytest -q
...........................................    [100%]   （见交付回复实测数字）
pyproject version            = 0.2.0
sealed_hashes_unchanged()    = True / 差异 []
封板件 17 个 .py             = 0 字节改动
F1–F6                        = 仍按排期，未逐符号销案
H1                           = UNCERTAIN / 整份 coverage 暂不签字
```

## 6. 明确没做的

- ❌ **行动清单 04 以后未动**：`panel.py` / `d_gate.py` / `aggregate.py` / `ebh.py` / `cli.py` / `report.py` 全 ABSENT；
- ❌ F 门一手原文逐符号销案、D 门真实行情（含退市股）、模型训练、API、GPU、前端、可投稿结论；
- ❌ 用 `effective_n_trials` 覆盖注册口径，或宣称 purgedcv/arch 与封板件数值等价；
- ❌ 改 `eval_smoke_v11.py` 或任何 `01_SEALED_PROTOCOL/` 文件一个字节。

**下一阶段**：用户复核本包通过 → 签入 v0.2.0 → 进 v0.3.0（多资产面板与离线 D 门）。
