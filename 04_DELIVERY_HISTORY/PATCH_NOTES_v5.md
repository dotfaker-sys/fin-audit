# PATCH_NOTES_v5 — 行动清单 04 完成 / 正式升 v0.3.0（2026-12-04）

> 触发：v0.2.0 签收收口后，用户下达「开始」。按蓝图 rev2 的行动清单顺序，
> 本轮只做 **04**（多资产面板 + 离线数据契约 + 自动 exception schema v2）。
> **05（真实含退市股离线样本 + D1 六项）BLOCKED，06 以后未动。**
> **封板件 17 个 `.py` 仍为 0 字节改动。**

## 1. 落地内容

### `fin_audit/prereg.py`（预注册期望，双轨中的期望轨）

`MIN_ASSET_COVERAGE=0.5`、`COVERAGE_BASIS='declared_window'`、`NONALIGNED='error'`、
必需列 / 必需文件、`UNKNOWN` 令牌、`DISPOSITION_DEFAULT`。
写明「期望库」一词已收回；**本文件不复制 protocol.md 的四冻结字段值**。

### `fin_audit/panel.py`（280 行）

- 单轴 `(pred, evl)` → 按 `asset_id` 分组的不等长面板；
- `coverage_window`（资产声明活跃窗口为分母）与 `coverage_global`（全局日历为分母）**并列报出**；
- 判定只按 `declared_window`；`KillLedger` 运行期 append-only（重复 id 抛错、`rows()` 返回只读副本）；
- `EXCESS_BARS` / `SUSPECTED_UNLABELED_DELISTING` / `INCONSISTENT_DELISTING_FLAG`
  只发 `Notice`，**不自动改元数据、不塞进 schema v2**；
- 切分走 `splitter.purge_split()` 不重写公式；`compare_with_sealed()` 只在严格对齐轴上
  逐元素对拍 13 字段，注明「相等不推广为公式验真」。

### `fin_audit/d_gate.py`（199 行）

- **`load_frozen_fields()` 从 `01_SEALED_PROTOCOL/protocol.md` 的「## 0. splitter 冻结段」
  代码块机器解析四字段** —— 校验器源码**零冻结取值常量**。这是注4b「哨兵自己必须是结构」在
  v0.3.0 的落地：抄成常量就会退化成「守卫必须与工件字面量同步」的定义性弱点。
  解析不到结构或字段数 ≠4 一律抛错，不 fallback。
- `validate_protocol_contract()` 逐项比对解析值与 `env_manifest.declared_fields`；
  冲突产出 `ExceptionRecord`（schema v2 六字段 + `fixture` / `reason`），`strict=True` 抛
  `ProtocolContractError` 并携带完整 report —— 「自动拦截」与「自动生成记录」同时成立。
- `env_commit_hash` 只从 manifest 读；读不到记 `UNKNOWN` + **阻塞性 notice**。
  **源码不含任何版本控制命令**，不拿本机仓库哈希冒充环境指纹（⑦ 号账同族风险）。
- `field` 只取四冻结字段之一；日历含周末 / hash 缺失 / 疑似退市未标注一律走 `ContractNotice`，
  避免扩展 schema 造成字段越权。
- 必需列契约复用 `Panel.from_dir()` 单一真源，不重写一遍清单。

### 合成夹具 `03_EXPERIMENTS/panel_fixture/`

`build_fixture.py` 确定性生成（`MASTER=20261204`）：60 交易日、5 资产、172 行 returns；
声明字段值**由 `load_frozen_fields()` 解析生成**，脚本内不写冻结取值常量。
三份 env manifest：clean / conflict（`<值>_conflict`）/ nohash。

| asset_id | 物理形态 | expected | observed | window | global | 判定 |
|---|---|---:|---:|---:|---:|---|
| A001_FULL | 全期 | 60 | 60 | 1.000 | 1.000 | active |
| A002_DELISTED | 合法退市 | 21 | 21 | **1.000** | **0.350** | active |
| A003_LATE | 晚上市 | 40 | 40 | **1.000** | 0.667 | active |
| A004_GAPPY | 数据缺口 | 60 | 20 | 0.333 | 0.333 | **discarded → ledger** |
| A005_UNLABEL | 未标注退市 | 60 | 31 | 0.517 | 0.517 | active + notice |

**A002 是构造性区分器**：误用 `coverage_global` 会把合法退市资产废弃（0.350 < 0.5）。
这与 S8 同构 —— 让错误实现在夹具上变响，而不是靠「读几个夹具恰好一致」推断语义正确。

### `tests/test_panel_dgate.py`（12 条）

双口径覆盖率、废弃与 ledger、append-only、未标注退市只发 notice、与封板件 13 字段对拍、
必需列/文件响亮失败、**零字面量守卫**（注入改值 protocol 文本后判定必须翻转）、
clean 契约通过、conflict 产出 schema v2 六字段、nohash `UNKNOWN` 阻塞、
合成夹具不冒充真实、封板件零改动。

## 2. 升版三段（一次升版一次重签）

| 阶段 | 读数 |
|---|---|
| **A** | `0.2.0` 下只跑 `test_panel_dgate.py` → **12 passed** |
| **A′** | `0.2.0` 下跑全量 → **1 failed**：`panel.py 属 v0.3+，不应提前出现`。**预期的升版信号，不是缺陷** |
| **B** | `pyproject` `0.2.0 → 0.3.0`；出蓝图 `rev3`；重签 `test_blueprint_claims.py` |
| **C** | 重算 MANIFEST 后全量 `pytest -q` → **全绿**（见交付回复实测数字） |

**重签内容**：版本断言改 `0.3.0`；`splitter/guards/metrics/prereg/panel/d_gate` 应 EXISTS；
`aggregate/ebh/cli/report` 仍 ABSENT；**rev1 (`425c234571c773ac`) 与 rev2 (`3a5c8e5e06ca5b02`)
双快照指纹写死**；新增 `test_action_05_blocked_not_dressed_as_done` 防止合成夹具冒充真实 D 门。

## 3. 零字面量守卫的机器证据

```
load_frozen_fields()            = {eval_time.unit: business_day, interval: closed,
                                   leak.count: obs, embargo.unit: bar_index}
d_gate.py 源码含 "closed"/"business_day"/"bar_index"/"obs" 常量 = 全 False
d_gate.py 源码含 "rev-parse"/"subprocess"                  = 全 False
注入把 protocol 的 interval 改成 half_open 后：
  同一 clean manifest 产生例外 = ['interval']        ← 判定来自工件, 不来自代码常量
env_manifest_nohash.json → env_commit_hash = UNKNOWN + ENV_HASH_UNAVAILABLE(blocking)
A001_FULL 与封板件 13 字段逐元素相等 = True
```

## 4. 本轮审计 / 环境层（如实自报）

| # | 事件 | 处置 |
|---|---|---|
| 1 | 初稿 `test_conflict_generates_schema_v2_records` 写了 `... if hasattr(...) else True` 恒真装饰性断言 | 换成真实的 `FIXTURE_ONLY_20261204` 读数断言（上一轮刚自纠过同一家族，不复发） |
| 2 | `d_gate.py` docstring 里出现 `git rev-parse` 字面串，导致「源码不含版本控制命令」扫描假阳性 | 改成「本机版本控制命令取 HEAD」，保留语义、去掉字面串（引用并否定不算主张，但断言域收窄更省事） |
| 3 | 阶段 A′ 全量红（旧版本断言） | 预期升版信号，走 B/C 重签，不静默改旧断言掩盖 |

累计审计/交付/环境层事件 **15 次**（v3 六次 + v4 五次 + ⑧ + 本轮三次），全部自报、
全部修订重跑；**工件层与封板件未动，未披露数 = 0**。

## 5. 明确没做的（边界先于运行声明）

- ❌ **行动清单 05：真实含退市股离线样本 / D1 六项 / 真实 exception schema v2 观测值**。
  免费 Yahoo / Stooq 403、无机构数据权限；`env_commit_hash` 仍是夹具标识，D1 字段不填假值。
- ❌ **行动清单 06 / 07 未动**：`aggregate.py` / `ebh.py` / `cli.py` / `report.py` 全 ABSENT。
- ❌ F 门：F1–F6 逐符号对一手原文销案仍按排期（本轮零涉及公式）。
- ❌ 任何模型训练、交易/模型 API、GPU、前端、可投稿结论。
- ❌ 改 `eval_smoke_v11.py` 或任何 `01_SEALED_PROTOCOL/` 文件一个字节。

**契约校验只裁内部一致性；符合性（数据对现实）归 D 门 05，本版未开。**
用户这轮送达的 Bailey 主页全文只列两篇系列论文、全页无 SR₀/PSR 公式，
再次确认它仅作作者与系列工作锚点，F2 不因摸过钥匙提前开门。

## 6. 交付

`FINAL_DELIVERY_v5.zip`（**带代际后缀**，遵 ⑧ 号账四条流程约束；不复用 v4 名）。
交付前独立复算 bytes / 条目数 / testzip / sha256；交付后不请求验收。
