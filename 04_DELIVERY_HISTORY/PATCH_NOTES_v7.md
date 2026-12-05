# PATCH_NOTES_v7 — 行动清单 07 完成 / 正式升 v1.0.0（2026-12-04）

> 触发：v6（v0.4.0）交付后用户下达「开始」。按蓝图 `rev4` / `rev5` 的行动清单顺序，
> 本轮只做 **07**（一键验收 CLI + 确定性审计报告），**这是四个工程里程碑的最后一项**。
> **05 真实 D 门仍 BLOCKED；F 门 F1–F6 逐符号销案仍按排期；D1 六项待回传。**
> **封板件 17 个 `.py` 仍为 0 字节改动。**

## 1. 落地内容

### `fin_audit/report.py`（282 行）— 确定性审计报告 + SHA-256 账目

- `input_hashes()`：输入契约 4 文件 + `verify_config.json`，**逻辑键不含绝对路径**；
- `artifact_hashes()`：`sealed_root()` 下 17 个 `.py`，键相对封板根；
- `verify_hashes()`：任何人拿报告 + 输入目录都能重算，返回 `HashCheck(ok, checked, mismatches)`；
- `runtime_fingerprint()`：Python / NumPy / Pandas / SciPy / purgedcv / arch / rliable 版本；
- `build_report()` / `render_json()` / `render_markdown()`：产出 `report.json` + `report.md`。

**自指边界**：报告**不记录自身哈希**（与 MANIFEST 同族）；`report.json` / `report.md`
的指纹由外部 MANIFEST / 打包脚本承担。`checked = 5 inputs + 17 artifacts = 22`。

**两个「环境」物理分开**：`runtime_versions` 是运行环境；`env_commit_hash` 是 D1 回传字段，
**只从 `env_manifest.json` 读**，读不到记 `UNKNOWN`，绝不取本机版本控制 HEAD。
夹具里的 `FIXTURE_ONLY_20261204` 在 `provenance.env_commit_hash_is_fixture_marker` 明确标为
**夹具标识而非真实提交哈希**（⑦ 号账同族风险）。

### `fin_audit/cli.py`（265 行）— `fin-audit verify`

`pyproject.toml` 注册 `[project.scripts] fin-audit = "fin_audit.cli:main"`，版本 `0.4.0 → 1.0.0`。

串行五站，全部只裁**内部一致性**：

| 站 | 内容 | 本轮读数 |
|---|---|---|
| `d_gate` | 四冻结字段从 protocol.md 机器解析 + exception schema v2 | 4 项解析、0 例外、1 结构性 notice |
| `d4_sealed` | 门禁 / 两代电池 / 冒烟子进程 + 17 个 `.py` 字节对拍 | rc=[0,0,0]、ALL GREEN、0 改动 |
| `panel_split` | 5 资产覆盖率 + A001 与封板件 13 字段逐元素相等 | 废弃 1、相等 True |
| `statistics` | DSR/SPA/PBO 描述性 + e-BH 决策，**双通道物理隔离** | 12 字段 / k\*=1（阈值 80） |
| `aggregation` | rliable IQM + 分层 CI + Performance Profile | 21 个 tau 点 |

**确定性**：报告不含 wall-clock；`run_id = sha256(config 字节 + 输入指纹)[:16]`；
RNG 全种子化。机验：同 config 两次跑（不同 out 目录）
**`report.json` 与 `report.md` 均逐字节一致**。跨环境因 `runtime_versions` 必然不同，
按注5补3 走第四站行为对拍，不拿全文件哈希跨环境签。

**构造性检测哨兵**：真的往 `returns.csv` 追加一行字节 → `verify_hashes` 从
`ok=True / mismatches=()` 变成
`inputs/returns.csv: accf1e56aafeae05 != a913d7ec57458cf4`。
哈希账目的检测力是**被构造出来的**，不是「读几个夹具恰好一致」推出来的。

### `03_EXPERIMENTS/cli_fixture/`

`verify_config.json`（alpha / reps / seed / t0 / t1 / e / evalues / pbo_s / n_naive /
cscv_rows 全部**预注册**，不从数据反推）+ `README.md`（报告形状参照，
**不预置任何十六进制指纹串**——避免出现「公布哈希对应从未送达的文本」）。

### `tests/test_cli_report.py`（15 条）

入口注册、help 边界、缺 config 响亮失败、五站顺序与全绿、gates 硬钉、
产物零「不可篡改」、合成夹具不冒充真实、双通道分栏、环境指纹不造假、
22 项账目自检、自指边界、篡改检测、run_id 敏感、逐字节确定性、
契约冲突记 EXCEPTION 且不把门改成 OPEN、封板件零改动。

## 2. rev5 三处证词收窄（R5）

蓝图 `rev4` 的目标栏写过「**不可篡改**审计报告」。**本版撤回该措辞**：按 protocol.md
注5补2，存档**防改不防编**；非伪造性是协议属性，由**第四站复跑**承担，不由 SHA-256
单独提供。哈希能做的是**可独立复算的篡改检测**。因此：

1. 里程碑 / 架构描述改为「带 SHA-256 账目、可独立复算的检测层」；
   `report.py` 的 `boundaries` 与 CLI `--help` 也统一改词，**产物零「不可篡改」**；
2. 架构图第 4 层参数从与实际不符的 `--returns/--calendar` 改成
   `--config/--out`，产物从 `JSON/HTML` 改成 `report.json/report.md`；
3. 报告 `gates` 段把 F / D / D1 **硬钉** `NOT_OPEN / BLOCKED / PENDING`，
   **不许被流水线结果改成 OPEN** —— 工具链完工 ≠ 验收完成。

`rev1`–`rev4` 四个快照指纹全部写死在 pytest 断言里，状态段一律不回改。

## 3. 升版四段（一次升版一次重签）

| 阶段 | 读数 |
|---|---|
| **A** | `0.4.0` 下只跑 `test_cli_report.py -k "not entry_point"` → **14 passed**（功能验收） |
| **A′** | `0.4.0` 下跑全量 → **3 failed**：`entry_point 未注册`、旧版本断言、旧「07 未动」断言。**全是预期升版信号，不是缺陷** |
| **B** | `pyproject` 升 `1.0.0` + 注册 `[project.scripts]`；出蓝图 `rev5`；重签 `test_blueprint_claims.py` |
| **C** | 重算 MANIFEST 后全量 `pytest -q` → **全绿**（见交付回复实测数字） |

**重签内容**：版本断言改 `1.0.0`；模块白名单精确闭合为 12 个 `.py`（不许顺手加新文件
冒充完成）；四快照指纹 `425c2345 / 3a5c8e5e / 78bc210f / 02ecf083` 全写死；
`test_05_blocked_and_07_complete` 保留 05 BLOCKED 并确认 07 在位；
新增 `test_two_gates_still_closed_after_v1` 与 `test_untamperable_wording_retracted`。

## 4. 本轮审计 / 环境层（3 次，全部自报）

| # | 事件 | 处置 |
|---|---|---|
| 1 | `report.json` 里 `boundaries[0]` 写「不宣称不可篡改」，导致「产物零该词」扫描假阳性 | 改成「不宣称防篡改保证、不宣称不可伪造」，语义不丢、断言域收窄（与 v0.3.0 `git rev-parse` 字面串同族） |
| 2 | `rliable` 无 `__version__`，环境指纹误报 `UNKNOWN` | `_ver()` 加 `importlib.metadata.version()` 兜底，实测 `1.2.0` |
| 3 | `test_contract_conflict...` 初稿又出现 `assert ... if hasattr(...) else ...` 恒真装饰性断言 | 换成精确的 `set(...) == set(dg.SCHEMA_V2_FIELDS)`（上一轮刚自纠过，本轮主动拦下） |

累计审计/交付/环境层事件 **21 次**（18 + 本轮 3），全部自报、全部修订重跑；
**工件层与封板件未动，未披露数 = 0**。

## 5. 四个里程碑到此走完，但两扇门一扇都没开

| 门 | 状态 | 谁能开 |
|---|---|---|
| F 门：F1–F6 逐符号对一手原文 | ⏳ **NOT_OPEN** | 一手文献（外部世界） |
| D 门：含退市股真实行情 / 行动清单 05 | ⛔ **BLOCKED** | 机构数据权限 / 真实环境 |
| D1 六项回传 | ⏳ **PENDING** | 对方侧回传 |

用户本轮再次送达的 `davidhbailey.com` 主页全文：`Financial mathematics` 段**只列两篇系列
论文标题**，全页（HPC / 实验数学 / BBP / Pi / Blogs / Photos / Resume 诸段）**无
`SR₀` / `PSR` / `V[SR]` / `deflated` 任何公式**。它**仅作作者与系列工作锚点**，
不能充当 F2 公式出处 —— **F 门不因工具链完工而顺手开**。

这正是整条线的收口：**代码可以零 bug 地实现一个错的公式，通道可以零泄漏地输送一份
偏的数据；系统内的哨兵看不见系统外的参照。四个里程碑把每类错都装进了门，
但钥匙挂在外部世界手里。**

## 6. 其余边界

- 🛑 **H1 维持强证伪**（`U=0.0017 ≪ α`），方法创新叙事已收口；`ebh.py` 只是已发表
  e-BH 规则的确定性实现，不宣称 anytime-valid、不处理 filtration。
- ❌ 模型训练 / 交易或模型 API / GPU / 前端 / 真实行情 / 可投稿结论，一个都没有。
- ❌ `01_SEALED_PROTOCOL/` 与 `eval_smoke_v11.py` 一个字节未改。
- ⚠️ ⑦ 号账在案未销；⑧ 号账四条流程约束生效，本包带代际后缀。

## 7. 交付

`FINAL_DELIVERY_v7.zip`（**带代际后缀**，遵 ⑧ 号账；不复用 v6 名）。
交付前独立复算 bytes / 条目数 / testzip / sha256；交付后不请求验收。
