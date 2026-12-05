# PATCH_NOTES_v2 — 阶段一止血（2026-12-04）

> 审查方在 `FINAL_DELIVERY.zip` 里抓到 `f_gate_compare.py` / `d_gate_adaptation.py` 硬编码
> `BASE = '_verify_unzip/rl_finance_audit_archive'`。按「审计发现也是命题，先跑再签」，
> 本轮先独立复现，再回套扫同族，最后修净并机验。

## 1. 复现读数（修前，FINAL_DELIVERY 解压结构）

| 调用方式 | 结果 |
|---|---|
| 包根 `python3 03_EXPERIMENTS/d_gate/d_gate_adaptation.py` | `FileNotFoundError: .../FINAL_DELIVERY/_verify_unzip/rl_finance_audit_archive/seal/d4_crosscheck.py` |
| `cd 03_EXPERIMENTS/d_gate && python3 d_gate_adaptation.py` | 同上 |
| 包根 `python3 03_EXPERIMENTS/h1/h1_montecarlo.py` | `FileNotFoundError: 'h1_config.json'`（CWD 依赖，审查方未点名，回套抓到） |
| `f_gate_compare.py` / `f_gate_attribution.py` | 首报 `ModuleNotFoundError: purgedcv` —— **硬编码缺陷存在但被依赖缺失抢先遮蔽**，如实记档 |

`purgedcv` / `arch` 在前一轮已装成功、本轮新 shell 却 MISSING（`HOME` 由 `/var/lib/yb-home` 漂移到 `/home/box`，
`pip --user` 安装位置随之不可见）。这不是代码 bug，但正是「包内必须自带依赖声明」的证据。

## 2. 回套扫出的同族（比审查方点多 4 处）

| 位置 | 缺陷 |
|---|---|
| `f_gate/f_gate_attribution.py` L5 | 第三处 `BASE` 硬编码（审查方未点名） |
| 5 个脚本共 7 处 | `open('h1_config.json')` / `open('f_gate_results.txt')` 等**输出与配置全用 CWD 相对路径** |
| `01_SEALED_PROTOCOL/seal/mutation_battery*.py` | `Path("d4_crosscheck.py")` CWD 依赖（**冻结件，不改**） |
| `01_SEALED_PROTOCOL/audit/d4_check.py` L114 | 硬编码 `/data/workspace/d4_v2.py`（历史审计脚本、非入口，**冻结件，不改**） |

## 3. 落地修复（只改 `03_EXPERIMENTS/`，不动任何双签件）

- 新增 `pyproject.toml`（`fin-audit 0.1.0`，声明 numpy/pandas/scipy/`purgedcv==1.0.4`/arch）
- 新增 `fin_audit/__init__.py` + `fin_audit/_paths.py`：`repo_root()` / `sealed_root()` / `artifact()` / `out_path()`
- 5 个脚本顶部按 `__file__` 锚定包根，统一改用 `artifact()` / `out_path()`；`FIN_AUDIT_SEALED_ROOT` 可覆盖
- 修 `f_gate_attribution.py` 转录缺口：签名诊断行由单独 `print` 纳入 `out` 首项 ⇒ stdout 与存档逐字一致

## 4. 机验（修后）

```
三种 CWD（包根 / 任意 CWD / 脚本同目录）× 5 脚本 = 15 次
  rc=0 全绿 | stdout==存档逐字节 True | stdout 与上一版零变化 True
路径硬编码残留 = 0
MANIFEST 清单条目 + 1 == 包内条目数（等式断言） = True
缓存残留（__pycache__ / *.egg-info） = 0
pip install -e . --no-deps → rc=0；repo_root() = /data/workspace/FINAL_DELIVERY
封板件按原命令复跑：7/7+6/6、电池 v3/v3.1 全灭、eval_smoke_v11 ALL GREEN (21/21)
封板件 17 个 .py 与历史 zip 逐字节对拍：改动数 = 0
```

## 5. 交付代际（重要）

`04_DELIVERY_HISTORY/` 里三个 zip 是**当时状态的字节留档，未修改**，其中同名脚本仍是旧版（含硬编码）。
**以 `03_EXPERIMENTS/` 的 v2 修后版为准**。若从历史 zip 里解压脚本运行，仍会踩到旧缺陷 —— 这是刻意保留的历史，不是遗漏。

## 6. 审计层崩溃（如实）

本轮 **5 次**：① 补丁脚本 anchor 未命中（`AssertionError`）；② 验证脚本用「stdout 重建存档」造成假通过；
③ 多行字符串未闭合 `SyntaxError`；④ `cd` 链解析失败（`cd: seal: No such file or directory`）；
⑤ **打包自检漏了等式断言**，4 个 `__pycache__` 混入首版 v2 zip（114 条目 vs MANIFEST 109+1=110）。
第 ⑤ 次是交付层缺陷，已补 `len(order)==len(rows)+1` 与 `set(order)==set(items)` 双断言，重打包为 110 条目、缓存残留 0。
全部为审计/交付层、全部修订重跑，**工件层与封板件未动，未披露数 = 0**。

## 7. 封板边界（下一轮必须遵守）

阶段一计划里的「在 `eval_smoke_v11.py` 拆分 `psr` / `dsr_p_value`」与「优化 `d4_crosscheck.py` 的 O(T²)」，
对象都是**双签冻结件**。正确做法二选一：

1. **适配层**（推荐）：在 `fin_audit/` 新增 `metrics.py` / `panel.py` 提供新接口，内部只读 import 封板件；用 S8 式构造性夹具对拍等价后再替换，封板件字节不动；
2. **升版重签**：走 v1.2 / v3.2，一次升版一次对拍重签（此前已定的增量队列规则）。

**不得在阶段一原地改封板件。**
