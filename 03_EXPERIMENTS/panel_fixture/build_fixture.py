# -*- coding: utf-8 -*-
"""可复算地生成 v0.3.0 合成面板夹具。**合成数据，不是真实行情。**

四冻结字段的声明值直接由 d_gate.load_frozen_fields() 从冻结 protocol.md 解析，
夹具生成脚本内不写任何冻结取值常量。
"""
from pathlib import Path
import sys, json
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from fin_audit.d_gate import load_frozen_fields

D = Path(__file__).resolve().parent
MASTER = 20261204
rng = np.random.default_rng([MASTER, 4])
cal = pd.bdate_range("2024-01-01", periods=60)
pd.DataFrame({"date": [d.date().isoformat() for d in cal]}).to_csv(D/"trading_calendar.csv", index=False)

frozen = load_frozen_fields()

# 四类构造性资产：全期 / 合法退市 / 晚上市 / 数据缺口 / 未标注退市
specs = [
    ("A001_FULL",      0,  None, 0, "全期资产：两个覆盖率口径都等于 1"),
    ("A002_DELISTED",  0,  20,   1, "合法退市：声明窗口内 21/21，全局日历口径只有 21/60"),
    ("A003_LATE",     20,  None, 0, "晚上市：声明窗口内 40/40，全局口径 40/60"),
    ("A004_GAPPY",     0,  None, 0, "数据缺口：仅 20 根 bar，声明窗口 60 → 低于阈值废弃"),
    ("A005_UNLABEL",   0,  None, 0, "末观测早于日历末端但未标注退市：只发 notice，不改元数据"),
]
meta_rows, ret_rows = [], []
for aid, start, delist_bar, is_del, note in specs:
    end_bar = 59 if delist_bar is None else delist_bar
    if aid == "A004_GAPPY":
        bars = list(range(0, 19)) + [59]                 # 20 根，含末端 → 不触发未标注退市 notice
    elif aid == "A005_UNLABEL":
        bars = list(range(0, 31))                        # 31 根，末观测 bar=30
    else:
        bars = list(range(start, end_bar + 1))
    delisted = "" if delist_bar is None else cal[delist_bar].date().isoformat()
    meta_rows.append(dict(asset_id=aid,
                          listed_date=cal[start].date().isoformat(),
                          delisted_date=delisted, is_delisted=is_del, note=note))
    for b in bars:
        e = min(b + 2, max(bars))
        ret_rows.append(dict(asset_id=aid, bar_index=b,
                             pred_time=cal[b].date().isoformat(),
                             eval_time=cal[e].date().isoformat(),
                             ret=float(rng.standard_normal())))
pd.DataFrame(meta_rows).to_csv(D/"asset_meta.csv", index=False)
pd.DataFrame(ret_rows).to_csv(D/"returns.csv", index=False)

base = dict(fixture=True, env_commit_hash="FIXTURE_ONLY_20261204",
            declared_fields=dict(frozen),
            source_note="合成夹具；env_commit_hash 为夹具标识，不是任何真实环境提交哈希")
(D/"env_manifest.json").write_text(json.dumps(base, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

conf = json.loads(json.dumps(base))
k = sorted(frozen)[0]                                  # 取第一个冻结字段做冲突，零取值常量
conf["declared_fields"][k] = frozen[k] + "_conflict"
(D/"env_manifest_conflict.json").write_text(json.dumps(conf, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

nohash = json.loads(json.dumps(conf)); nohash.pop("env_commit_hash")
(D/"env_manifest_nohash.json").write_text(json.dumps(nohash, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

print("frozen fields =", frozen)
print("assets =", [(m['asset_id'], m['listed_date'], m['delisted_date']) for m in meta_rows])
print("returns rows =", len(ret_rows))
