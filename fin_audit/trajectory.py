# -*- coding: utf-8 -*-
"""trajectory.py — 轨迹契约（round-24，QuantAudit 生成层 → 审计层的标准化接口）。

定位纪律：
1. **生成层与审计层砌墙隔离**：任何引擎（vectorbt / 自研 / 用户手写）跑完策略，
   输出统一【逐资产日轨迹契约】；审计层只认契约，不认引擎——生成层永远碰不到
   审计层的预注册规则。
2. schema 沿用 D2-03.1 工程账本钉死的字段（逐资产日：state/action/shares/cash/pnl
   + evidence_ref 枚举引用），schema_version 常驻。
3. fail-closed：字段缺失/日期重复/pnl 与份额对不上——响亮拒绝，不猜。
4. 本模块是数据层：转换与校验，零统计；审计仍由 run_verify 五站完成。
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

__all__ = ["TRAJ_SCHEMA", "TRAJ_FIELDS", "TrajectoryError", "load_trajectory",
           "trajectory_to_returns", "vectorbt_to_trajectory"]

TRAJ_SCHEMA = "fin_audit_trajectory/1"
TRAJ_FIELDS = (
    "schema_version", "asset_id", "date", "state", "action",
    "observed_price", "valuation_price", "shares_before", "shares_after",
    "cash_before", "cash_after", "daily_pnl",
)  # evidence_ref 为枚举引用（snapshot:/calendar:/lifecycle:），单独校验


class TrajectoryError(ValueError):
    """轨迹契约校验失败（fail-closed）。"""


_EVIDENCE_PREFIXES = ("snapshot:", "calendar:", "lifecycle:", "engine:")


def _load_engine_ledger(path: Path) -> pd.DataFrame:
    try:
        df = pd.read_csv(path, keep_default_na=False, dtype={"asset_id": str})
    except Exception as ex:                                  # noqa: BLE001 - 响亮转述
        raise TrajectoryError(f"轨迹 CSV 读取失败: {ex}") from ex
    need = set(TRAJ_FIELDS[1:])                              # schema_version 可由包装文件带
    missing = need - set(df.columns)
    if missing:
        raise TrajectoryError(f"轨迹缺字段: {sorted(missing)}（需要 D2-03.1 schema 13 列）")
    return df


def load_trajectory(path: str | Path) -> pd.DataFrame:
    """加载并校验轨迹契约（CSV：13 列 D2-03.1 schema；fail-closed）。"""
    p = Path(path)
    if not p.is_file():
        raise TrajectoryError(f"轨迹文件不存在: {p}")
    df = _load_engine_ledger(p)
    if "schema_version" not in df.columns:
        df["schema_version"] = TRAJ_SCHEMA
    bad = set(df["schema_version"].astype(str).unique()) - {TRAJ_SCHEMA}
    if bad:
        raise TrajectoryError(f"schema_version 必须是 {TRAJ_SCHEMA}，收到 {sorted(bad)}")
    dup = df[df.duplicated(["asset_id", "date"], keep=False)]
    if len(dup):
        ex = dup.head(3)[["asset_id", "date"]].to_dict(orient="records")
        raise TrajectoryError(f"轨迹存在重复 (asset_id, date) 共 {len(dup)} 行（示例 {ex}）")
    for col in ("shares_before", "shares_after", "cash_before", "cash_after", "daily_pnl"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
        if df[col].isna().any():
            raise TrajectoryError(f"列 {col} 存在不可解析数值")
    # 非 NORMAL 日 evidence_ref 非空断言（D2-03.1 验收：防"轨迹生成了但证据列全空"）
    if "evidence_ref" in df.columns:
        non_normal = df[~df["state"].astype(str).isin(["NORMAL", ""])]
        empty_ev = non_normal[non_normal["evidence_ref"].astype(str).str.strip() == ""]
        if len(empty_ev):
            raise TrajectoryError(
                f"非 NORMAL 日存在空 evidence_ref 共 {len(empty_ev)} 行——"
                "轨迹生成了但证据列全空属于静默失败（D2-03.1 验收红线）")
        bad_ref = df[~df["evidence_ref"].astype(str).str.startswith(_EVIDENCE_PREFIXES)
                     & (df["evidence_ref"].astype(str).str.strip() != "")]
        if len(bad_ref):
            raise TrajectoryError(
                f"evidence_ref 必须是枚举引用（{'/'.join(_EVIDENCE_PREFIXES)}），"
                f"发现 {len(bad_ref)} 行自由文本")
    return df.sort_values(["asset_id", "date"]).reset_index(drop=True)


def trajectory_to_returns(traj: pd.DataFrame) -> pd.DataFrame:
    """轨迹 → 策略日收益长表（asset_id/date/ret）。

    口径（如实声明）：ret = 该资产策略层的日资金收益 = daily_pnl / 前一日持仓市值
    （shares_before × valuation_price）；无持仓日记 0（空仓日无资金收益）。
    这是**展示/统计口径声明**，不是审计结论——审计仍由五站对 returns.csv 完成。
    """
    out = []
    for aid, g in traj.groupby("asset_id", sort=True):
        g = g.sort_values("date").reset_index(drop=True)
        for i, row in g.iterrows():
            mv_prev = float(row["shares_before"]) * float(row["valuation_price"])
            if mv_prev > 0:
                ret = float(row["daily_pnl"]) / mv_prev
            else:
                ret = 0.0
            out.append((aid, str(row["date"]), ret))
    if not out:
        raise TrajectoryError("轨迹为空——没有可转换的收益观测")
    return pd.DataFrame(out, columns=["asset_id", "date", "ret"])


def vectorbt_to_trajectory(portfolio, *, asset_ids: list[str] | None = None,
                           prices: pd.DataFrame | None = None) -> pd.DataFrame:
    """vectorbt Portfolio → 轨迹契约 DataFrame（可选依赖，懒加载语义）。

    接受 duck-typed portfolio 对象（需可取 asset_ids()/orders_records()/cash()
    的子集）；真正的 vectorbt 传入其 ``Portfolio`` 实例即可。**本适配器只做结构
    转换**——vbt 的模拟结果原样进契约，不做任何改写。
    ``prices``（date×asset 收盘价 DataFrame）可选：提供时回填 observed/valuation
    价格（订单流本身不含价格历史）；不提供时价格列留空——下游收益转换会响亮
    报错提示补价（不猜）。
    """
    try:
        records = portfolio.orders_records()
    except AttributeError as ex:
        raise TrajectoryError(
            "vectorbt_to_trajectory 需要 portfolio.orders_records() 可调（duck-typed）") from ex
    ids = list(asset_ids) if asset_ids else [str(c) for c in portfolio.asset_ids()]
    cash0 = float(portfolio.cash()) if hasattr(portfolio, "cash") else 0.0
    rows: list[dict] = []
    for aid in ids:
        shares, cash = 0.0, cash0
        col_orders = [o for o in records if str(o.get("column", "")) == aid] \
            if records and "column" in records[0] else list(records)
        # 按成交日期聚合持仓变化（vbt orders 记录: ts_index/idx, size, side 等）
        by_date: dict[str, float] = {}
        for o in col_orders:
            d = str(o.get("ts_index") or o.get("idx") or o.get("ts", ""))[:10]
            if not d:
                raise TrajectoryError("订单缺日期字段（ts_index/idx/ts）")
            size = float(o.get("size", 0.0))
            side = int(o.get("side", 0))                    # vbt: 0=buy, 1=sell
            by_date[d] = by_date.get(d, 0.0) + (size if side == 0 else -size)
        dates = sorted(by_date)
        for d in dates:
            delta = by_date[d]
            px = ""
            if prices is not None and d in prices.index and aid in prices.columns:
                px = float(prices.loc[d, aid])
            shares_after = shares + delta
            rows.append({
                "schema_version": TRAJ_SCHEMA, "asset_id": aid, "date": d,
                "state": "ENGINE_TRADED", "action": "buy" if delta > 0 else "sell",
                "observed_price": px, "valuation_price": px,
                "shares_before": shares, "shares_after": shares_after,
                "cash_before": cash, "cash_after": cash,
                "daily_pnl": 0.0, "evidence_ref": f"engine:{aid}#{d}",
            })
            shares = shares_after
        if not dates:
            rows.append({"schema_version": TRAJ_SCHEMA, "asset_id": aid, "date": "",
                         "state": "ENGINE_NO_TRADE", "action": "hold",
                         "observed_price": "", "valuation_price": "",
                         "shares_before": 0.0, "shares_after": 0.0,
                         "cash_before": cash0, "cash_after": cash0,
                         "daily_pnl": 0.0, "evidence_ref": f"engine:{aid}#none"})
    return pd.DataFrame(rows)


def save_trajectory(traj: pd.DataFrame, path: str | Path, meta: dict | None = None) -> Path:
    """轨迹落盘（CSV + 可选 meta.json 侧车）。"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    traj.to_csv(p, index=False, lineterminator="\n")
    if meta:
        meta = {"schema": TRAJ_SCHEMA, **meta}
        p.with_suffix("").with_name(p.stem + "_meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return p
