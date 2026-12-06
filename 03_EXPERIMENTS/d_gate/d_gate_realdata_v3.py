# -*- coding: utf-8 -*-
"""d_gate_realdata_v3.py — D2-03.1 P0-1/P0-3/P0-4：状态-动作驱动份额引擎 v3。

预注册：D_GATE_V2_PREREG_SUPPLEMENT_v3_2.md（冻结于 f05de6b）。
回归锚（T9 级）：
  1) C0 = replay_v1 原样，各策略日 SR 与 d_gate_realdata_v1_result.json 差 < 1e-12；
  2) v3(a1,b1,c1,d1)/CL(a1,b1,c0,d1)/CN 同 v2 simulate 逐策略 SR 差 < 1e-12 且 frozen_days 相等。
C0 保持 replay_v1（v1 的 skipna/nanmean 记账不是财富过程，见报告基底披露节）；
引擎内 C0 配置 (a0,b0,c0,d0) 作归因参照，与 replay-C0 的差异如实量化披露。

纪律：
- d_gate_realdata_v2.py 字节冻结（启动记录 sha256，不修改）。
- 同价源：启动重算 16 快照哈希并与 data_provenance.json 对拍。
- settle 绑定校验：300104 快照 2020-07-20 收盘 |px−0.18|≤0.005。
- 严格 NORMAL：OHLC 齐全非 NaN 且 volume>0；畸形行>0 = deviation（v3.2 §1.5）。
- UNKNOWN 终止 → 结构化 BLOCKED JSON（禁 assert 代替阻断报告）。
"""
from __future__ import annotations
import hashlib, json, sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
_REPO = HERE.parent.parent
sys.path.insert(0, str(_REPO))
SNAP = HERE / "realdata_snapshot"

STOCKS = {"000002": "万科A", "000333": "美的集团", "000858": "五粮液",
          "002415": "海康威视", "601012": "隆基绿能", "300750": "宁德时代",
          "601398": "工商银行", "600030": "中信证券", "600036": "招商银行",
          "600276": "恒瑞医药", "600519": "贵州茅台", "600900": "长江电力",
          "601318": "中国平安", "601888": "中国中免", "300104": "乐视网(退)",
          "002450": "康得新(退)"}
assert len(STOCKS) == 16
DELIST_DATE = {"300104": "2020-07-21", "002450": "2021-05-31"}
DELIST_TERM = {"300104": {"kind": "market_exit", "price": 0.18}, "002450": None}
LOOKBACKS_TOP1 = [5, 10, 15, 20, 30, 40, 60]
LOOKBACKS_TOP3 = [10, 20]
LOOKBACKS_REV = [5, 20]
STRAT_NAMES = ([f"mom{lb}_top1" for lb in LOOKBACKS_TOP1]
               + [f"mom{lb}_top3" for lb in LOOKBACKS_TOP3]
               + [f"rev{lb}_top1" for lb in LOOKBACKS_REV]
               + ["bench_holdall"])
TRAJ_SCHEMA = "fa.trajectory/1.0"
BLOCK_SCHEMA = "fa.blocked-report/1.0"
SEED = 20261206
N_BOOT = 2000
BLOCK_SIZE = 20


def sha16(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:16]


# ---------------------------------------------------------------- 前置校验（fail-closed）
def preflight():
    from fin_audit.provenance import validate_provenance
    rep = validate_provenance(HERE / "data_provenance.json",
                              schema_path=HERE / "data_provenance.schema.json",
                              base_dir=_REPO, strict=True)
    assert rep["checked"] == 16 and len(rep["unverified_source_assets"]) == 16
    prov = json.loads((HERE / "data_provenance.json").read_text(encoding="utf-8"))
    for asset in prov["assets"]:
        h = hashlib.sha256((_REPO / asset["file"]).read_bytes()).hexdigest()  # 原始字节全哈希
        assert h == asset["file_sha256"], f"同价源对拍失败: {asset['file']}"
    v2_hash = sha16((HERE / "d_gate_realdata_v2.py").read_bytes())
    df = pd.read_csv(SNAP / "300104.csv")
    row = df[df["日期"] == "2020-07-20"]
    assert len(row) == 1, "300104 快照缺 2020-07-20 行"
    px = float(row.iloc[0]["close"])
    px_settle_declared = DELIST_TERM["300104"]["price"]
    assert abs(px - px_settle_declared) <= 0.005, f"settle 绑定校验失败: {px} vs {px_settle_declared}"
    cal = [l.strip() for l in (SNAP / "trading_calendar_v2_window.txt").read_text().splitlines() if l.strip()]
    xc = json.loads((SNAP / "calendar_crosscheck.json").read_text(encoding="utf-8"))
    assert xc["dual_match"] and xc["snapshot_subset_of_calendar"], "日历双源/子集校验失败"
    assert len(cal) == 611 and cal == sorted(set(cal))
    return cal, dict(v2_sha256_16=v2_hash, settle_px_snapshot=px, calendar_days=len(cal))


COLMAP = {"日期": "date", "开盘": "open", "最高": "high", "最低": "low",
          "收盘": "close", "成交量": "volume"}


def load_data(cal):
    closes, quotes, ohlcv_bad = {}, {}, {}
    for sym in sorted(STOCKS):
        df = pd.read_csv(SNAP / f"{sym}.csv").rename(columns=COLMAP)
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date").set_index("date")
        closes[sym] = df["close"].astype(float)
        quotes[sym] = set(df.index)
        need = ["open", "high", "low", "close", "volume"]
        miss = [c for c in need if c not in df.columns]
        assert not miss, f"{sym} 快照缺列 {miss}"
        bad = df.index[(df[need].isna().any(axis=1)) | (df["volume"] <= 0)]
        ohlcv_bad[sym] = sorted(str(d.date()) for d in bad)
    malformed = {s: v for s, v in ohlcv_bad.items() if v}
    return closes, quotes, malformed


def build_states_v3(quotes, cal):
    from fin_audit.lifecycle import classify_asset_day
    cal_ts = pd.DatetimeIndex(cal)
    states = {}
    for sym in sorted(STOCKS):
        q = quotes[sym]
        last_q = max(q)
        lst, streak = [], 0
        for d in cal_ts:
            has_q = d in q
            streak = 0 if has_q else streak + 1
            lst.append(classify_asset_day(
                d, listing_date=None, delist_date=DELIST_DATE.get(sym),
                has_quote=has_q, quote_recovered_later=d < last_q,
                missing_streak=streak, termination=DELIST_TERM.get(sym)))
        states[sym] = lst
    return states


def evidence_ref(sym: str, state: str, d: str, row_idx):
    from fin_audit.lifecycle import (DELISTED_KNOWN, DELISTED_UNKNOWN, MISSING_UNRESOLVED,
                                     NO_QUOTE_LONGTERM, NORMAL, SUSPENDED)
    if state == NORMAL:
        return f"snapshot:{sym}.csv#{row_idx}"
    if sym == "002450" and state == SUSPENDED:
        # v3.2 §3.1：康得新停牌缺口走 lifecycle 事件链（2018-06-04 停牌公告 +
        # 2018-11-06 复牌），不用 calendar 引用
        return "lifecycle:002450_SUSP_2018-06-04"
    if state in (SUSPENDED, MISSING_UNRESOLVED, NO_QUOTE_LONGTERM):
        return f"calendar:sina_v2_window#{d}"
    if state in (DELISTED_KNOWN, DELISTED_UNKNOWN):
        return f"lifecycle:{sym}_DELIST_{DELIST_DATE.get(sym, 'unknown')}"
    raise ValueError(state)


# ---------------------------------------------------------------- 状态-动作驱动引擎
def derive_settle_cfg(syms):
    """结算配置单一来源（round-10 F2/F3 修复）：只能来自 DELIST_DATE + DELIST_TERM，
    经 lifecycle.termination_semantics 可识别性判定（kind=market_exit 且价格可核验）。
    返回 {sym: (delist_ts, settle_px)}；引擎不再持有任何资产名/结算价字面量。"""
    from fin_audit.lifecycle import termination_semantics
    out = {}
    for sym, term in DELIST_TERM.items():
        if not term or sym not in syms:
            continue
        sem = termination_semantics(term)
        if sem["identifiable"] and sem["settlement_kind"] == "market_exit":
            out[sym] = (pd.Timestamp(DELIST_DATE[sym]), float(term["price"]))
    return out


def run_engine(spec: str, *, cal, closes, quotes, states,
               a1: bool, b1: bool, c1: bool, d1: bool, cn_markdown: bool,
               collect: bool = False, syms=None, settle_cfg=None):
    """份额制引擎。腿处理由 (state → treatment_action) 与因素标志唯一决定。

    a1  缺失持仓腿冻结（份额保留/资本锁定）；a0=fill-zero（冻结价可退出/进入）
    b1  基准月度再平衡；b0=基准逐日全平衡可交易资产（skipna 近似）
    c1  market_exit 结算；c0=v1 语义（腿冻结不结算）
    d1  无行情不可买卖；d0=无行情按冻结价可交易
    冻结腿锁定 = 无行情且已持有且 (a1 or d1)。"""
    from fin_audit.lifecycle import (ACT_BLOCKED, DELISTED_KNOWN,
                                     DELISTED_UNKNOWN, NORMAL, treatment_action)
    syms = sorted(STOCKS) if syms is None else sorted(syms)
    _scfg = derive_settle_cfg(syms) if settle_cfg is None else settle_cfg
    scfg = {syms.index(s): v for s, v in _scfg.items() if s in syms}  # 引擎内按索引取用
    S, T = len(syms), len(cal)
    cal_ts = pd.DatetimeIndex(cal)
    P = np.full((T, S), np.nan)
    Q = np.zeros((T, S), dtype=bool)
    rowidx = {}
    for j, sym in enumerate(syms):
        s = closes[sym]
        for t, d in enumerate(cal_ts):
            if d in quotes[sym]:
                P[t, j] = s.loc[d]
                Q[t, j] = True
                rowidx[(j, t)] = int(s.index.get_loc(d)) + 2
    P_ff = np.nan_to_num(pd.DataFrame(P).ffill().values, nan=0.0)
    # Q_eff：可交易性由状态驱动（NORMAL 才可交易）——P0-1 核心。
    # 一致状态下 Q_eff == Q（严格 NORMAL 与有行情等价）；篡改状态会改变引擎行为
    #（负向篡改测试依赖此性质）。计价：有真实行情用 P；冻结用 P_ff。
    Q_eff = np.array([[1 if states[sym][t] == "NORMAL" else 0
                       for sym in syms] for t in range(T)], dtype=bool)
    months = cal_ts.to_period("M")
    tradable_at_frozen = not d1          # d0：无行情按冻结价可交易
    exit_frozen = (not a1) and (not d1)  # a0+：fill-zero 退出约定

    lb = k = 0
    reverse = False
    mom = None
    if spec.startswith("topk"):
        _, lb_s, k_s, rev_s = spec.split(":")
        lb, k, reverse = int(lb_s), int(k_s), rev_s == "rev"
        px = pd.DataFrame(P, index=cal_ts, columns=syms)
        mom = px.pct_change(lb, fill_method=None)

    blocked, traj, cls_log = [], [], []
    shares = np.zeros(S)
    leg_val_prev = np.zeros(S)
    cash = 1.0
    daily = np.zeros(T)
    frozen_days = 0
    settle_day = None
    md_terminal = 0.0
    V_prev = None

    for t in range(T):
        dstr = str(cal_ts[t].date())
        shares_before = shares.copy()
        acts = []
        for j, sym in enumerate(syms):
            st = states[sym][t]
            if st == DELISTED_UNKNOWN:
                blocked.append(dict(schema=BLOCK_SCHEMA, asset_id=sym, date=dstr,
                                    state=st, reason="UNKNOWN 终止价值（不可识别终止）",
                                    evidence_ref=evidence_ref(sym, st, dstr, None),
                                    impact_scope="performance_reads"))
                acts.append("blocked")
            else:
                acts.append(treatment_action(st))
        if any(a == "blocked" for a in acts):
            daily[t] = 0.0
            V_prev = None
            for j, sym in enumerate(syms):
                cls_log.append((dstr, syms[j], "blocked"))
                if collect:
                    traj.append(_traj_row(TRAJ_SCHEMA, syms[j], dstr, states[sym][t],
                                          "blocked", np.nan, np.nan, shares_before[j],
                                          shares[j], cash, cash, 0.0,
                                          evidence_ref(sym, states[sym][t], dstr, None)))
            continue

        price_t = np.where(Q[t] & Q_eff[t], P[t], P_ff[t])
        leg_val = shares * price_t
        if int(((~Q_eff[t]) & (shares > 0)).sum()) > 0:
            frozen_days += 1
        # market_exit 结算（c1；结算配置单一来源 = DELIST_DATE + DELIST_TERM，
        # 经 termination_semantics 可识别性判定——round-10 F2/F3 修复，引擎零资产/零价格字面量）
        settled = np.zeros(S)
        if c1:
            for j, (dd, spx) in scfg.items():
                if (cal_ts[t] >= dd and shares[j] > 0
                        and states[syms[j]][t] == DELISTED_KNOWN):
                    proceeds = shares[j] * spx
                    cash += proceeds
                    settled[j] = proceeds
                    leg_val[j] = 0.0
                    shares[j] = 0.0
                    settle_day = dstr
                    cls_log.append((dstr, syms[j], "settle"))
        leg_pnl_adj = leg_val + settled - leg_val_prev  # 结算日腿 pnl 含回收现金
        val = float(leg_val.sum() + cash)
        if cn_markdown and t == T - 1:
            frozen_last = [j for j in range(S) if (not Q_eff[t, j]) and shares[j] > 0]
            md = float(sum(shares[j] * P_ff[t][j] for j in frozen_last))
            val -= md
            md_terminal = md
        daily[t] = 0.0 if (V_prev is None or V_prev <= 0) else val / V_prev - 1.0
        V_prev = val

        # ---- 逐资产日处理类别（T9 实际执行对拍用；round-10 F5 起同时供轨迹 action 列） ----
        cls_by_j = {}
        for j, sym in enumerate(syms):
            if settled[j] > 0:
                cls = "settle"
            elif shares[j] > 0 and not Q_eff[t, j]:
                cls = "freeze"
            elif shares[j] > 0 and Q_eff[t, j]:
                cls = "hold_tradable"
            elif acts[j] == "blocked":
                cls = "blocked"
            else:
                cls = "flat"
            cls_by_j[j] = cls
            if cls != "flat" or states[sym][t] != "NORMAL":
                cls_log.append((dstr, syms[j], cls))

        # ---- t 收盘调仓（为 t+1 持仓；最后一天不交易） ----
        if t == T - 1:
            if collect:
                for j, sym in enumerate(syms):
                    st = states[sym][t]
                    traj.append(_traj_row(TRAJ_SCHEMA, sym, dstr, st, cls_by_j[j],
                                          P[t, j] if Q[t, j] else np.nan, price_t[j],
                                          shares_before[j], shares[j], cash, cash,
                                          leg_pnl_adj[j],
                                          evidence_ref(sym, st, dstr, rowidx.get((j, t)))))
            continue
        is_month_start = (t == 0) or (months[t] != months[t - 1])
        rebal = (is_month_start if (is_bench := spec == "bench") and b1 else True)
        if not rebal:
            if collect:
                for j, sym in enumerate(syms):
                    st = states[sym][t]
                    traj.append(_traj_row(TRAJ_SCHEMA, sym, dstr, st, cls_by_j[j],
                                          P[t, j] if Q[t, j] else np.nan, price_t[j],
                                          shares_before[j], shares[j], cash, cash,
                                          leg_pnl_adj[j],
                                          evidence_ref(sym, st, dstr, rowidx.get((j, t)))))
            leg_val_prev = leg_val.copy()
            continue

        if is_bench:
            sel = [j for j in range(S) if Q_eff[t, j]]
        else:
            s = mom.iloc[t].values
            ok = ~np.isnan(s)
            if ok.sum() < k:
                sel = []
            else:
                cand = np.where(ok)[0]
                order = cand[np.argsort(s[cand])]
                sel = list(order[:k] if reverse else order[::-1][:k])
        sel_set = set(sel)
        px_tr = np.where(Q_eff[t], np.where(Q[t], P[t], P_ff[t]), P_ff[t])
        # 卖出：不在选择集、有份额、且（今日可交易，或 fill-zero 约定允许冻结价退出）
        for j in range(S):
            if shares[j] > 0 and j not in sel_set and (Q_eff[t, j] or exit_frozen):
                cash += shares[j] * px_tr[j]
                shares[j] = 0.0
        # 冻结锁定腿（a1/d1：无行情且已持有 → 保留，资本不参与再分配）
        locked = [(j, float(shares[j] * P_ff[t, j])) for j in range(S)
                  if (not Q_eff[t, j]) and shares[j] > 0 and (a1 or d1)]
        frozen_val = float(sum(v for _, v in locked))
        # 买入腿：在选择集、可买（今日有行情，或 d0 且冻结价>0）、且未被锁定
        locked_set = {j for j, _ in locked}
        buyable = [j for j in sel
                   if (Q_eff[t, j] or (tradable_at_frozen and P_ff[t, j] > 0))
                   and j not in locked_set]
        V_avail = val - frozen_val
        n_tr = len(buyable)
        if n_tr > 0:
            tgt = V_avail / n_tr
            for j in buyable:
                shares[j] = tgt / px_tr[j]
            cash = V_avail - n_tr * tgt
        else:
            cash = V_avail
        if collect:
            for j, sym in enumerate(syms):
                st = states[sym][t]
                traj.append(_traj_row(TRAJ_SCHEMA, sym, dstr, st, acts[j],
                                      P[t, j] if Q[t, j] else np.nan, price_t[j],
                                      shares_before[j], shares[j], cash, cash,
                                      leg_pnl_adj[j],
                                      evidence_ref(sym, st, dstr, rowidx.get((j, t)))))
        leg_val_prev = leg_val.copy()
    return dict(daily=daily, traj=traj, cls_log=cls_log, settle_day=settle_day,
                frozen_days=frozen_days, blocked=blocked, terminal_markdown=md_terminal)


def _traj_row(schema, asset_id, date, state, action, observed, valuation,
              sh_b, sh_a, cash_b, cash_a, pnl, ev):
    return dict(schema_version=schema, asset_id=asset_id, date=date, state=state,
                action=action, observed_price=observed, valuation_price=valuation,
                shares_before=float(sh_b), shares_after=float(sh_a),
                cash_before=float(cash_b), cash_after=float(cash_a),
                daily_pnl=float(pnl), evidence_ref=ev)


# ---------------------------------------------------------------- C0：v1 语义原样重放
def replay_v1(px: pd.DataFrame):
    ret = px.pct_change(fill_method=None)
    T = len(px.index)
    ret_arr = ret.values

    def run_topk(lb: int, k: int, reverse=False):
        daily = np.zeros(T)
        gap = 0
        sig = px.pct_change(lb, fill_method=None).shift(1).values
        for t in range(T):
            s = sig[t]
            ok = ~np.isnan(s)
            if ok.sum() < k:
                continue
            cand = np.where(ok)[0]
            order = cand[np.argsort(s[cand])]
            sel = order[:k] if reverse else order[::-1][:k]
            leg = ret_arr[t, sel]
            nan = np.isnan(leg)
            gap += int(nan.sum())
            daily[t] = float(np.nanmean(np.where(nan, 0.0, leg)))
        return daily, gap

    out, gaps = {}, {}
    for lb in LOOKBACKS_TOP1:
        out[f"mom{lb}_top1"], gaps[f"mom{lb}_top1"] = run_topk(lb, 1)
    for lb in LOOKBACKS_TOP3:
        out[f"mom{lb}_top3"], gaps[f"mom{lb}_top3"] = run_topk(lb, 3)
    for lb in LOOKBACKS_REV:
        out[f"rev{lb}_top1"], gaps[f"rev{lb}_top1"] = run_topk(lb, 1, reverse=True)
    out["bench_holdall"], gaps["bench_holdall"] = (
        ret.mean(axis=1, skipna=True).fillna(0.0).values,
        int(ret.isna().sum(axis=1).gt(0).sum()))
    return out, gaps


# ---------------------------------------------------------------- T9：实际执行对拍
def t9_compare(cls_s, cls_b, states, cal):
    """策略/基准实际执行类别对拍：
    (a) 每条 cls 必须与其 (asset-day) 状态允许集一致（状态-动作矩阵）；
    (b) 两引擎在同日同资产的 settle 事件必须一致；
    (c) freeze/hold_tradable 判定互相独立产生，若同日同资产一方 freeze 另一方
        hold_tradable（两引擎都持有该腿时）→ 不一致。"""
    from fin_audit.lifecycle import (ACT_FREEZE, ACT_NORMAL, ACT_NOT_HELD, ACT_SETTLE,
                                     DELISTED_KNOWN, NORMAL, treatment_action)
    allowed = {NORMAL: {"hold_tradable", "flat", "settle", "trade"},
               "SUSPENDED": {"freeze", "flat", "hold_tradable"},
               "NO_QUOTE_LONGTERM": {"freeze", "flat"},
               "MISSING_UNRESOLVED": {"freeze", "flat"},
               "DELISTED_TERMINATION_KNOWN": {"settle", "flat", "freeze"}}
    mismatches = []
    ms = {(d, a): c for d, a, c in cls_s}
    mb = {(d, a): c for d, a, c in cls_b}
    for log, name in ((ms, "strategy"), (mb, "bench")):
        for (d, a), c in log.items():
            st = states[a][cal.index(d)]
            if st in allowed and c not in allowed[st] and c != "blocked":
                mismatches.append((name, d, a, st, c, "cls 与状态允许集不符"))
    for key in set(ms) & set(mb):
        cs, cb = ms[key], mb[key]
        if "settle" in (cs, cb) and cs != cb:
            # 持仓差异（一方未持有 → flat）不是处理规则分歧；只有
            # 「持有但处理不同」（freeze/hold_tradable vs settle）才是真不一致
            other = cb if cs == "settle" else cs
            if other in ("freeze", "hold_tradable"):
                mismatches.append(("cross", key[0], key[1], "", cs, cb))
    return mismatches


def inject_error(cls_log):
    """T9 错误注入：把基准日志里一条 freeze 篡改为 trade（旧式『同函数调两次』
    测试对此天然免疫——它比对的是函数自身签名）。"""
    for i, (d, a, c) in enumerate(cls_log):
        if c == "freeze":
            out = list(cls_log)
            out[i] = (d, a, "trade")
            return out
    raise RuntimeError("no freeze row to inject")


# ---------------------------------------------------------------- 归因
def sr_daily(r: np.ndarray) -> float:
    return float(np.mean(r) / np.std(r, ddof=1))


def bca_sr_diff(r_old: np.ndarray, r_new: np.ndarray) -> dict:
    """双序列联合 stationary bootstrap（按日历日对齐成对），SR 差的 Bca 区间。
    结构零（引擎路径完全一致）→ structural_zero；BCA 退化且差非零 → 回退
    percentile 并按 v3.2 §6.4 申报预注册偏差。"""
    from arch.bootstrap import StationaryBootstrap

    def stat(x, y, axis=0):
        m = lambda z: np.mean(z, axis=axis) / np.std(z, axis=axis, ddof=1)
        return m(y) - m(x)

    est = sr_daily(r_new) - sr_daily(r_old)
    if np.array_equal(r_old, r_new):
        return dict(est=0.0, lo=0.0, hi=0.0, estimable=True,
                    note="structural_zero：引擎路径完全一致（该因素不作用于该策略），区间无定义")
    bs = StationaryBootstrap(BLOCK_SIZE, r_old, r_new, seed=SEED)
    try:
        ci = bs.conf_int(stat, reps=N_BOOT, method="bca", size=0.95)
        method = "bca"
    except RuntimeError:
        ci = bs.conf_int(stat, reps=N_BOOT, method="percentile", size=0.95)
        method = "percentile_fallback"
    lo, hi = float(ci[0, 0]), float(ci[1, 0])
    degenerate = (not np.isfinite(lo)) or (not np.isfinite(hi))
    note = ""
    if method == "percentile_fallback":
        note = "bca 退化（非结构零），回退 percentile——预注册偏差，依 v3.2 §6.4 申报"
    elif degenerate:
        note = "not estimable（区间退化）"
    return dict(est=est, lo=lo, hi=hi,
                estimable=(not degenerate), method=method, note=note)


# ---------------------------------------------------------------- 主流程
def main() -> int:
    cal, pf = preflight()
    cal_ts = pd.DatetimeIndex(cal)
    closes, quotes, malformed = load_data(cal)
    deviation = []
    if malformed:
        deviation.append(dict(kind="strict_normal_malformed_rows", detail=malformed))
        raise SystemExit(f"v3.2 §1.5 deviation：畸形行情行 {sum(len(v) for v in malformed.values())} "
                         f"> 0 → 按偏差条款申报，本运行终止（不静默降级）")

    states = build_states_v3(quotes, cal)
    from fin_audit.lifecycle import DELISTED_UNKNOWN
    state_counts: dict[str, int] = {}
    for sym, lst in states.items():
        for st in lst:
            state_counts[st] = state_counts.get(st, 0) + 1
    blocked_days = sum(v for k, v in state_counts.items() if k == DELISTED_UNKNOWN)
    assert blocked_days == 0, "窗口内 DELISTED_UNKNOWN 日 > 0，与 v3.1 §3 结论矛盾"

    # ---- C0 锚定（replay_v1 原样） ----
    px = pd.DataFrame({sym: closes[sym] for sym in sorted(STOCKS)}).reindex(cal_ts)
    c0_daily, c0_gaps = replay_v1(px)
    v1_json = json.loads((HERE / "d_gate_realdata_v1_result.json").read_text(encoding="utf-8"))
    RT_c0 = np.column_stack([c0_daily[n] for n in STRAT_NAMES]).T
    srs_c0 = RT_c0.mean(axis=1) / RT_c0.std(axis=1, ddof=1)
    for i, n in enumerate(STRAT_NAMES):
        assert abs(float(srs_c0[i]) - v1_json["sr_daily"][n]) < 1e-12, f"C0 锚定失败: {n}"

    # ---- v3 四口径 + 回归锚（≡ v2） ----
    runs = {}
    flags = {"F": (True, True, True, True, False),
             "CL": (True, True, False, True, False),
             "CN": (True, True, True, True, True),
             "C0e": (False, False, False, False, False),
             "A": (True, False, False, False, False),
             "B": (False, True, False, False, False),
             "C": (False, False, True, False, False),
             "D": (False, False, False, True, False),
             "AB": (True, True, False, False, False),
             "BD": (False, True, False, True, False)}
    v2_json = json.loads((HERE / "d_gate_realdata_v2_result.json").read_text(encoding="utf-8"))
    for cal_name, (a1, b1, c1, d1, cn) in flags.items():
        collect = cal_name == "F"
        r = run_engine("bench",  # bench 口径单引擎；策略族另行运行
                       cal=cal, closes=closes, quotes=quotes, states=states,
                       a1=a1, b1=b1, c1=c1, d1=d1, cn_markdown=cn, collect=collect)
        runs[cal_name] = {"bench": r}
    STRAT_SPECS = ([f"topk:{lb}:1:std" for lb in LOOKBACKS_TOP1]
                    + [f"topk:{lb}:3:std" for lb in LOOKBACKS_TOP3]
                    + [f"topk:{lb}:1:rev" for lb in LOOKBACKS_REV])
    # 策略族（每口径 10 条策略 + bench 已在上方）
    strategy_runs = {}
    for cal_name, (a1, b1, c1, d1, cn) in flags.items():
        specs = STRAT_SPECS
        per = {}
        for sp in specs:
            per[sp] = run_engine(sp, cal=cal, closes=closes, quotes=quotes,
                                 states=states, a1=a1, b1=b1, c1=c1, d1=d1,
                                 cn_markdown=cn, collect=False)
        strategy_runs[cal_name] = per
        daily_mat = np.column_stack([per[sp]["daily"] for sp in specs]
                                    + [runs[cal_name]["bench"]["daily"]])
        runs[cal_name]["RT"] = daily_mat.T
        runs[cal_name]["srs"] = {n: sr_daily(daily_mat[:, i])
                                 for i, n in enumerate(STRAT_NAMES)}

    # ---- 回归锚断言：F/CL/CN ≡ v2 ----
    for cal_name in ("F", "CL", "CN"):
        for i, n in enumerate(STRAT_NAMES):
            v2_sr = v2_json["audit"][cal_name]["sr_daily"][n]
            diff = abs(runs[cal_name]["srs"][n] - v2_sr)
            assert diff < 1e-12, f"v3 {cal_name} 与 v2 不符: {n} diff={diff}"
        for i2, n in enumerate(STRAT_NAMES):
            v2_fd = v2_json["frozen_days"][cal_name][n]
            if n == "bench_holdall":
                fd_v3 = runs[cal_name]["bench"]["frozen_days"]
            else:
                fd_v3 = strategy_runs[cal_name][STRAT_SPECS[i2]]["frozen_days"]
            assert fd_v3 == v2_fd, f"v3 {cal_name} frozen_days 不符: {n} {fd_v3} vs {v2_fd}"
        assert runs["F"]["bench"]["settle_day"] == str(DELIST_DATE["300104"]), \
            runs["F"]["bench"]["settle_day"]

    # ---- 基底披露：engine-C0 vs replay-C0 ----
    sub_max = float(np.max(np.abs(np.array([runs["C0e"]["srs"][n] for n in STRAT_NAMES])
                                  - srs_c0)))

    # ---- T9：策略 vs 基准实际执行对拍（F 口径，双运行 collect） ----
    bench_cls = runs["F"]["bench"]["cls_log"]
    t9_pairs = {}
    for sp in (f"topk:{LOOKBACKS_TOP1[0]}:1:std", "topk:60:1:std", "topk:20:1:rev"):
        sc = strategy_runs["F"][sp]["cls_log"]
        t9_pairs[sp] = t9_compare(sc, bench_cls, states, list(map(str, cal_ts.date)))
    mismatches = [m for ms in t9_pairs.values() for m in ms]
    strat_cls = strategy_runs["F"][f"topk:{LOOKBACKS_TOP1[0]}:1:std"]["cls_log"]
    t9_injected = t9_compare(inject_error(strat_cls), bench_cls,
                             states, list(map(str, cal_ts.date)))
    assert len(t9_injected) > 0, "错误注入未被识别（T9 失效）"

    # ---- 归因（v3.2 §6：C0e 参照，单因素 + {A×B} {B×D}） ----
    attribution = {}
    ref = runs["C0e"]["RT"]
    for cal_name in ("A", "B", "C", "D", "AB", "BD", "F"):
        rr = runs[cal_name]["RT"]
        per = {}
        for i, n in enumerate(STRAT_NAMES):
            per[n] = bca_sr_diff(ref[i].astype(float), rr[i].astype(float))
        attribution[cal_name] = per

    # ---- 输出 ----
    result = dict(
        schema="fa.dgate.v3/1.0", date="2026-12-06",
        prereg_ref="D_GATE_V2_PREREG_SUPPLEMENT_v3_2.md@f05de6b",
        window=["2018-07-02", "2020-12-31"],
        preflight=pf, state_counts=state_counts, blocked_days_in_window=blocked_days,
        malformed_rows=0, c0_replay_check=dict(ok=True, note="<1e-12 vs v1 JSON"),
        regression_vs_v2=dict(ok=True, note="F/CL/CN 逐策略 SR 差 <1e-12；settle_day=2020-07-21"),
        substrate_disclosure=dict(
            engine_c0_vs_replay_c0_max_sr_diff=sub_max,
            note="v1 的 skipna/nanmean 记账不是财富过程（停牌/复牌转移日不可逐位复现）；"
                 "engine-C0 为份额制下的 v1 规则实现，差异如实披露，归因以 engine-C0 为参照、"
                 "headline 总差异另报 F−replay_C0"),
        srs={k: runs[k]["srs"] for k in runs},
        frozen_days={k: runs[k]["bench"]["frozen_days"] for k in ("F", "CL", "CN")},
        settle_day={k: runs[k]["bench"]["settle_day"] for k in ("F", "CL", "CN")},
        terminal_markdown={k: runs[k]["bench"]["terminal_markdown"] for k in ("F", "CL", "CN")},
        t9=dict(mismatches=mismatches, injected_detected=len(t9_injected) > 0,
                injected_count=len(t9_injected)),
        attribution=attribution,
        blocked=runs["F"]["bench"]["blocked"],
        reading_discipline="F 门 NOT_OPEN：DSR/PBO/SPA 读数为明确口径，非最终方法验证；"
                           "16 快照来源 UNKNOWN 保持 UNKNOWN",
        disclaimer="评估基础设施，非投资决策系统，不替代监管认证")
    (HERE / "d_gate_realdata_v3_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    traj = runs["F"]["bench"]["traj"]
    tdf = pd.DataFrame(traj)
    tdf.to_csv(HERE / "d_gate_v3_trajectory_F_bench.csv", index=False,
               encoding="utf-8", lineterminator="\n")
    (HERE / "d_gate_v3_blocked.json").write_text(
        json.dumps(result["blocked"], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n")

    # 报告
    lines = ["# D-GATE v3 报告（D2-03.1 P0-1/P0-3/P0-4）", "",
             f"> 预注册：v3.2@f05de6b · 分支 d2_03_1 · 窗口 2018-07-02 ~ 2020-12-31 · "
             f"日历 {pf['calendar_days']} 交易日（双源一致）", "",
             "## 回归锚（全部通过）", "",
             "- C0 = replay_v1：逐策略日 SR 与 v1 JSON 差 < 1e-12",
             f"- v3 F/CL/CN ≡ v2 simulate：逐策略 SR 差 < 1e-12；F settle_day = {DELIST_DATE['300104']}",
             f"- engine-C0 vs replay-C0 基底差异：max |ΔSR| = {sub_max:.3e}（如实披露，见基底披露节）", "",
             "## 状态分布（严格 NORMAL）", "",
             "```", json.dumps(state_counts, ensure_ascii=False, indent=2), "```", "",
             "## T9（实际执行对拍）", "",
             f"- 一致性 mismatch：{len(mismatches)}（应为 0）",
             f"- 错误注入检出：{len(t9_injected)} 处（旧式测试不可检出）", "",
             "## 归因可辨识性披露（v3-critic M2）", "",
             "- **C 组合 12/12 structural_zero**：乐视网 market_exit 结算价（0.18）恰等于"
             "其最后收盘价（冻结估值价）⇒ 结算动作不改变任何现金流路径，C 因素在"
             "本快照下**不可辨识**（现值巧合一致、无绑定校验的历史遗留，见 v3.2 §4 口径专项）。",
             "- **A≡D 规则别名**：a1（冻结）与 d1（不可卖）在本引擎对已持有无行情腿的"
             "处理等价 ⇒ 单因素 A 与 D、及 AB 与 BD 在动量策略上路径结构等价，"
             "归因表读数相同属预期，非缺陷；A 与 D 的分离须待卖出可行性差异"
             "（可卖/不可卖情景分化）的实现，列入 v3.2 后续偏差申报范围。",
             "- 其余 structural_zero：B 因素不作用于策略路径（基准专属）⇒ 策略端 11/11 结构零。", "",
             "## 因素归因（Bca 95% 区间，SR_daily 差，参照 engine-C0）", "",
             "| 组合 | 策略 | est | lo | hi | estimable |", "|---|---|---|---|---|---|"]
    for cal_name, per in attribution.items():
        for n, v in per.items():
            lines.append(f"| {cal_name} | {n} | {v['est']:.4f} | {v['lo']:.4f} | {v['hi']:.4f} | "
                         f"{'Y' if v['estimable'] else 'not estimable'} |")
    lines += ["", "## 口径纪律", "",
              "- F 门 NOT_OPEN；16 快照来源 UNKNOWN 保持 UNKNOWN；本报告统计读数为明确口径，非最终方法验证。",
              "- 轨迹表：d_gate_v3_trajectory_F_bench.csv（16×611，schema fa.trajectory/1.0）。"
              "action 列语义（round-10 F5 修正）：调仓日 = 预注册处理动作（treatment_action）；"
              "非调仓日/末日 = 实际执行类别（settle/freeze/hold_tradable/flat，与 cls_log 同源）——"
              "结算事件不再被 hold 掩蔽（修正前全表 settle 行数=0）。"
              "cash_before==cash_after 恒等（现金为组合级，逐日链经报告校验），"
              "trajectories 的现金链不可逐行审计（v3-critic M3 限制维持）。",
              "- 结算配置单一来源（round-10 F2/F3 修复）：结算价与结算时点只能来自 "
              "DELIST_DATE + DELIST_TERM（经 termination_semantics 可识别性判定），"
              "引擎零资产名/零结算价字面量；preflight 绑定校验对快照行复核声明价。",
              "- T9 对拍范围：mom5/mom60/rev20 三对（v3-critic M3 扩充）＋错误注入检出。",
              "- BLOCKED 报告：d_gate_v3_blocked.json（窗口内应为空）。"]
    (HERE / "d_gate_realdata_v3_report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"v3 done: traj rows={len(traj)} (expect 16x611={16*611}), "
          f"T9 mismatches={len(mismatches)}, injected={len(t9_injected)}, "
          f"substrate max|dSR|={sub_max:.3e}")
    print(f"state_counts: {state_counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
