# ROADMAP — 升级计划（v1.0.0 之后）

> 本文件接替已删除的 `fin_audit_blueprint_rev1–rev5.html`（原件见 git 历史
> commit `bbf310b`），成为「计划不冒充实现」的机器断言锚点：
> `tests/test_blueprint_claims.py` 断言本文件不得宣称两扇门已开、
> 不得回归「不可篡改」类过度措辞。

## 原则（继承协议线，不变）

- **工具链完工只裁内部一致性**：绿灯不等于公式验真，也不等于真实金融有效性；两扇门只有外部证据能开。
- **一次升版一次重签**：先全量 `pytest -q` 绿 → 升 `pyproject` 版本 → 重签 `MANIFEST.md`。
- **合成夹具不冒充真实数据**：`fixture=True` 标记不摘；`env_commit_hash` 读不到记 `UNKNOWN` 并阻塞。
- **不宣称统计方法创新**：`purgedcv` / `arch` / `rliable` 的统计能力不是本项目原创。
- **SHA-256 只提供可独立复算的篡改检测**，不提供不可伪造性。

## v1.0.x — 工程修复（下一批次）

| # | 事项 | 现状 | 验收 |
|---|---|---|---|
| 1 | `report.py` 空账目漏洞：`verify_hashes({"inputs":{},"artifacts":{}})` 返回 `ok=True, checked=0`，空账目也绿灯 | 已实测复现 | `checked==0` 时必须判 not-ok 或抛错；`test_cli_report.py` 加构造性哨兵 |
| 2 | GitHub Actions CI：Linux 上锁定 `REQUIREMENTS_LOCKED.txt` 组合跑全量 pytest | 无 CI | 三平台（至少 linux）90 测试全绿；CRLF 断言以行为层归一为准 |
| 3 | `REPRODUCE.md` 与 README 的命令在 Linux bash 下逐条过一遍 | Windows 实测过 | 死链/路径错误清零 |

## v1.1 — F 门销案

F1–F6 逐符号对一手原文，当前全部按排期未销：

- F1 PSR 三阶矩口径、F2 DSR 的 N（有效试验数）方向、F3 CSCV λ、
  F4 RC 全中心化、F5 SPA 重中心化、F6 stationary bootstrap 块长。
- 原文来源：Bailey et al. 系列论文。**版权全文不入仓**，只记 URL + SHA-256 + 逐符号笔记。
- 产出：`F_GATE_SYMBOL_DIFF` 逐符号销案文档；逐项裁定 一致 / 差异已归因 / 不可核。
- 开门条件：六项全部销案且差异归零 → F 门 `OPEN`；存在未归因差异 → 保持 `NOT_OPEN` 并附差异表。

## v1.2 — H1 实验设计修正

- 问题（已入档 `03_EXPERIMENTS/h1/h1_findings.md`）：实验 B 在 2153 次模拟中
  e-BH 阈值（`1/α=20`）一次未触发（`M_τ≈1.09`）——本轮实际检验的是
  「财富能否达到阈值」，不是「停止规则是否破坏 FDR」。
- 修正方向：重新预注册——主判据改为直接检验 τ_BH 触发频率，或调整财富尺度使
  τ 阈值可达；新预注册先于新脚本落盘；`N*` 重算；旧结果只作设计依据，不偷偷重跑。

## v2.0 — D 门真实数据

1. **数据源**：含退市股的 universe（机构库 / 付费 API）。免费 Yahoo 无退市状态，
   结构性不足已归档 `03_EXPERIMENTS/d_gate/d_gate_status.md`。
2. **D1 六项回传**：commit hash / seed / universe 退市股核查 / 累积曲线 /
   `eval_time.unit` / 区间边界 + `leak.count`。
3. `exception schema v2` 空模板填真值；`panel.py` / `aggregate.py` / `ebh.py`
   走真实数据全链路复跑。
4. **开门条件**：数据完备 + D1 六项全回传 + 独立环境复跑通过 → D 门 `OPEN`。

## 版本序列

`1.0.0`（工程收口，当前）→ `1.0.x` 工程修复 → `1.1` F 门 → `1.2` H1 修正 → `2.0` D 门真实数据。
每步完成以 STATUS.md 记录为准；本文件只写计划，不冒充完成。
