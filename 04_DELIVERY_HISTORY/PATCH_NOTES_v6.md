# PATCH_NOTES_v6 — 行动清单 06 完成 / 正式升 v0.4.0（2026-12-04）

> 触发：v5（v0.3.0）交付后用户下达「进入」。按蓝图 `rev3` / `rev4` 的行动清单顺序，
> 本轮只做 **06**（多种子聚合 + e-BH 决策通道）。
> **05 真实 D 门仍 BLOCKED，07（v1.0.0 CLI / 报告）未动。**
> **封板件 17 个 `.py` 仍为 0 字节改动。**

## 1. 落地内容

### `fin_audit/ebh.py`（120 行）— 纯决策通道

严格按 `k·E_(k)/G ≥ 1/α ⟺ E_(k) ≥ G/(α·k)` 取最大 k 的 step-up 拒绝集。
机器算例（`G=4, α=0.05`）：

| e-values | k\* | 阈值 | 拒绝集 |
|---|---:|---:|---|
| `[100,1,1,1]` | 1 | 80.0 | `(0,)` |
| `[50,45,1,1]` | 2 | 40.0 | `(0,1)` |
| `[1,1,1,1]` | 0 | `inf` | `()` |
| `[20,20,20,20]` | 4 | 20.0 | 全 4 |

`separate_channels()` 把 DSR/PSR/PBO（描述性）与 e-BH（决策）**物理分栏**：
顶层只有两键，字段名强制不相交；`FUSION_KEYS` + `assert_no_fusion()` 拦截
`combined / weighted / dsr_plus_ebh` 一类融合字段。

**边界先于运行声明**：不验证 e-value 合法性、不碰 filtration、不宣称 anytime-valid、
不与描述性读数相加。H1 全 H₀ 实验已强证伪，本模块**不是**那条方法线的成果。

### `fin_audit/aggregate.py`（179 行）— 封装 `rliable 1.2.0`

`(num_runs × num_tasks)` 矩阵 → IQM 点估计 + 分层 Bootstrap CI +
Performance Profile（点估计与 CI）。`AGGREGATE_SEED=20261204` 属工件内预注册期望，
改动走对拍协议。

**两处实测发现，都不是靠读文档猜的：**

1. `get_interval_estimates(..., random_state=RandomState(seed))` 的 **point** 确定，
   但 **CI** 仍受全局 RNG 影响 —— 同 seed 连续两次 `ci_low` 分别为
   `0.4520918839147357` / `0.4487284089313706`。
2. `create_performance_profile(...)` **不暴露 `random_state`**，连续两次调用 CI 不同。

处置：调用块最前、profile 调用前各钉一次 `np.random.seed(seed)` +
`random.seed(seed)`，让两个调用各自从确定状态出发；`rng_policy` 把两条实测写进报告。
`tests/test_aggregate_ebh.py` 对「同 seed 全字段逐位一致 / 不同 seed 确有差异」做断言
—— **种子化不是装饰**。

`arch 9.0.0` 经 rliable 传 `RandomState` 会发 FutureWarning：用
`catch_warnings(record=True)` **局部隔离并登记进 `report.warnings_`**，不静默吞。

**构造性哨兵**：`test_within_curve_autocorrelation_is_invisible` 造两条曲线，
lag1 自相关 `0.896`（AR(0.95)）vs `−0.047`（iid），终端值强制相同；
`curve_to_scalar()` 压缩后两者逐位相等 ⇒ 聚合层确实看不见单条曲线内部时序结构。
「不处理单流自相关」因此是**机器演示**，不是一句免责声明 —— 与 S8 同构。

### `tests/test_aggregate_ebh.py`（16 条）

step-up 阈值算例、任意依赖/置换不变性、输入响亮校验、anytime-valid 不越权、
双通道分栏、融合拦截、IQM 与 rliable 库直接对拍、CI 包住点估计、profile 结构、
**种子确定性**、第三方警告登记、形状契约、自相关不可见哨兵、预注册单一真源、
封板件零改动。

### `pyproject.toml`

`0.3.0 → 0.4.0`，`dependencies += "rliable>=1.2"`。

## 2. 升版四段（一次升版一次重签）

| 阶段 | 读数 |
|---|---|
| **A** | `0.3.0` 下只跑 `test_aggregate_ebh.py` → **16 passed** |
| **A′** | `0.3.0` 下跑全量 → **2 failed**：`aggregate.py 属 v0.4+，不应提前出现` 与 `test_05_blocked... 里同族断言`。**两处都是预期升版信号，不是缺陷** |
| **B** | `pyproject` 升 `0.4.0`；出蓝图 `rev4`；重签 `test_blueprint_claims.py` |
| **C** | 重算 MANIFEST 后全量 `pytest -q` → **全绿**（见交付回复实测数字） |

**重签内容**：版本断言改 `0.4.0`；`aggregate.py` / `ebh.py` 应 EXISTS；
`cli.py` / `report.py` 仍 ABSENT；**rev1 `425c234571c773ac`、rev2 `3a5c8e5e06ca5b02`、
rev3 `78bc210f184962fc` 三快照指纹全部写死**；`test_05_blocked_and_07_not_started`
保留 05 BLOCKED 并新增 07 未动断言；`rev4` 架构图口径更正 —— e-BH 隔离归
`ebh.py` 独立模块，不再写在 `metrics.py` 内（记入 R4）。

## 3. 本轮审计 / 环境层（3 次，全部自报）

| # | 事件 | 处置 |
|---|---|---|
| 1 | 置换不变性测试写成 `ebh_reject([1,1,100,1]).rejected == (0,)`，拿打乱后的**下标**跟原下标比，假阴性 | 改为正确的置换映射检验：`k*` / `sorted_e` 相同、`reject_mask` 按 perm 映射一致、`tuple(perm[i] for i in rp.rejected) == r.rejected` |
| 2 | `aggregate_scores` 同 seed `ci_low/ci_high` 不一致 —— **真实实现缺陷**，不是测试错 | 定位到 `get_interval_estimates` 的 CI 仍吃全局 RNG；整块最前 + profile 前各钉一次全局种子，复验逐位一致 |
| 3 | `test_ebh_does_not_claim_anytime_valid` 断言 `"不相加"`，note 实际写「不与 DSR/PBO 描述性读数相加或混算」 | 断言改成精确串，不放宽 note |

累计审计/交付/环境层事件 **18 次**（15 + 本轮 3），全部自报、全部修订重跑；
**工件层与封板件未动，未披露数 = 0**。

## 4. 明确没做的（边界先于运行声明）

- ⛔ **行动清单 05 BLOCKED**：真实含退市股行情 / D1 六项 / 真实 `env_commit_hash`。
  进入 06 **不等于** D 门已开；合成夹具仍带 `fixture=True`。
- ⏳ **行动清单 07 未动**：`cli.py` / `report.py` 全 ABSENT，v1.0.0 未启动。
- ⛔ **F 门未开**：F1–F6 逐符号对一手原文仍按排期；Bailey 主页全文只列两篇系列论文、
  无 SR₀/PSR 公式，仅作作者与系列工作锚点。
- 🛑 **H1 维持强证伪**：`U=0.0017 ≪ α`，方法创新叙事已收口；`ebh.py` 只是
  已发表规则的确定性实现，不包装成新检验。
- ❌ 模型训练 / 交易或模型 API / GPU / 前端 / 可投稿结论 / 真实行情，一个都没有。
- ❌ `01_SEALED_PROTOCOL/` 与 `eval_smoke_v11.py` 一个字节未改。

## 5. 交付

`FINAL_DELIVERY_v6.zip`（**带代际后缀**，遵 ⑧ 号账四条流程约束；不复用 v5 名）。
交付前独立复算 bytes / 条目数 / testzip / sha256；交付后不请求验收。
