# -*- coding: utf-8 -*-
"""stress.py — 压力场景矩阵（round-25）：场景变体 → 分桶契约 → 批量审计（复用 S3/S4）。

纪律：
1. 场景 = 数据变换（vol 冲击/费率冲击/断档日/半段切片），全部作用在**收益数据**上，
   再走同一 ingest 契约 + run_verify 五站——不发明绕过审计的捷径。
2. 每个场景的变换**确定性**（种子入 spec）；变换规则随报告归档（可复算）。
3. 场景报告如实标注：这是"策略对该类冲击的敏感性"，不是 D 门现实冲击。
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .fetch_tencent import FetchError
from .pipeline import _batch_verify
from .probes import sr_annualized

__all__ = ["SCENARIOS", "scenario_returns", "run_stress"]

SCENARIOS = {
    "base": "原始数据（对照组）",
    "vol_x1p5": "波动放大 ×1.5（日收益相对均值放大）",
    "cost_bps10": "费率冲击：逐日扣 10bps（粗口径，未计换手）",
    "gap_5pct": "随机断档 5% 交易日（流动性消失假设，seed=7）",
    "first_half": "只取前半段（regime 切片）",
    "second_half": "只取后半段（regime 切片）",
}


def scenario_returns(returns: pd.DataFrame, scenario: str) -> pd.DataFrame:
    df = returns.copy()
    if scenario == "base":
        return df
    if scenario == "vol_x1p5":
        by_asset = df.groupby("asset_id")["ret"].transform("mean")
        df["ret"] = by_asset + (df["ret"] - by_asset) * 1.5
        return df
    if scenario == "cost_bps10":
        df["ret"] = df["ret"] - 10.0 / 10000.0
        return df
    if scenario == "gap_5pct":
        keep = df.sample(frac=0.95, random_state=7)
        return keep.sort_values(["asset_id", "date"]).reset_index(drop=True)
    if scenario in ("first_half", "second_half"):
        days = sorted(df["date"].unique())
        half = days[: len(days) // 2] if scenario == "first_half" else days[len(days) // 2:]
        return df[df["date"].isin(half)].reset_index(drop=True)
    raise FetchError(f"未知场景 {scenario!r}；可用={sorted(SCENARIOS)}")


def run_stress(returns_csv: str | Path, out_dir: str | Path, *,
               scenarios: list[str] | None = None, eval_lag: int = 1,
               strict: bool = False, verify_workers: int = 2) -> dict:
    """压力矩阵：每场景一份契约 → 批量五站 → 汇总（含每场景 SR 展示读数）。"""
    from .ingest import build_contract
    from .probes import PROBE_NOTE, sr_annualized

    src = Path(returns_csv)
    if not src.is_file():
        raise FetchError(f"收益 CSV 不存在: {src}")
    import pandas as pd
    returns = pd.read_csv(src, dtype={"asset_id": str})
    need = {"asset_id", "date", "ret"}
    if not need <= set(returns.columns):
        raise FetchError(f"收益 CSV 缺列 {sorted(need)}")
    scenarios = scenarios or list(SCENARIOS)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    buckets = []
    for sc in scenarios:
        variant = scenario_returns(returns, sc)
        cdir = out / f"scenario_{sc}" / "data"
        summary = build_contract(variant, cdir, eval_lag=eval_lag,
                                 fixture_note=f"压力场景 {sc}（{SCENARIOS[sc]}；变换确定性/可复算）")
        cfg = json.loads((cdir / "verify_config.json").read_text(encoding="utf-8"))
        cfg["data_dir"] = "data"
        cfg["data_dir_note"] = "相对本执行目录；离线复跑：cd 后 fin-audit verify --config config.json --out report"
        cfg["stress_scenario"] = {"scenario": sc, "desc": SCENARIOS[sc]}
        (out / f"scenario_{sc}" / "config.json").write_text(
            json.dumps(cfg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        sr_read = round(sr_annualized(variant.groupby("date")["ret"].mean()), 4)
        buckets.append({"bucket": sc, "codes": sorted(variant["asset_id"].unique().tolist()),
                        "bucket_dir": str(out / f"scenario_{sc}"),
                        "assets": summary["assets"], "rows": summary["rows"],
                        "sr_display": sr_read})

    results = _batch_verify(buckets, out, strict=strict, workers=verify_workers)
    report = {"schema": "fin_audit_stress/1",
              "returns_source": str(src), "scenarios": {sc: SCENARIOS[sc] for sc in scenarios},
              "results": results,
              "sr_display": {b["bucket"]: b["sr_display"] for b in buckets},
              "disclaimer": ("压力读数是'策略对该类冲击的敏感性'（展示层）；"
                             "不是 D 门现实冲击——真实行情压力测试需含退市股真实数据。"
                             + PROBE_NOTE)}
    (out / "stress_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return report
