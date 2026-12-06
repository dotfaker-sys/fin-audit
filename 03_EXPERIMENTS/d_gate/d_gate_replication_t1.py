# -*- coding: utf-8 -*-
"""d_gate_replication_t1.py — 跨数据商复算实验 T1（D2-03.2b，预注册已冻结）。

预注册：D_GATE_REPLICATION_PREREG_v1.md（先于本脚本任何运行提交冻结）。
设计：同一 v3 引擎（importlib 加载，不修改）、同一 611 交易日历、同 F 口径与
11 条策略，分别跑 `realdata_snapshot/`（参照，重跑兼作确定性自检：SR ≡
d_gate_realdata_v3_result.json <1e-12）与 `realdata_tencent_v1/`（复算，
出生证接口级可核验）。主读数：逐策略 ΔSR、冠军身份、settle_day、frozen_days、
状态分布。判读规则见预注册 §4；读数一律标注 replication-caliber。
确定性输出（默认只打印，--write 落盘）；不联网。
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO))

NEW_DIR = HERE / "realdata_tencent_v1"
RESULT_TXT = HERE / "d_gate_replication_t1_result.txt"
RESULT_JSON = HERE / "d_gate_replication_t1_result.json"


def load_v3():
    spec = importlib.util.spec_from_file_location("d_gate_v3_rep", HERE / "d_gate_realdata_v3.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def load_dataset_csv(directory: Path, code: str):
    """英文列头数据集加载（realdata_tencent_v1）；严格 NORMAL 畸形行检出同 v3 口径。"""
    df = pd.read_csv(directory / f"{code}.csv")
    need = ["open", "high", "low", "close", "volume"]
    miss = [c for c in need if c not in df.columns]
    assert not miss, f"{code} 缺列 {miss}"
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").set_index("date")
    bad = df.index[(df[need].isna().any(axis=1)) | (df["volume"] <= 0)]
    return df["close"].astype(float), set(df.index), sorted(str(d.date()) for d in bad)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    v3 = load_v3()
    lines, rep = [], {}

    # ---- 前置：预注册引用 + 出生证 + 日历 + 绑定校验 ----
    from fin_audit.provenance import validate_provenance
    rep_new = validate_provenance(NEW_DIR / "provenance.json",
                                  schema_path=HERE / "data_provenance.schema.json",
                                  base_dir=REPO, strict=True)
    assert rep_new["checked"] == 16 and rep_new["unverified_source_assets"] == []
    cal = [l.strip() for l in (v3.SNAP / "trading_calendar_v2_window.txt").read_text().splitlines() if l.strip()]
    cal_ts = pd.DatetimeIndex(cal)
    lines.append("d_gate_replication_t1 — 跨数据商复算实验（预注册 D_GATE_REPLICATION_PREREG_v1.md）")
    lines.append(f"engine: d_gate_realdata_v3.py (importlib, unmodified) | caliber: F | strategies: 11")
    lines.append(f"calendar: 611 trading days (shared) | new dataset provenance: strict ok, 16/16 verifiable")
    lines.append("")

    # ---- 数据集加载（参照=快照库；复算=腾讯库） ----
    closes_s, quotes_s, mal_s = v3.load_data(cal)
    assert not mal_s, f"快照库畸形行 {mal_s}"
    closes_n, quotes_n, mal_n = {}, {}, {}
    for code in sorted(v3.STOCKS):
        c, q, bad = load_dataset_csv(NEW_DIR, code)
        closes_n[code], quotes_n[code], mal_n[code] = c, q, bad
    bad_n = {k: v for k, v in mal_n.items() if v}
    assert not bad_n, f"腾讯库畸形行 {bad_n}（v3.2 §1.5 偏差条款）"
    # 覆盖差如实记录（数据商行情覆盖差，非缺陷）
    cov = {code: {"snapshot": len(quotes_s[code]), "tencent": len(quotes_n[code]),
                  "only_snapshot": sorted(str(d.date()) for d in quotes_s[code] - quotes_n[code]),
                  "only_tencent": sorted(str(d.date()) for d in quotes_n[code] - quotes_s[code])}
           for code in sorted(v3.STOCKS)}
    cov_diff = {k: v for k, v in cov.items() if v["snapshot"] != v["tencent"]}
    # settle 绑定：两数据集各自复核
    bind = {}
    for tag, cl in (("snapshot", closes_s), ("tencent", closes_n)):
        px = float(cl["300104"].loc[pd.Timestamp("2020-07-20")])
        bind[tag] = {"close": px, "bound": abs(px - v3.DELIST_TERM["300104"]["price"]) <= 0.005}
    assert bind["snapshot"]["bound"] and bind["tencent"]["bound"], "settle 绑定失败"
    lines.append(f"settle 绑定(2020-07-20, ±0.005): snapshot {bind['snapshot']['close']} / "
                 f"tencent {bind['tencent']['close']} → 双双成立")
    lines.append(f"行情覆盖差（snapshot vs tencent）: "
                 f"{ {k: (v['snapshot'], v['tencent']) for k, v in cov_diff.items()} or '无（16/16 覆盖一致）' }")
    lines.append("")

    # ---- 引擎运行（同一配置，两数据集） ----
    STRAT_SPECS = ([f"topk:{lb}:1:std" for lb in v3.LOOKBACKS_TOP1]
                   + [f"topk:{lb}:3:std" for lb in v3.LOOKBACKS_TOP3]
                   + [f"topk:{lb}:1:rev" for lb in v3.LOOKBACKS_REV])
    FLAGS = dict(a1=True, b1=True, c1=True, d1=True, cn_markdown=False)

    def run_side(tag, closes, quotes):
        states = v3.build_states_v3(quotes, cal)
        scnt = {}
        for sym, lst in states.items():
            for st in lst:
                scnt[st] = scnt.get(st, 0) + 1
        blocked = sum(v for k, v in scnt.items() if k == "DELISTED_TERMINATION_UNKNOWN")
        assert blocked == 0, f"{tag}: 窗口内 UNKNOWN 终止日 {blocked}（与 v3.1 裁定矛盾）"
        r_bench = v3.run_engine("bench", cal=cal, closes=closes, quotes=quotes,
                                states=states, **FLAGS)
        per = {}
        for sp in STRAT_SPECS:
            per[sp] = v3.run_engine(sp, cal=cal, closes=closes, quotes=quotes,
                                    states=states, **FLAGS)
        daily_mat = np.column_stack([per[sp]["daily"] for sp in STRAT_SPECS]
                                    + [r_bench["daily"]])
        srs = {n: float(np.mean(daily_mat[:, i]) / np.std(daily_mat[:, i], ddof=1))
               for i, n in enumerate(v3.STRAT_NAMES)}
        return dict(srs=srs, bench=r_bench, per=per, state_counts=scnt)

    snap = run_side("snapshot", closes_s, quotes_s)
    new = run_side("tencent", closes_n, quotes_n)

    # ---- 快照侧确定性自检：重跑 SR ≡ 已归档读数 <1e-12 ----
    v3_json = json.loads((HERE / "d_gate_realdata_v3_result.json").read_text(encoding="utf-8"))
    ref = v3_json["srs"]["F"]
    snap_diff = max(abs(snap["srs"][n] - ref[n]) for n in v3.STRAT_NAMES)
    assert snap_diff < 1e-12, f"快照侧重跑与归档读数不符: {snap_diff}"
    lines.append(f"快照侧确定性自检: 重跑 SR ≡ d_gate_realdata_v3_result.json (max diff {snap_diff:.3e}) PASS")
    lines.append("")

    # ---- 主读数：ΔSR / 冠军 / settle / frozen ----
    deltas = {n: new["srs"][n] - snap["srs"][n] for n in v3.STRAT_NAMES}
    champ_snap = max(snap["srs"], key=snap["srs"].get)
    champ_new = max(new["srs"], key=new["srs"].get)
    rep.update(srs_snapshot=snap["srs"], srs_tencent=new["srs"], deltas=deltas,
               champion_snapshot=champ_snap, champion_tencent=champ_new,
               settle_day_snapshot=snap["bench"]["settle_day"],
               settle_day_tencent=new["bench"]["settle_day"],
               frozen_days_snapshot_bench=snap["bench"]["frozen_days"],
               frozen_days_tencent_bench=new["bench"]["frozen_days"],
               state_counts_snapshot=snap["state_counts"],
               state_counts_tencent=new["state_counts"],
               coverage_diff=cov_diff, settle_binding=bind,
               snapshot_determinism_max_diff=snap_diff)
    lines.append(f"{'strategy':<28}{'SR_snap':>10}{'SR_tencent':>12}{'dSR':>10}")
    for n in v3.STRAT_NAMES:
        lines.append(f"{n:<28}{snap['srs'][n]:>10.4f}{new['srs'][n]:>12.4f}{deltas[n]:>10.4f}")
    lines.append("")
    lines.append(f"冠军: snapshot={champ_snap} | tencent={champ_new} | "
                 f"{'不变（复算稳健）' if champ_snap == champ_new else '翻转（口径敏感性发现）'}")
    lines.append(f"settle_day: {snap['bench']['settle_day']} / {new['bench']['settle_day']}")
    lines.append(f"frozen_days(bench): {snap['bench']['frozen_days']} / {new['bench']['frozen_days']}")
    lines.append(f"状态分布 snapshot: {snap['state_counts']}")
    lines.append(f"状态分布 tencent : {new['state_counts']}")
    max_abs_dsr = max(abs(v) for v in deltas.values())
    lines.append("")
    lines.append(f"max |dSR| = {max_abs_dsr:.4f}（读数标注 replication-caliber；")
    lines.append("判读按预注册 §4：不裁决数据商对错，双向结果可发表）")
    lines.append("")
    lines.append("verdict: REPLICATION-T1 DONE（确定性；引擎未改动；快照库未动）")

    text = "\n".join(lines) + "\n"
    if args.write:
        RESULT_TXT.write_text(text, encoding="utf-8", newline="\n")
        RESULT_JSON.write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n",
                               encoding="utf-8", newline="\n")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
