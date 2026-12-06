# -*- coding: utf-8 -*-
"""来源内容交叉核对试点（P0-5 销案附加项）。

用 akshare 东财接口独立拉取 000002 窗口内日线，与入库快照逐行对拍收盘价。
纪律：这是**内容**交叉核对——即使全部一致，provenance 的 source 仍标 UNKNOWN
（快照的原始抓取渠道未知，本核对不能证明来源），措辞不得升级为「来源已核实」。
"""
import json
import sys
from pathlib import Path

import pandas as pd

REPO = Path(r"D:\fin-audit\fin_audit_all\_github_publish_20261205_114545")
SNAP = REPO / "03_EXPERIMENTS" / "d_gate" / "realdata_snapshot"
sys.path.insert(0, str(REPO))

import akshare as ak  # noqa: E402

SYM = "000002"
# 东财 push2 曾限流；新浪通道为独立复核源（同属第三方，非快照原始渠道）
df = ak.stock_zh_a_hist_sina(symbol="sz" + SYM, period="daily",
                             start_date="20180702", end_date="20201231",
                             adjust="qfq")
df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
em = {r["date"]: float(r["close"]) for _, r in df.iterrows()}

snap = pd.read_csv(SNAP / f"{SYM}.csv", encoding="utf-8-sig")
dcol = "date" if "date" in snap.columns else "日期"
ccol = "close" if "close" in snap.columns else "收盘"
snap_map = {}
for _, r in snap.iterrows():
    d = str(r[dcol])[:10]
    snap_map[d] = float(r[ccol])

common = sorted(set(em) & set(snap_map))
only_snap = sorted(set(snap_map) - set(em))
only_em = sorted(set(em) - set(snap_map))

diffs = []
for d in common:
    a, b = snap_map[d], em[d]
    # 相对差 |Δ|/max(|两者|) ，价格分级容差
    rel = abs(a - b) / max(abs(a), abs(b), 1e-12)
    if rel > 1e-4:
        diffs.append((d, a, b, rel))

max_rel = max((abs(snap_map[d] - em[d]) / max(abs(snap_map[d]), abs(em[d]), 1e-12))
              for d in common) if common else None

print(f"000002: 快照 {len(snap_map)} 日 | 新浪(qfq) {len(em)} 日 | 共同 {len(common)} 日")
print(f"only_in_snapshot: {len(only_snap)} | only_in_sina: {len(only_em)}")
if only_snap:
    print("  快照独有(前10):", only_snap[:10])
if only_em:
    print("  新浪独有(前10):", only_em[:10])
print(f"相对差 >1e-4 的日期数: {len(diffs)}")
print(f"最大相对差: {max_rel:.3e}" if max_rel is not None else "无共同日期")
if diffs:
    print("  差异示例(前5):", diffs[:5])

n_exact = sum(1 for d in common if abs(snap_map[d] - em[d]) < 1e-9)
print(f"逐日完全一致(<1e-9): {n_exact}/{len(common)}")
verdict = "CONTENT_MATCH" if (len(diffs) == 0 and len(only_snap) == 0
                              and len(only_em) == 0 and common) else "CONTENT_DIVERGENCE"
print(f"判定: {verdict}")
print("措辞纪律: 本核对只覆盖「内容一致性」；provenance source 仍为 UNKNOWN，不升级。")
