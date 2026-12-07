# -*- coding: utf-8 -*-
"""probes.py — 探针套件（round-25，QuantAudit 审计增强）。

三个探针（全部**只出探针读数，标注"非审计结论"**——审计裁决仍以五站为准）：
1. **执行滞后探针（未来函数）**：把轨迹中全部 action 日期 +1 个交易日重放——
   若收益形态塌掉（SR 大幅下降），说明策略依赖"当日信息当日成交"，
   是同 Bar 偷看的强嫌疑信号；若塌不掉，无偷看证据（不等于无偷看）。
2. **成本敏感性探针**：按换手（|Δshares|×价格）计费（默认 10bps/边）——
   若扣费后夏普归零，策略毛收益是"纸面收益"。
3. **区间切片探针**：前/后半段分别算 SR——一致性差 = 表现集中（运气嫌疑）。
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

from .trajectory import TrajectoryError, load_trajectory, trajectory_to_returns

__all__ = ["sr_annualized", "execution_lag_probe", "cost_sensitivity_probe",
           "half_split_probe", "run_probes"]

PROBE_NOTE = ("探针读数（非审计结论）：探针只回答'该策略对某类偏差是否敏感'；"
              "审计裁决以五站（DSR/PBO/SPA）+ 哈希账目为准。")


def sr_annualized(rets: pd.Series) -> float:
    """年化夏普（展示口径 √252，与前端 SRBars 同口径）。"""
    r = rets.dropna()
    if len(r) < 3:
        return 0.0
    sd = r.std(ddof=1)
    if sd == 0:
        return 0.0
    return float(r.mean() / sd * math.sqrt(252))


def execution_lag_probe(traj: pd.DataFrame) -> dict:
    """未来函数探针：**滞后持仓重放**——t 日决策推迟到 t+1 日生效，用轨迹价格序列
    重算逐日收益（不是平移收益序列——平移不改 mean/std，SR 是平移不变量）。

    基准收益 = 轨迹自述 daily_pnl；滞后收益 = 滞后持仓 × 当日价格变动。
    若滞后收益形态塌掉（SR 大幅下降），策略存在"当日信息当日成交"的
    同 Bar 偷看强嫌疑；塌不掉只说明无此证据。
    """
    base_ret = trajectory_to_returns(traj)
    lag_parts = []
    for aid, g in traj.groupby("asset_id", sort=True):
        g = g.sort_values("date").reset_index(drop=True)
        px = pd.to_numeric(g["valuation_price"], errors="coerce")
        if px.isna().any():
            raise TrajectoryError(
                f"执行滞后探针需要价格列（valuation_price），资产 {aid} 存在缺失——"
                "vbt 订单流轨迹请先用 prices 回填（不猜）")
        dates = [str(d) for d in g["date"]]
        shares_after = pd.to_numeric(g["shares_after"], errors="coerce").tolist()
        for i in range(1, len(dates)):
            prev_pos = shares_after[i - 1]                  # 前一日的决策持仓（滞后生效）
            px_prev, px_now = px.iloc[i - 1], px.iloc[i]
            if prev_pos > 0 and px_prev > 0:
                lag_parts.append((aid, dates[i], px_now / px_prev - 1.0))
            elif prev_pos == 0:
                lag_parts.append((aid, dates[i], 0.0))
    if not lag_parts:
        return {"probe": "execution_lag", "verdict": "无动作可重放（全空仓）",
                PROBE_NOTE_KEY: PROBE_NOTE}
    lag = pd.DataFrame(lag_parts, columns=["asset_id", "date", "ret"])
    base_sr = sr_annualized(base_ret.groupby("date")["ret"].mean())
    lag_sr = sr_annualized(lag.groupby("date")["ret"].mean())
    if base_sr <= 0:
        verdict = "基准夏普≤0——探针无判别力（先审策略本身）"
    elif lag_sr < 0.5 * base_sr:
        verdict = "决策滞后一日后收益形态塌掉——同 Bar 偷看强嫌疑，需人工核查信号/成交时点"
    else:
        verdict = "滞后一日收益形态保持——无同 Bar 偷看证据（不等于无偷看）"
    return {"probe": "execution_lag", "baseline_sr": round(base_sr, 4),
            "lagged_sr": round(lag_sr, 4), "verdict": verdict, PROBE_NOTE_KEY: PROBE_NOTE}


PROBE_NOTE_KEY = "note"


def cost_sensitivity_probe(traj: pd.DataFrame, bps: float = 10.0) -> dict:
    """成本敏感性：换手成本（|Δshares|×价格×bps/10000）从 pnl 扣除后重算 SR。"""
    base_ret = trajectory_to_returns(traj)
    rows = []
    for aid, g in traj.groupby("asset_id", sort=True):
        g = g.sort_values("date").reset_index(drop=True)
        for _, row in g.iterrows():
            turnover = abs(float(row["shares_after"]) - float(row["shares_before"]))
            px = float(row["valuation_price"]) if str(row["valuation_price"]).strip() else 0.0
            cost = turnover * px * bps / 10000.0
            pnl_net = float(row["daily_pnl"]) - cost
            mv_prev = float(row["shares_before"]) * px
            rows.append((aid, str(row["date"]), pnl_net / mv_prev if mv_prev > 0 else 0.0))
    net = pd.DataFrame(rows, columns=["asset_id", "date", "ret"])
    base_sr = sr_annualized(base_ret.groupby("date")["ret"].mean())
    net_sr = sr_annualized(net.groupby("date")["ret"].mean())
    verdict = ("扣费后夏普归零/转负——毛收益是纸面收益，成本结构需如实建模"
               if net_sr <= 0.2 and base_sr > 1.0 else
               "扣费后形态保持——成本敏感性可接受（费率假设仍需如实声明）")
    return {"probe": "cost_sensitivity", "bps_per_side": bps,
            "gross_sr": round(base_sr, 4), "net_sr": round(net_sr, 4),
            "verdict": verdict, PROBE_NOTE_KEY: PROBE_NOTE}


def half_split_probe(traj: pd.DataFrame) -> dict:
    """区间切片：前/后半段分别算 SR——一致性差 = 表现集中。"""
    rets = trajectory_to_returns(traj)
    daily = rets.groupby("date")["ret"].mean().sort_index()
    n = len(daily)
    if n < 8:
        return {"probe": "half_split", "verdict": "观测不足（<8 日）", PROBE_NOTE_KEY: PROBE_NOTE}
    first = sr_annualized(daily.iloc[:n // 2])
    second = sr_annualized(daily.iloc[n // 2:])
    same_sign = (first > 0) == (second > 0)
    verdict = ("前/后半段符号一致——表现稳定" if same_sign and min(abs(first), abs(second)) > 0.3
               else "前/后半段差异大——表现集中（运气嫌疑，需 regime 解释）")
    return {"probe": "half_split", "first_half_sr": round(first, 4),
            "second_half_sr": round(second, 4), "verdict": verdict, PROBE_NOTE_KEY: PROBE_NOTE}


def run_probes(trajectory_path: str | Path, bps: float = 10.0) -> dict:
    """跑全套探针；输入 = 轨迹契约 CSV（round-24 schema）。"""
    traj = load_trajectory(trajectory_path)
    report = {"schema": "fin_audit_probes/1",
              "trajectory": str(trajectory_path),
              "probes": [execution_lag_probe(traj), cost_sensitivity_probe(traj, bps=bps),
                         half_split_probe(traj)],
              "disclaimer": PROBE_NOTE}
    p = Path(trajectory_path)
    out = p.with_name(p.stem + "_probes.json")
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return report
