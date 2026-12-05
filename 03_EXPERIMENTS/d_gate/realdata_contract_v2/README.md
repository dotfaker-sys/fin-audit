# realdata_contract_v2 — 真实数据离线契约（D2-03）

由 `../build_contract_v2.py` 从 `../realdata_snapshot/`（16 只 A 股日线快照，
含 2 只退市股）确定性生成。`Panel.from_dir(strict=True)` 与
`fin-audit verify --strict` 均已在本目录 e2e 通过（见
`../verify_out_realdata_v2/report.json`）。

## 数据语义

- `returns.csv`：**只含真实观测**。每行 = 一个 (asset, eval_day) 的
  close-to-close 收益，`pred_time` = 前一个有行情日，`eval_time` = 当日。
  停牌跨日的重定价收益归复牌日（持仓者真实收益体验）。
  **不存在任何"缺失→0 收益"行**（预注册 §3 填零废止）。
- `pred_time/eval_time` 语义 = 预注册 §1 冻结时间线：t 收盘形成信号 →
  t+1 持仓 → r = close-to-close。
- `env_commit_hash`：三个数据契约文件 (文件名, SHA-256) 排序拼接后的
  SHA-256（交付本体指纹，可按同算法复算；非 git HEAD）。

## 结构性披露（复核者必读）

1. **14 条 `SUSPECTED_UNLABELED_DELISTING` notice 是契约格式的边界伪影**：
   每只正常股最后一行 `pred_time` = 2020-12-30（eval 才是 12-31），Panel 按
   pred 对齐日历故误报"末观测早于日历末端"。非阻断；成因如上，不是数据缺陷。
2. **覆盖率门废弃 2 资产（kill_ledger）**：`002450.SZ`（coverage_window=0.293）
   与 `300104.SZ`（0.448）因长期停牌期无收益行而低于预注册覆盖率阈值 0.5，
   被 Panel 审计视图 append-only 记账废弃。**这是覆盖率门对长期停牌股的
   结构性效应**：组合层（`../d_gate_realdata_v2.py`）按预注册 §5 状态机矩阵
   持有全部池资产，不受此废弃影响——两层语义不同，均如实披露。
3. **asset_id 带交易所后缀**（`000002.SZ`/`600519.SH`）：防止 CSV 解析丢失
   前导零（`000002` → 整数 2）。
4. **来源未核实**：快照 provenance 全部 UNKNOWN（见 `../data_provenance.json`）。
   基于本契约的一切结果必须标注"来源未核实"。
