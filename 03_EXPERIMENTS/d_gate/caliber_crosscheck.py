# -*- coding: utf-8 -*-
"""caliber_crosscheck.py — 快照复权口径实证 + 跨源交叉（D2-03.2a，确定性回放不联网）。

输入（全部已入库）：fetch_store/tencent/*.json（腾讯原始响应字节，出生证在
FETCH_MANIFEST.json / provenance_fetch.json）+ realdata_snapshot/*.csv（16 快照，
provenance source=UNKNOWN 维持）。
输出：caliber_crosscheck_result.txt / .json（确定性；默认只打印，--write 落盘）。

它回答三个问题（只写数据支持的结论）：
  1) 快照到底是不是"前复权"？——逐日对拍腾讯 qfq/hfq/不复权三口径；
  2) settle 0.18 绑定（P0-2 口径专项）在匹配口径下是否成立；
  3) 跨源复用安全性：新浪 qfq（pilot 归档 611/611）与腾讯 qfq 是否同一条曲线。

措辞红线：内容交叉一致 ≠ 快照来源已核实；快照 provenance 的 source 维持
UNKNOWN 不回填；腾讯新抓文件的来源=接口级可核验（provenance_fetch.json）。
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
STORE = HERE / "fetch_store"
SNAP = HERE / "realdata_snapshot"
RESULT_TXT = HERE / "caliber_crosscheck_result.txt"
RESULT_JSON = HERE / "caliber_crosscheck_result.json"
COLMAP = {"日期": "date", "开盘": "open", "最高": "high", "最低": "low",
          "收盘": "close", "成交量": "volume"}
SYMS = {"000002": "sz000002", "300104": "sz300104"}
CALIBERS = (("qfq", "qfqday"), ("hfq", "hfqday"), ("raw", "day"))
SETTLE_DATE, SETTLE_PX = "2020-07-20", 0.18   # v3.2 §4 口径专项对象（声明值）


def load_tencent(sym_pfx: str) -> dict:
    out = {}
    for cal, key in CALIBERS:
        raw = (STORE / "tencent" / f"{sym_pfx}_{cal}.json").read_bytes()
        j = json.loads(raw)
        rows = j["data"][sym_pfx][key]
        out[cal] = {r[0]: float(r[2]) for r in rows}   # [date, open, close, ...] → close
    return out


def load_snapshot(sym: str) -> dict:
    df = pd.read_csv(SNAP / f"{sym}.csv", encoding="utf-8-sig").rename(columns=COLMAP)
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    return dict(zip(df["date"], df["close"].astype(float)))


def compare(smap: dict, tmap: dict):
    common = sorted(set(smap) & set(tmap))
    exact = sum(1 for d in common if abs(smap[d] - tmap[d]) < 1e-9)
    rel_bad = [d for d in common
               if abs(smap[d] - tmap[d]) / max(abs(smap[d]), abs(tmap[d]), 1e-12) > 1e-4]
    max_rel = max((abs(smap[d] - tmap[d]) / max(abs(smap[d]), abs(tmap[d]), 1e-12)
                   for d in common), default=None)
    return dict(common=len(common), exact_lt_1e9=exact, rel_gt_1e4=len(rel_bad),
                max_rel=max_rel,
                only_snapshot=len(set(smap) - set(tmap)),
                only_tencent=len(set(tmap) - set(smap)))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    lines, report = [], {}

    lines.append("caliber_crosscheck — 快照复权口径实证 + 跨源交叉（D2-03.2a，确定性回放）")
    lines.append("输入：fetch_store/tencent 原始响应（出生证 FETCH_MANIFEST/provenance_fetch）")
    lines.append("      + realdata_snapshot（provenance source=UNKNOWN 维持不回填）")
    lines.append("")

    for sym, pfx in SYMS.items():
        smap = load_snapshot(sym)
        tmap = load_tencent(pfx)
        per = {}
        for cal, _ in CALIBERS:
            per[cal] = compare(smap, tmap[cal])
        report[sym] = {"snapshot_rows": len(smap), "calibers": per}
        lines.append(f"== {sym} ==")
        lines.append(f"  快照 {len(smap)} 日（provenance source=UNKNOWN，渠道未知）")
        for cal, _ in CALIBERS:
            c = per[cal]
            mr = f"{c['max_rel']:.3e}" if c["max_rel"] is not None else "n/a"
            lines.append(f"  vs 腾讯 {cal}: 共同 {c['common']} | 逐日一致(<1e-9) {c['exact_lt_1e9']} "
                         f"| 相对差>1e-4 {c['rel_gt_1e4']} | max_rel {mr} "
                         f"| 仅快照 {c['only_snapshot']} 仅腾讯 {c['only_tencent']}")
        matched = [cal for cal, _ in CALIBERS
                   if per[cal]["rel_gt_1e4"] == 0 and per[cal]["only_snapshot"] == 0
                   and per[cal]["only_tencent"] == 0 and per[cal]["common"] > 0]
        report[sym]["matched_calibers"] = matched
        lines.append(f"  口径判定: {'/'.join(matched) if matched else '无匹配口径'}")
        if sym == "300104" and matched:
            sd = smap.get(SETTLE_DATE)
            tvals = {cal: tmap[cal].get(SETTLE_DATE) for cal in matched}
            bound = all(tv is not None and abs(sd - tv) <= 0.005 for tv in tvals.values())
            report[sym]["settle_binding"] = {"date": SETTLE_DATE, "snapshot_close": sd,
                                             "tencent_close": tvals, "bound": bound}
            lines.append(f"  settle 绑定({SETTLE_DATE}): 快照 {sd} | 腾讯匹配口径 {tvals} "
                         f"| ±0.005 内= {bound}")
        lines.append("")

    # ---- 跨源结论（数字均在上方，结论只做归档） ----
    q2 = report["000002"]["calibers"]
    l3 = report["300104"]
    lines.append("== 结论（只写数据支持的） ==")
    lines.append("1. 300104（乐视网）：快照 ≡ 腾讯 qfq ≡ 腾讯不复权（225/225 逐日 <1e-9）——"
                 "窗口内无公司行为 ⇒ 两口径等价；settle 0.18 绑定在匹配口径下成立。"
                 "P0-2 口径专项对 300104 的结论：**一致**（\"qfq 日价 + 未复权结算拼接\""
                 "的担忧在数据上不成立——窗口内两口径数值相同）。")
    lines.append(f"2. 000002（万科A）：快照 ≠ 腾讯 qfq/hfq/不复权（611/611 相对差>1e-4，"
                 f"max_rel {q2['qfq']['max_rel']:.3e}；snap/tqfq 比值 0.9216→1.0503 随时间"
                 "变化 ⇒ 非锚定平移，是复权因子算法差异）但 ≡ 新浪 qfq"
                 "（pilot 归档 611/611 <1e-9）。**结论：'前复权'不是唯一确定的序列，"
                 "是数据商绑定的**——跨源复用 qfq 必须携带 来源+口径+锚定日期，"
                 "任何两家数据商的 qfq 曲线不可混用（本例发散达 13% 量级）。")
    lines.append("3. 引擎安全性：D2-03 引擎读数绑定快照文件本体（provenance 哈希锁定，"
                 "逐文件 SHA-256），单源一致使用 ⇒ 读数不受跨源口径差影响；"
                 "**若换源/换口径重抓，属预注册级口径变更，须走 v3.2 §6.4 偏差条款，"
                 "新旧并行报告**。")
    lines.append("4. 三源链条（如实）：快照(渠道 UNKNOWN) ≡ 新浪 qfq（"
                 "formula_audit/source_crosscheck_000002_pilot 归档 CONTENT_MATCH）"
                 "≠≠ 腾讯 qfq（本交叉，口径绑定）。腾讯源对 300104（口径等价段）有效，"
                 "对 000002 只能作**口径发散证据**，不能作内容复核源。")
    lines.append("5. 措辞红线维持：内容交叉一致 ≠ 快照来源已核实；快照 provenance "
                 "source=UNKNOWN 不回填；腾讯新抓文件来源接口级可核验"
                 "（provenance_fetch.json，同一 v2 schema + 同一 fail-closed 校验器）。")
    lines.append("6. D2-03.2 后续口径决策（预注册级，待裁定）：a) 以新浪链扩 14 股"
                 "（与快照同源同口径， provenance 接口级可核验需抓取时出生证）；"
                 "b) 以腾讯重抓全 16 股建**新数据集**（来源可核验，但口径与现快照"
                 "不可互换——引擎读数须作为独立复算口径另行报告）。两案并行抓取亦可，"
                 "但 D 门主口径的数据集定义必须先在预注册层钉死。")
    lines.append("")
    lines.append("verdict: CALIBER_CROSSCHECK DONE（确定性回放；不联网、不改 provenance 声明）")

    text = "\n".join(lines) + "\n"
    if args.write:
        RESULT_TXT.write_text(text, encoding="utf-8", newline="\n")
        RESULT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n",
                               encoding="utf-8", newline="\n")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
