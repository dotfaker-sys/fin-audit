# panel_fixture — v0.3.0 合成面板夹具（**不是真实行情**）

本目录全部数据由 `build_fixture.py` 以 `MASTER=20261204` 确定性生成，**合成数据**。
用途只有一个：证明 `fin_audit/panel.py`（多资产不等长面板）与 `fin_audit/d_gate.py`
（离线数据契约 + 自动 exception schema v2）的**结构可跑**。

**不冒充真实行情，不代表 D 门已开。** 行动清单 05（真实含退市股离线样本 + D1 六项）
在本环境 **BLOCKED**：免费 Yahoo / Stooq 返回 403，且免费接口不提供退市状态与点对点
成分股；带 `delisting_date` 的 universe 需要 WRDS/CRSP 一类机构库或已授权的离线数据集。
所有记录带 `fixture=True`，`source` 指向本目录；`FIXTURE_ONLY_20261204` 是**夹具标识**，
不是任何真实环境的提交哈希。

## 文件

| 文件 | 内容 |
|---|---|
| `trading_calendar.csv` | 60 个 business day（2024-01-01 起），`date` 列 |
| `asset_meta.csv` | 5 个资产：`listed_date` / `delisted_date` / `is_delisted` / `note` |
| `returns.csv` | 长表 `asset_id, bar_index, pred_time, eval_time, ret`，共 172 行 |
| `env_manifest.json` | 干净契约：四字段声明值**由 `load_frozen_fields()` 从 protocol.md 解析**，不硬编码 |
| `env_manifest_conflict.json` | 把 `sorted(frozen)[0]` 的声明值改为 `<值>_conflict`，制造口径冲突 |
| `env_manifest_nohash.json` | 冲突版 + 移除 `env_commit_hash`，测 `UNKNOWN` 阻塞路径 |
| `build_fixture.py` | 可复算生成脚本（不写任何冻结取值常量） |

## 五类构造性资产（一致性覆盖必须构造，不能观察）

| asset_id | 物理形态 | expected | observed | coverage_window | coverage_global | 判定 |
|---|---|---:|---:|---:|---:|---|
| `A001_FULL` | 全期 | 60 | 60 | 1.000 | 1.000 | active |
| `A002_DELISTED` | 合法退市（第 21 根 bar 终止） | 21 | 21 | **1.000** | **0.350** | active |
| `A003_LATE` | 晚上市（第 21 根 bar 起） | 40 | 40 | **1.000** | 0.667 | active |
| `A004_GAPPY` | 数据缺口（仅 20 根） | 60 | 20 | 0.333 | 0.333 | **discarded → kill_ledger** |
| `A005_UNLABEL` | 末观测早于日历末端但未标注退市 | 60 | 31 | 0.517 | 0.517 | active + notice |

`A002` / `A003` 是**构造性区分器**：若误用 `coverage_global` 作废弃判据，`A002`
（0.350 < 0.5）会被错误废弃 —— 这与 S8 哨兵同构，用夹具让错误实现变响，而不是靠
「读几个夹具恰好一致」来推断语义正确。

`A005` 只产生 `SUSPECTED_UNLABELED_DELISTING` 的 `ContractNotice`：**不自动改元数据**，
也**不塞进 exception schema v2**（`field` 只能取四冻结字段之一）。

## 三样东西明确没做

- ❌ 真实行情、真实退市股、D1 六项回传、exception schema v2 的**真实** env 观测值；
- ❌ F1–F6 逐符号对一手原文销案（仍按排期）；
- ❌ 任何模型训练、交易 API、GPU、前端。

`A001_FULL` 在 `t0=20, t1=30, e=2` 上与封板件 `d4_crosscheck.purge_audit` 的 13 个字段
逐元素相等；该相等**只在此严格对齐夹具成立**，不是公式保真度证据。
