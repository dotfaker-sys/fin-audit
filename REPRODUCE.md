# 复跑说明

## 环境（本机实测）

```
python 3.12.10 | numpy 2.5.5 | pandas 2.3.3 | scipy 1.18.1
purgedcv 1.0.4 | arch 7.2.0 | statsmodels 0.14.5 | rliable 1.2.0
（完整已验证组合见 REQUIREMENTS_LOCKED.txt；不写 yfinance，本工具链不依赖它）
```

安装依赖请用 PyPI 或本地镜像；**行情 API 本身被 403 拒绝**（见 `03_EXPERIMENTS/d_gate/d_gate_status.md`）。
`eval_smoke_v11.py` 的 ledger 头会印本机 numpy 版本 —— 按注5补3，跨环境只比行为层，不拿全文件哈希跨环境签。


## 路径解析（阶段一止血，v2）

旧版 `03_EXPERIMENTS/` 的脚本硬编码 `BASE = '_verify_unzip/rl_finance_audit_archive'`，在包内目录结构下必然 `FileNotFoundError`；另有 7 处输出/配置文件用 CWD 相对路径。现已全部改为按 `__file__` 锚定：

- `pyproject.toml` = 包根标记；`fin_audit/_paths.py` = 路径解析**唯一真源**
- 封板件定位优先级：`FIN_AUDIT_SEALED_ROOT` 环境变量 > `01_SEALED_PROTOCOL` > `rl_finance_audit_archive` > 历史布局 `_verify_unzip/rl_finance_audit_archive`
- 输出/配置写回脚本同目录（`out_path(__file__, ...)`），不再依赖 CWD
- **机验**：包根 / 任意 CWD / 脚本同目录 三种调用方式，5 个脚本全部 `rc=0`，stdout 与存档逐字节一致，且与上一版 stdout 零变化

推荐安装（依赖在 `pyproject.toml` 声明）：

```bash
pip install -e .          # 只装 fin_audit 适配层
pip install -r REQUIREMENTS_LOCKED.txt   # 已验证组合；arch 锁 <8（rliable 1.2.0 要求）
```

> 注意：本机曾出现 `purgedcv` / `arch` 在**新 shell** 里不可见（pip --user 安装位置随 HOME 漂移）。
> 这正是必须有依赖声明与安装步骤的原因；脚本本身不静默吞 `ImportError`。

> **封板件例外**：`01_SEALED_PROTOCOL/seal/mutation_battery*.py` 与 `audit/d4_check.py` 仍用相对/历史绝对路径，
> 因为它们是**双签冻结件，字节不许改**。按下面 ① 的 `cd` 契约运行即可；新代码一律通过 `fin_audit.artifact()` 只读定位。


## 一键门禁（v3 新增，行动清单 01/02）

```bash
# 仓库根目录下
pip install -e .            # 依赖见 pyproject.toml / REQUIREMENTS_LOCKED.txt
pip install pytest>=8       # dev 依赖
python3 -m pytest -q        # v1.0.0 全量（见 STATUS.md）
```

`pytest` 会跑：封板件主入口 / 两代电池 / 冒烟 21/21 / hash_ladder R4 / 封板件 17 个 `.py` 字节不变 /
三个历史 zip 独立可开 / 3 CWD × 5 脚本逐字节一致 / 100 组随机轴快路径等价 / F-A 参数化分解 /
8 条「计划不冒充实现」断言。

> **依赖可见性**：`test_third_party_deps_present` 会**显式报错**（不静默 skip）；
> 若安装后仍不可见，按提示 `pip install -e .` 重装。建议用虚拟环境隔离。

> **v0.2.0 新增**：`pytest` 同时跑 `test_metrics_alignment.py`（psr/dsr_p 双字段、
> N 单调性、SPA 三档、CSCV 余数告警、CPCV 折数、S8 回归、封板只读）与
> `test_blueprint_claims.py`（版本 0.2.0、rev1 指纹不可变、rev2 当前状态）。
> 需要 `purgedcv==1.0.4` / `arch<8` / `pytest>=8`；缺依赖会由
> `test_third_party_deps_present` 显式报错，不静默 skip。

> **v1.0.0 新增（行动清单 07）**：安装后可直接用 `fin-audit` 命令：
>
> ```bash
> pip install -e .
> fin-audit verify --config 03_EXPERIMENTS/cli_fixture/verify_config.json --out /tmp/fa_out
> ```
>
> 产出 `report.json` + `report.md`：五站串行、运行环境指纹、22 项 SHA-256 账目、
> 自检 0 偏差。**报告不含 wall-clock，同环境同输入逐字节一致**；改任一输入字节，
> `verify_hashes` 会报出有名有姓的 mismatch。
> **一键跑通只裁内部一致性，不代表 D 门已开或公式已验真。**

> **v0.4.0 新增**：`pytest` 同时跑 `test_aggregate_ebh.py`（rliable IQM/CI/Profile、
> 种子确定性、e-BH step-up 阈值、双通道物理隔离、单流自相关不可见哨兵）。
> 依赖新增 `rliable>=1.2`；`AGGREGATE_SEED=20261204` 预注册在 `fin_audit/aggregate.py`。
> **行动清单 05 真实行情仍 BLOCKED，07 未启动。**

> **v0.3.0 新增**：`pytest` 同时跑 `test_panel_dgate.py`（多资产双口径覆盖率、
> append-only ledger、自动 exception schema v2、零字面量守卫、封板件 13 字段对拍）。
> 合成夹具在 `03_EXPERIMENTS/panel_fixture/`，由 `build_fixture.py` 确定性重建；
> **行动清单 05 真实行情仍 BLOCKED**，复跑本目录不等于 D 门已开。

> **性能读数的边界**：`splitter.py` 是 O(T log T)，但小 T 有 numpy 常数劣势
> （T=200 实测 0.3x，T=400 4.6x，T=800 7.4x）。不宣称全区间更快。

## ① 封板件

```bash
cd 01_SEALED_PROTOCOL/seal
python3 d4_crosscheck.py
python3 mutation_battery.py
python3 mutation_battery_v31.py
cd ../smoke && python3 eval_smoke_v11.py
cd ../src_axis && python3 hash_ladder.py ../smoke/eval_smoke_v11.py
```

预期：`7/7 + 6/6`、`3 运行时变异全灭`、`ALL GREEN (21/21)`、`R0 ed529148e942ec12` / `R4 df3805dc2ad18177`。

## ② H1 Monte Carlo（严格按顺序，不许跳）

```bash
cd 03_EXPERIMENTS/h1
python3 h1_samplesize.py     # 算出 N*=2153，写 h1_config.json
python3 h1_montecarlo.py     # 只读 config，不接受命令行覆盖
```

**预注册在 `h1_prereg.md`，先于脚本存在**：`α=0.05, Δ_min=0.03, η=0.02, δ=0.05, 1−β=0.90`；
主判据 `L>α+Δ_min` 才支持 `H_1^MC`，`U≤α` 证伪，其余 UNCERTAIN；双侧 `1−δ` Clopper–Pearson。
**禁事后加重复、禁挑配置、禁边看边跑**（要边看边跑须改有效序贯 CI）。

## ③ F 门对拍

```bash
pip install -r REQUIREMENTS_LOCKED.txt
python3 03_EXPERIMENTS/f_gate/f_gate_compare.py        # 任意 CWD 均可
python3 03_EXPERIMENTS/f_gate/f_gate_attribution.py
```

注意：数值不等**不等于实现写错**。`smoke.dsr_p` 与 `purgedcv.deflated_sharpe_ratio` 是互补量；PBO 两边相等是阳性夹具饱和巧合。所有差异归 F1–F6 待核。

## ④ D 门（本轮只到合成层）

```bash
python3 03_EXPERIMENTS/d_gate/d_gate_adaptation.py     # 合成轴，不是真实行情；任意 CWD 均可
```

`d_gate_status.md` 列了三个必须等 D1 真数据才能裁的边界；`exception schema v2` 模板字段全部留空。

## ⑤ 覆盖度代际

`02_COVERAGE_AUDIT/coverage_v1_6.md` 为当前审计态（整份暂不签字，H1=UNCERTAIN）。
旧代际（v1.1–v1.5）与其构建脚本已于 2026-12-05 瘦身删除，逐代修订轨迹见
`04_DELIVERY_HISTORY/PATCH_NOTES_v*.md`，文件原件见 git 历史 commit `bbf310b`。
