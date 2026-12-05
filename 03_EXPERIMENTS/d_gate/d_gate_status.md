# D 门状态 — 真实行情接入（本轮：BLOCKED，如实记档）

> 本件**不是** D 门完成证据。真实行情未接入，`protocol.md` 冻结段的「env 实际取值 vs 冻结值」核对因此**未执行**。
> 未把任何合成轴读数写成真实金融有效性结论。

## 1. 端点实测读数（stdout 逐字口径）

| 端点 | 结果 |
|---|---|
| `pypi.org/simple/` 直连 | HTTP 403 Forbidden |
| `github.com` | 200 OK |
| `raw.githubusercontent.com/.../FinRL-Meta/main/README.md` | TimeoutError |
| `github.com/.../FinRL-Meta/raw/master/README.md` | **200 OK**（一手 README 已存 `finrl_meta_readme_raw.md`） |
| `query1.finance.yahoo.com/v8/finance/chart/AAPL` | HTTP 403 Forbidden |
| `query2.finance.yahoo.com/v10/finance/quoteSummary/*` | HTTP 403 `policy_default_denied` |
| `stooq.com/q/d/l/` | HTTP 403 Forbidden |

`pip` 走内部镜像可装包（`purgedcv==1.0.4`、`arch`、`yfinance 1.8.0` 均 `rc=0`），但**行情 API 本身被策略拒绝**。

## 2. yfinance 实拉（含在世股与退市代码）

```
AAPL   rows=0 empty=True   ← 在世股也拿不到, 且被误报 "possibly delisted; no price data found"
LEH    rows=0 empty=True
SHLDQ  rows=0 empty=True
ENRNQ  rows=0 empty=True
```

**关键**：403 之下连在世股与退市股都区分不了。这不是代码 bug，是数据源不可达。

## 3. 结构性限制：含退市股不是「换个下载器」能解决

FinRL-Meta 一手 README（`finrl_meta_readme_raw.md` L89–L103）的 **Supported Data Sources** 表：

| Data Source | Type | Range and Frequency | Request Limits |
|---|---|---|---|
| Alpaca | US Stocks, ETFs | 2015-now, 1min | Account-specific |
| WRDS | US Securities | 2003-now, 1ms | 5 requests each time |
| YahooFinance | US Securities | Frequency-specific, 1min | 2,000/hour |

- 免费 YahooFinance 提供 OHLCV，**不提供退市状态 / delisting date / 点对点 universe 成分**；退市代码往往直接失效或返回空。
- 「universe 含退市股核查」（D1 六项之一）需要带证券主表与退市事件的数据源：**WRDS/CRSP**（机构订阅）或等价付费库。
- 因此即使网络放开，本沙盒也**无法独立完成 D 门的这一项**。它需要你侧的数据权限，不是协议实现问题。

## 4. 已完成的替代动作（明确标注：合成，不是 D 门）

`d_gate_adaptation.py` / `d_gate_adaptation.txt`：只 import 冻结件 `d4_crosscheck.py`，**未修改它**，在三种合成轴上复跑四字段门禁：

| 轴 | T | 缺口 | 门禁全绿 |
|---|---:|---:|---|
| 均匀轴（对照） | 60 | 0 | ✓ |
| 节假日缺口轴 | 56 | 4 | ✓ |
| 缺口 + 末端截断（退市形态代理） | 51 | 9 | ✓ |

合成层结论：`business_day`（行索引加法）、`closed`、`leak.count=obs`、`embargo.bar_index`（由时间戳反查索引）在**非等距交易日历**下仍自洽，`A4` 不变量恒真。

**三个未覆盖边界（必须等 D1 真数据）**：
1. 多资产**各自不同长度**的序列（退市股提前终止）——`d4` 通用核心假设单一时间轴，per-asset coverage 未建模；这正是 S1 里 `coverage=0.4/0.7` 废弃条目的真实形态。
2. `env` 实际给出的 `eval_time.unit` / `interval` 取值——本件只验「我们冻结的口径自洽」，**不是**「env 观测值与冻结段是否一致」。
3. 真实交易日历（半天 / 临时休市 / 时区）与 universe 退市成分核查。

## 5. exception schema v2 预填模板（不填假值）

```yaml
exception:
  field: eval_time.unit        # 四冻结字段之一
  frozen: business_day
  observed: <D1 回传>          # 待填: env 实际取值
  source: <D1 回传>            # 待填: env 代码行/配置路径
  env_commit_hash: <D1 回传>   # 待填
  disposition: 记例外不改协议 | 升级改协议(走对拍)
```

合成层只能说：**在「env 与冻结段一致」的前提下不触发例外**；一致与否本轮无法裁定，故 `observed` / `source` / `env_commit_hash` 一律留空，不编造。

## 6. 下一步（D1 六项仍是你侧）

`commit hash` / `seed` / `universe 成分（含是否剔除退市股）` / 累积曲线 / `eval_time.unit` / 区间边界 / `leak.count` 口径，加 `source` 字段。回传后按**锚点对照**审（不按复跑审），曲线只当形状参照，论文数字仍标待核。

## 7. 增量（2026-12-05）：真实数据首跑演示完成，BLOCKED 状态部分解封

> **状态变化**：BLOCKED（完全不可达）→ **真实数据首跑已完成（演示级），D 门不销案**。

- **数据源缺口打通**：§1-§3 的结论只对 Yahoo/Stooq 成立。2026-12-05 实测
  akshare（东财源 + 新浪源回退）在**本沙盒网络内可达**，且**已退市股票完整
  历史可查**（300104 乐视网至 2020-07-20、002450 康得新至 2021-05-28，两源
  端点交叉一致）——§3 "免费源无退市股" 的结构性限制被推翻。
- **首跑内容**：`d_gate_realdata_v1.py`——16 只真实 A 股（14 正常 + 2 退市，
  窗口 2018-07~2020-12）× 12 策略参数扫描 → 审计链路（DSR/PBO/studentized
  SPA/N 单调性）全链路跑通。快照 CSV 入仓（混源台账逐股记录）。
- **首跑读数（描述性）**：冠军动量策略年化 SR 2.24 → DSR 校正 12 试验后
  p=0.2073（"显著"消失）；PBO=0.333；studentized SPA consistent 档 p=0.005
  （拒绝"基准不劣于全部模型"）；均值回复策略缺口腿数最高（含退市池暴露
  "专挑崩盘股"效应）；N 单调性 True。
- **仍是演示级，不是销案**：D1 六项回传未做（§5 模板仍留空不编造）；
  §6 的锚点对照流程不变。状态表述从"完全不可达"修正为
  "可达数据源已首跑，D1 六项待正式回传"。
