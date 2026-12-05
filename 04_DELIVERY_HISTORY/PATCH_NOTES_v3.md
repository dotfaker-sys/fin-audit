# PATCH_NOTES_v3 — 蓝图 rev1 修订 + 行动清单 01/02 开工（2026-12-04）

> 用户交付《fin_audit 从 0.1.0 到 1.0.0 的完整工程演进蓝图》HTML（561 行）。
> 按「审计发现也是命题，先跑再签」：先机器对表 → 抓 8 处证词/口径问题 → 修订 HTML →
> 按修订稿从行动清单 **01、02** 开工 → `pytest -q` 全绿。**03 以后未动，版本仍 0.1.0。**

## 1. 蓝图 rev1（8 处修订，11 个替换点）

| 项 | 原稿问题 | 处置 |
|---|---|---|
| ① | hero `109 / 109` 读数错，且把静态哈希与跨 CWD 复跑压成一个分数 | `109 + 1 = 110 条目`；`3 CWD × 5 脚本 = 15 次`复跑单列 |
| ② | `O(T log T)` 放在 hero 会被读成已交付 | 标注「v0.2.0 目标；当前 0.1.0 未实现（封板件仍有 4 处 .index）」 |
| ③ | 「metrics.py 与 F1–F6 逐符号销案」越权：对齐开源实现 ≠ 逐符号对一手原文 | 改「实现口径对齐（F 门不提前开）」；产出**实现差异声明表**，F 门维持按排期独立触发 |
| ④ | `effective_n_trials` 单值替换会抹掉 S1 双视图与可比性脚注 | `n_naive / n_effective / cscv_rows` 三值并列 + 脚注；DSRReport 加 `cscv_rows` |
| ⑤ | 行动清单 01「包根 pytest 全绿」按现状会炸 | 补 `guards.py` 以 `cwd=seal` **子进程**调用，明确「不得原地 import」 |
| ⑥ | 覆盖率阈值「如 0.5」散落在实现里 | 预注册阈值（初值 0.5、改动走对拍）；ledger 运行期 append-only |
| ⑦ | `git rev-parse HEAD` 冒充 `env_commit_hash` | D1 字段留空 / `UNKNOWN` 触发例外，不填假值、指纹必须来自交付本体 |
| ⑧ | 架构图 `confseq` 易被读成 filtration 安全性已解决 | 改「e-BH 决策通道」，与 H1 强证伪后的口径一致 |

原 HTML `sha256[:16]=805cb1f1c240f1cc` → 修订稿 `425c234571c773ac`（`fin_audit_blueprint_rev1.html`，577 行）。
末尾新增「修订记录 rev1」小节，逐项列原表述问题与处置。

> **一处测试自身的教训**：最初 3 条蓝图断言把末尾「修订记录」里**引用并否定的旧表述**也算进主张域，
> 造成假阳性（`'109 / 109' is contained here`）。修法 = 断言域只取正文 `_body()`。
> 这正是整条线反复立的「引用并否定不算主张」，这轮照到了测试自己。

## 2. 行动清单 01（已落地）

| 新增 | 作用 |
|---|---|
| `fin_audit/guards.py` | 封板件一律 `cwd=其所在目录` 子进程调用；`sealed_hashes_unchanged()` 与历史 zip 对拍 |
| `tests/conftest.py` | 任意 CWD 锚定包根；`d4_module` fixture（仅 import 无 CWD 依赖的 d4_crosscheck） |
| `tests/test_sealed_artifacts.py` | 主入口 13 PASS、电池 v3/v3.1、冒烟 21/21、hash_ladder R4、封板件 0 改动、三个历史 zip 独立可开、**3 CWD × 5 脚本逐字节一致**、第三方依赖显式预检 |
| `tests/test_blueprint_claims.py` | 把 8 处修订铸成机器断言：版本仍 0.1.0、计划模块 ABSENT、封板 4 处 `.index`、MANIFEST 等式、F 门不提前开、D1 不填假值、子进程例外、阈值/e-BH 措辞 |
| `pyproject.toml` | 补 `[tool.pytest.ini_options]`（`testpaths/pythonpath/addopts`），**version 不动** |

## 3. 行动清单 02（已落地）

`fin_audit/splitter.py`（157 行，只读适配层，封板件零改动）：

- `np.searchsorted` + `np.maximum.accumulate` 前缀最大值 ⇒ **O(T log T)**，且不要求 `evl` 单调（fixture 的 `h=[1,3,5]` 本就不单调）；
- 契约参数 `interval`（closed / half_open）、`embargo_anchor`（max_eval_time / test_fold_end）；
- `nonaligned` 显式策略 `error`（默认，与封板件等价）/ `ffill` / `bfill` / `nearest`，**不静默吞**非交易日失配；
- `return_pairs=True` 为广播兼容模式（O(T·|test|)，标注非快路径）。

机验读数：

```
fixture main/tie × drop_embargo True/False : 13 字段全等（含 pairs、obs、last_idx、集合）
100 组随机轴 × 2 : kf0_set / kfE_set / pairs / last_idx 全部逐元素相等
index_of_eval_times ≡ [list(pred).index(x) for x in evl]
复杂度实测        T    d4(s)    fast(s)   加速比   集合等价
                 200  0.0011   0.00355     0.3x    True   ← 小 T 常数劣势，如实报
                 400  0.0043   0.00093     4.6x    True
                 800  0.0175   0.00236     7.4x    True
```

**F-A 差集被参数化分解（构造性，非观察）**：

```
d4 kfE=41 | purgedcv fold[2] train=44 | 对称差 [34,35,36]
仅 interval=half_open        → 42 | 与 d4 差 [34]
仅 embargo_anchor=test_fold_end → 43 | 与 d4 差 [35,36]
两者同时                     → 44 | 与 purgedcv 差 []
```

已铸成 `test_f_a_symmetric_difference_is_fully_parameterized`。
**边界如实**：purgedcv 的 `n_splits=6` 切分点与 d4 单折 `test=[20,30)` 不是同一折定义；
该断言只覆盖这一已归因夹具，**不推广为两实现普遍等价，F 门仍待核**。

## 4. 门禁读数

```
$ cd FINAL_DELIVERY && python3 -m pytest -q
........................                    [100%]
24 passed in ...
封板件 17 个 .py 与历史 zip 逐字节对拍：改动数 = 0
pyproject version = 0.1.0（未升版）
```

## 5. 审计/环境层缺口（全部自报）

| # | 缺口 | 处置 |
|---|---|---|
| 1 | `python3 -m pytest` 首次：No module named pytest | 按 `pyproject` dev 依赖装 `pytest>=8` → 9.2.0 |
| 2 | `purgedcv` / `arch` 在新 shell 再次 MISSING（`HOME` 在 `/var/lib/yb-home` 与 `/home/box` 间漂移，pip --user 位置随动） | 同一 shell 装齐后重跑；新增 `test_third_party_deps_present` **显式预检，不静默 skip**；`REPRODUCE.md` 写清 |
| 3 | 3 条蓝图断言把「修订记录」的引用并否定算进主张域 | 断言域收至 `_body()` |
| 4 | 非交易日夹具构造错：`bogus` 取了早于 test 段的时间，`max()` 不受影响，封板件不抛 ValueError | 改取 `pred[58]+12h`（位于两交易日之间且成为 test 段最大），并断言 ffill=58 / bfill=59 |
| 5 | `pd.Timedelta(hours=12)` 触发 numpy DeprecationWarning | 改 `pd.Timedelta(12, unit="h")`，零 warning |
| 6 | 交付前终检脚本把 `FINAL_DELIVERY/` 前缀剥掉后拼错根目录（`FileNotFoundError: /data/workspace/03_EXPERIMENTS/...`） | 改为 `D + n.removeprefix('FINAL_DELIVERY/')` 后重跑 |

共 **6** 次，全部为审计/环境层、全部修订重跑，**工件层与封板件未动，未披露数 = 0**。

## 6. 明确没做的（不许被打包冒充）

- **行动清单 03 未做**：`metrics.py` 不存在；`psr / dsr_p_value` 拆分、`effective_n_trials` 三值并列、`arch.SPA` 三口径都还是计划；
- **F1–F6 逐符号销案未开**，仍等一手原文；
- **v0.3.0 / v0.4.0 / v1.0.0 全部未动**：`panel.py` / `d_gate.py` / `aggregate.py` / `ebh.py` / `cli.py` / `report.py` 均 ABSENT；
- **不升版**：只完成 v0.2.0 的 2/3 项就改成 0.2.0 属于证词越权。`pyproject` 保持 `0.1.0`，
  下一轮做完 03 并跑通门禁后才升 `0.2.0`、一次升版一次重签；
- D 门真数据、模型训练、API、GPU、前端、可投稿结论：**一个都没有**。
