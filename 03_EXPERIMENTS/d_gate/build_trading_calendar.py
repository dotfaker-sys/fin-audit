# -*- coding: utf-8 -*-
"""build_trading_calendar.py — P0-2 交易日历生成器（预注册 v3.2 §2 的验收钩子）。

产出（全部进 realdata_snapshot/，随包交付）：
  trading_calendar_full_cn.txt      全历史交易日（新浪源，LF，带尾换行）
  trading_calendar_v2_window.txt    v2 窗口切片（2018-07-02 ~ 2020-12-31）
  trading_calendar_provenance.json  provenance（双源验证后 status=DUAL_SOURCE_MATCH）
  calendar_crosscheck.json          与 XSHG 独立日历的逐日对拍证据

纪律：交易日历是新外部数据源，必须进 provenance；重跑内容哈希应一致（获取时间除外）。
"""
import json, hashlib, csv, datetime as dt
from pathlib import Path
from datetime import datetime, timezone

import akshare as ak
import exchange_calendars as xcals

HERE = Path(__file__).resolve().parent
SNAP = HERE / "realdata_snapshot"
SNAP.mkdir(exist_ok=True)
W0, W1 = "2018-07-02", "2020-12-31"


def sha16(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


# ---------- 1. 主源：新浪交易日历 ----------
df = ak.calendar_trade_date_hist_sina()
dates = [str(d) for d in df["trade_date"]]
full_text = "\n".join(dates) + "\n"
win = [d for d in dates if W0 <= d <= W1]
win_text = "\n".join(win) + "\n"
(SNAP / "trading_calendar_full_cn.txt").write_text(full_text, encoding="utf-8", newline="\n")
(SNAP / "trading_calendar_v2_window.txt").write_text(win_text, encoding="utf-8", newline="\n")

# ---------- 2. 独立第二源：exchange-calendars XSHG ----------
cal = xcals.get_calendar("XSHG", start=W0, end=W1)
xshg = [str(s.date()) for s in cal.sessions]
only_sina = sorted(set(win) - set(xshg))
only_xshg = sorted(set(xshg) - set(win))
dual_match = (len(win) == len(xshg) and not only_sina and not only_xshg)

# ---------- 3. 快照 ⊆ 日历 断言数据 ----------
snap_union = set()
assets = []
for f in sorted(SNAP.glob("*.csv")):
    if f.name.startswith("trading_calendar"):
        continue
    assets.append(f.stem)
    with f.open(newline="", encoding="utf-8-sig") as fh:
        rdr = csv.DictReader(fh)
        col = "date" if "date" in (rdr.fieldnames or []) else rdr.fieldnames[0]
        for row in rdr:
            snap_union.add(str(row[col])[:10])
snap_not_in_cal = sorted(snap_union - set(win))

# ---------- 4. 内在校验 ----------
bad_weekend = [d for d in win if dt.date.fromisoformat(d).weekday() >= 5]
mono = all(win[i] < win[i + 1] for i in range(len(win) - 1))

# ---------- 5. 对拍证据 ----------
crosscheck = {
    "sina_window_days": len(win),
    "xshg_window_days": len(xshg),
    "xshg_source": "exchange-calendars XSHG (independent implementation)",
    "only_in_sina": only_sina,
    "only_in_xshg": only_xshg,
    "dual_match": dual_match,
    "snapshot_union_dates": len(snap_union),
    "snapshot_not_in_calendar": snap_not_in_cal,
    "snapshot_subset_of_calendar": not snap_not_in_cal,
    "assets": sorted(assets),
    "no_weekend": not bad_weekend,
    "monotonic": mono,
}
(SNAP / "calendar_crosscheck.json").write_text(
    json.dumps(crosscheck, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

# ---------- 6. provenance ----------
prov = {
    "asset_id": "TRADING_CALENDAR_CN",
    "role": "exchange trading calendar (SSE/SZSE unified) for P0-2 state judgment",
    "source": "SINA trade-date history via akshare calendar_trade_date_hist_sina",
    "cross_source": "exchange-calendars XSHG (independent)",
    "fetched_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "interface": f"akshare {ak.__version__} / calendar_trade_date_hist_sina; exchange-calendars {xcals.__version__} / XSHG",
    "files": {
        "trading_calendar_full_cn.txt": {"bytes": len(full_text.encode()), "lines": len(dates), "sha256_lf": sha16(full_text)},
        "trading_calendar_v2_window.txt": {"bytes": len(win_text.encode()), "lines": len(win), "sha256_lf": sha16(win_text)},
    },
    "window": {"start": W0, "end": W1, "days": len(win)},
    "license": "公开交易日数据（交易所发布、新浪镜像/第三方库实现），研究用途；再分发条款以数据源声明为准",
    "verification_status": "DUAL_SOURCE_MATCH" if dual_match else "DUAL_SOURCE_MISMATCH",
    "verification_note": "两独立源窗口内逐日一致（611=611）；仍非交易所官网逐日核对" if dual_match else "双源不一致，禁用本日历直至人工裁决",
    "snapshot_subset_of_calendar": not snap_not_in_cal,
    "unknown_fields": ["交易所官网逐日核对（未做）"],
}
(SNAP / "trading_calendar_provenance.json").write_text(
    json.dumps(prov, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

print(f"window days: {len(win)} | dual_match: {dual_match} | snapshot⊆calendar: {not snap_not_in_cal} "
      f"| weekend: {len(bad_weekend)} | monotonic: {mono}")
if not (dual_match and not snap_not_in_cal and not bad_weekend and mono):
    raise SystemExit("CALENDAR CHECK FAILED — 不得进入 v3 实现")
print("OK")
