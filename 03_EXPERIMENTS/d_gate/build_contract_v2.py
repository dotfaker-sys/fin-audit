# -*- coding: utf-8 -*-
"""build_contract_v2.py — D2-03：真实数据离线契约目录 realdata_contract_v2/。

把 realdata_snapshot/（16 只 A 股日线快照，含 2 只退市股）转成
`Panel.from_dir` / `fin-audit verify --strict` 可直接消费的离线契约：

    trading_calendar.csv / asset_meta.csv / returns.csv / env_manifest.json

关键纪律：
* **列名归一**：快照混源（东财中文列 / 新浪英文列）→ 标准列（映射表与
  data_provenance.json 的 fields_mapping 一致）。
* **收益行只含真实观测**：ret = close_t / close_{前一个有行情日} − 1，
  pred_time = 前一有行情日、eval_time = 当日。停牌跨日的重定价收益
  归复牌日——这是持仓者的真实收益体验（前视禁令下唯一合法的
  close-to-close 口径）。**不产生任何"缺失→0 收益"行**（预注册 §3）。
* **delisted_date 只写可核验证据**（D2_DELISTING_EVIDENCE_v1.md +
  增补 v3.1 §2/§3）：300104 = 2020-07-21 摘牌（整理期最后交易日
  2020-07-20）、002450 = 2021-05-31 摘牌。不猜、不留空。
* **declared_fields 由 load_frozen_fields() 机器解析**（哨兵是结构，
  不是字面量——不把冻结值抄成本文件常量）。
* **env_commit_hash = 契约目录交付本体指纹**：四个契约文件中
  除 env_manifest 自身外的三个文件，按 (文件名, SHA-256) 排序拼接后
  的 SHA-256。不拿 git HEAD 冒充环境指纹（d_gate.py 纪律 1），
  第三方可按相同算法独立复算。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO))

import pandas as pd

HERE = Path(__file__).resolve().parent
SNAP = HERE / "realdata_snapshot"
OUT = HERE / "realdata_contract_v2"
OUT.mkdir(exist_ok=True)

STOCKS = {
    "600519": "贵州茅台", "600036": "招商银行", "000858": "五粮液",
    "601318": "中国平安", "000333": "美的集团", "600276": "恒瑞医药",
    "601888": "中国中免", "000002": "万科A", "600900": "长江电力",
    "002415": "海康威视", "601012": "隆基绿能", "300750": "宁德时代",
    "601398": "工商银行", "600030": "中信证券",
    "300104": "乐视网(退)", "002450": "康得新(退)",
}
# delisted_date：只写可核验证据（增补 v3.1 §3 / D2_DELISTING_EVIDENCE_v1.md）
DELIST_DATE = {"300104": "2020-07-21", "002450": "2021-05-31"}


def _aid(sym: str) -> str:
    """契约 asset_id = 代码 + 交易所后缀：防止 '000002' 被 CSV 解析成整数 2
    （前导零丢失、'2450' 这类残缺 id）；同时自描述归属交易所。"""
    return sym + (".SZ" if sym[0] in "03" else ".SH")
DELIST_NOTE = {
    "300104": "深交所 2020-07-21 摘牌；整理期最后交易日 2020-07-20 收 0.18 元"
              "（四家媒体+行情源交叉一致）；v3.1 增补：market_exit 结算",
    "002450": "深交所 2021-04-06 终止上市决定（一级 PDF 已存档）、2021-05-31 摘牌"
              "（整理期最后交易日 2021-05-28 收 0.20 元，公告一级来源）；"
              "退市日在 v2 窗口外——窗口内按停牌/长期无报价冻结估值，不 BLOCKED",
}


def _norm(df: pd.DataFrame) -> pd.DataFrame:
    m = {"日期": "date", "开盘": "open", "收盘": "close", "最高": "high",
         "最低": "low", "成交量": "volume", "成交额": "amount"}
    df = df.rename(columns=m)
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values("date").reset_index(drop=True)


def main() -> int:
    closes, quotes = {}, {}
    for sym in sorted(STOCKS):
        df = _norm(pd.read_csv(SNAP / f"{sym}.csv"))
        closes[sym] = df.set_index("date")["close"].astype(float)
        quotes[sym] = set(df["date"])

    # ---- trading_calendar：全部资产报价日期的并集（真实交易日，无周末可造） ----
    all_days = sorted(set().union(*quotes.values()))
    cal = pd.DataFrame({"date": [d.strftime("%Y-%m-%d") for d in all_days]})
    (OUT / "trading_calendar.csv").write_text(
        cal.to_csv(index=False), encoding="utf-8", newline="\n")

    # ---- returns：真实观测 close-to-close（含停牌跨日重定价收益归复牌日） ----
    cal_idx = {d: i for i, d in enumerate(all_days)}
    ret_rows = []
    for sym in sorted(STOCKS):
        s = closes[sym].dropna()
        prev_d, prev_c = None, None
        for d, c in s.items():
            if prev_d is not None:
                ret_rows.append(dict(
                    asset_id=_aid(sym),
                    bar_index=cal_idx[prev_d],          # 全局日历轴上信号日位置
                    pred_time=prev_d.strftime("%Y-%m-%d"),
                    eval_time=d.strftime("%Y-%m-%d"),
                    ret=repr(float(c / prev_c - 1.0)),
                ))
            prev_d, prev_c = d, c
    rets = pd.DataFrame(ret_rows, columns=["asset_id", "bar_index",
                                           "pred_time", "eval_time", "ret"])
    (OUT / "returns.csv").write_text(
        rets.to_csv(index=False), encoding="utf-8", newline="\n")

    # ---- asset_meta：listed_date = 快照首报价日（窗口起点证据，非真实上市日——
    #      真实上市日不在快照内，不猜）；delisted_date 只写核验值 ----
    meta_rows = []
    for sym in sorted(STOCKS):
        first = closes[sym].dropna().index.min()
        meta_rows.append(dict(
            asset_id=_aid(sym),
            listed_date=first.strftime("%Y-%m-%d"),
            delisted_date=DELIST_DATE.get(sym, ""),
            is_delisted=1 if sym in DELIST_DATE else 0,
            note=DELIST_NOTE.get(sym, "窗口内正常上市交易；listed_date 为快照首报价日"
                                 "（声明活跃窗口起点），非真实上市日"),
        ))
    meta = pd.DataFrame(meta_rows)
    (OUT / "asset_meta.csv").write_text(
        meta.to_csv(index=False), encoding="utf-8", newline="\n")

    # ---- env_manifest：declared_fields 机器解析冻结工件（不抄字面量） ----
    from fin_audit.d_gate import load_frozen_fields
    frozen = load_frozen_fields()          # 从 01_SEALED_PROTOCOL/protocol.md 解析
    # 交付本体指纹：除 env_manifest 自身外的契约文件 (文件名, SHA-256) 排序拼接
    parts = []
    for fn in sorted(("trading_calendar.csv", "asset_meta.csv", "returns.csv")):
        h = hashlib.sha256((OUT / fn).read_bytes()).hexdigest()
        parts.append(f"{fn}:{h}")
    env_hash = hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()
    man = dict(
        fixture=False,
        env_commit_hash=env_hash,
        declared_fields=dict(frozen),
        source_note=("真实数据契约（realdata_snapshot/ 16 资产，含 2 只退市股）。"
                     "env_commit_hash = trading_calendar/asset_meta/returns 三文件"
                     " (文件名,SHA-256) 排序拼接后的 SHA-256（交付本体指纹，"
                     "第三方可按同算法复算；非 git HEAD，不冒充环境指纹）。"
                     "数据快照来源未核实（见 data_provenance.json，全 UNKNOWN）——"
                     "结果必须标注'来源未核实'。"),
        provenance_ref="03_EXPERIMENTS/d_gate/data_provenance.json",
        prereg_ref=("D_GATE_V2_PREREG.md@2026-12-05 + "
                    "D_GATE_V2_PREREG_SUPPLEMENT_v3_1.md@v3.1@2026-12-05"),
    )
    (OUT / "env_manifest.json").write_text(
        json.dumps(man, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8", newline="\n")

    print(f"契约目录 {OUT.name}: 日历 {len(cal)} 日, "
          f"收益 {len(rets)} 行（16 资产）, delisted={sorted(DELIST_DATE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
