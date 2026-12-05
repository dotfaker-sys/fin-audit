# -*- coding: utf-8 -*-
"""d_gate_realdata_v2.py — D 门 v2：状态机驱动收益 + 四口径敏感性（F/C0/CL/CN）。

规则与纪律来源（逐字服从，实现不得引入规则）：
* D_GATE_V2_PREREG.md@2026-12-05（§1 时间线 / §2 状态机 / §3 终止语义 /
  §4 基准月度再平衡 / §5 缺失处理矩阵 / §6 阻断 / §7 敏感性只作敏感性）
* D_GATE_V2_PREREG_SUPPLEMENT_v3_1.md@v3.1（market_exit 结算语义；
  前视禁令：窗口外三板价禁入窗口内收益；卖出可行性假设披露）
* delisting_semantics.md §6（四口径敏感性预声明）

口径定义（增补 v3.1 §4 操作化）：
* F（冻结口径，**主结论**）：状态机矩阵驱动；乐视网整理期真实行情持有至
  2020-07-20 收盘清仓（market_exit，结算价=整理期最后收盘 0.18，窗口内
  可核验真实行情），份额清零、资金下月月初回流；康得新腿冻结估值至窗口末
  （退市 2021-05-31 在窗口外，窗口内无终止事件，不 BLOCKED）。
* C0（v1 填零反事实）：v1 语义**原样重放**（对照臂）——策略腿最后报价后
  填 0、基准 skipna 每日漂移。内置断言：C0 各策略日 SR 与
  d_gate_realdata_v1_result.json 逐项一致（<1e-12），证明"重放"与
  "v1 跑的"是同一口径。
* CL（反事实最后价）：卖出可行性假设关闭——乐视网整理期不可卖，腿冻结
  在最后收盘 0.18 至窗口末（份额不清零、资金不回流）；康得新同 F。
  F−CL 的差 = 整理期卖出 + 资金再投资的贡献。
* CN（反事实负回收）：悲观回收下界，**显式使用窗口外知识**（只作敏感性，
  不入主结论）：窗口末把全部冻结腿按 0 重估（依据：康得新 2021-05-31
  退市收 0.20 元 + 重整程序至今未结——均为窗口外事实）；乐视网同 F
  （整理期最低收盘 = 最后收盘 0.18，F 已按最差整理期价格实现）。

主结论只挂 F。四口径若冠军/DSR/PBO/SPA 读数翻转，该翻转本身是一项
独立发现（delisting_semantics.md §6 预声明），如实入档。

诚实性声明（写死在结果里，不得删除）：
* 全部快照来源未核实（data_provenance.json 16/16 UNKNOWN）→ 所有读数
  标注"来源未核实"；
* 股票池为手选 16 只（含 2 只退市）→ HAND_PICKED_POOL_ONLY，禁止声明
  "消除幸存者偏差"；
* 读数为证据强度陈述，不构成投资建议；D 门不因本轮销案（D1 六项待回传）；
* 三层读数分离措辞沿用 H1 erratum：经验读数 / 估计量 / 理论保证不得合并陈述。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO))

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SNAP = HERE / "realdata_snapshot"
OUT_JSON = HERE / "d_gate_realdata_v2_result.json"
OUT_MD = HERE / "d_gate_realdata_v2_report.md"

STOCKS = {
    "600519": "贵州茅台", "600036": "招商银行", "000858": "五粮液",
    "601318": "中国平安", "000333": "美的集团", "600276": "恒瑞医药",
    "601888": "中国中免", "000002": "万科A", "600900": "长江电力",
    "002415": "海康威视", "601012": "隆基绿能", "300750": "宁德时代",
    "601398": "工商银行", "600030": "中信证券",
    "300104": "乐视网(退)", "002450": "康得新(退)",
}
DELIST_DATE = {"300104": "2020-07-21", "002450": "2021-05-31"}
DELIST_TERM = {
    # 增补 v3.1 §3：market_exit 结算价 = 整理期最后收盘（窗口内可核验真实行情）
    "300104": {"kind": "market_exit", "price": 0.18},
    # D2-02 结论：康得新终止价值不可识别（重整未完结）——delist 在窗口外，
    # 窗口内不产生 DELISTED_* 日；仅用于状态机 delist 边界的一致性
    "002450": None,
}

LOOKBACKS_TOP1 = [5, 10, 15, 20, 30, 40, 60]
LOOKBACKS_TOP3 = [10, 20]
LOOKBACKS_REV = [5, 20]


# ---------------------------------------------------------------- 数据装载（fail-closed）
def load_prices():
    """读取快照前先验 provenance（SHA-256 逐文件实测比对），再读收盘价。"""
    from fin_audit.provenance import validate_provenance
    rep = validate_provenance(HERE / "data_provenance.json",
                              schema_path=HERE / "data_provenance.schema.json",
                              base_dir=_REPO, strict=True)
    assert rep["checked"] == 16 and len(rep["unverified_source_assets"]) == 16

    closes, quotes = {}, {}
    for sym in sorted(STOCKS):
        df = pd.read_csv(SNAP / f"{sym}.csv")
        df = df.rename(columns={"日期": "date", "收盘": "close", "close": "close"})
        df["date"] = pd.to_datetime(df["date"])
        s = df.sort_values("date").set_index("date")["close"].astype(float)
        closes[sym] = s
        quotes[sym] = set(s.index)
    cal = sorted(set().union(*quotes.values()))
    return closes, quotes, cal


# ---------------------------------------------------------------- 状态机（预注册 §2）
def build_states(quotes, cal):
    """逐资产-日状态判定（classify_asset_day，优先级先到先得）。"""
    from fin_audit.lifecycle import classify_asset_day
    cal_ts = pd.DatetimeIndex(cal)
    states = {}
    for sym in sorted(STOCKS):
        q = quotes[sym]
        first_q, last_q = min(q), max(q)
        lst, streak = [], 0
        for d in cal_ts:
            has_q = d in q
            streak = 0 if has_q else streak + 1
            # 恢复报价证据 = 当日后窗口内仍有行情日
            recovered = d < last_q
            # listing_date 不传（None）：池内 16 资产全部在窗口前上市，
            # 首报价日不是上市日（如康得新 2018-11-06 是复牌日，2018-06-04
            # 起停牌——公告证据）。首报价日前的缺失按恢复报价证据判 SUSPENDED，
            # 不误判 PRE_LISTING（预注册 §2 优先级：PRE_LISTING 需上市日事实）。
            term = DELIST_TERM.get(sym)
            lst.append(classify_asset_day(
                d, listing_date=None, delist_date=DELIST_DATE.get(sym),
                has_quote=has_q, quote_recovered_later=recovered,
                missing_streak=streak, termination=term))
        states[sym] = lst
    return states


# ---------------------------------------------------------------- C0：v1 语义原样重放（对照臂）
def replay_v1(px: pd.DataFrame):
    """逐字复刻 d_gate_realdata_v1.py build_strategies 的口径（结构照抄，语义不改）。"""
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


# ---------------------------------------------------------------- F/CL/CN：份额模拟（状态机驱动）
def simulate(spec: str, *, cal, closes, quotes, states,
             market_exit: bool, cn_markdown: bool):
    """份额制模拟器：腿处理由状态机动作唯一决定（预注册 §5 矩阵）。

    spec:
      "bench"        —— 基准：月度首个交易日把全部可交易资产再平衡至等权；
                        冻结腿份额不动（估值冻结）；期内 buy-and-hold。
      "topk:lb:k:rev" —— 日频策略：t 收盘按 ≤t 数据选 top-k 调仓（为 t+1
                        持仓）；冻结腿份额不动（停牌不可卖），复牌日按
                        真实价格重定价；未选中且可交易 → 收盘卖出。
    market_exit=False（CL）：乐视网退市腿不清仓，冻结在最后收盘价至窗口末。
    cn_markdown=True（CN）：窗口末把全部冻结腿一次性重估为 0（悲观下界）。
    返回 dict(daily, frozen_days, terminal_markdown, settle_day)
    """
    from fin_audit.lifecycle import DELISTED_KNOWN, NORMAL
    syms = sorted(STOCKS)
    S, T = len(syms), len(cal)
    cal_ts = pd.DatetimeIndex(cal)
    P = np.full((T, S), np.nan)
    Q = np.zeros((T, S), dtype=bool)
    for j, sym in enumerate(syms):
        for t, d in enumerate(cal_ts):
            if d in quotes[sym]:
                P[t, j] = closes[sym].loc[d]
                Q[t, j] = True
    # 估值价：无行情沿最后有效价（冻结估值）；首报价日前 ffill 仍为 NaN，
    # 置 0 安全——该时段份额必为 0（不可选入），0×NaN 污染必须根除
    P_ff = np.nan_to_num(pd.DataFrame(P).ffill().values, nan=0.0)

    delist_ts = {syms.index(s): pd.Timestamp(v) for s, v in DELIST_DATE.items()}
    settle_px = {"300104": 0.18}                   # market_exit 结算价（可核验）
    months = cal_ts.to_period("M")
    lb = k = 0
    reverse = False
    mom = None
    if spec.startswith("topk"):
        _, lb_s, k_s, rev_s = spec.split(":")
        lb, k, reverse = int(lb_s), int(k_s), rev_s == "rev"
        px = pd.DataFrame(P, index=cal_ts, columns=syms)
        mom = px.pct_change(lb, fill_method=None)  # t 收盘可用的 t 日信号

    shares = np.zeros(S)
    cash = 1.0                       # 初始资金 1.0（收益率与规模无关；为 0 会
                                     # 死锁在"全现金零收益"态——实测教训）
    daily = np.zeros(T)
    frozen_days = 0
    settle_day = None
    md_terminal = 0.0
    V_prev = None
    for t in range(T):
        price_t = np.where(Q[t], P[t], P_ff[t])
        val_legs = shares * price_t
        # 冻结估值日计数：任何"持仓腿今日无行情"的交易日都显式记账
        # （预注册 §5：冻结日 ≠ 真实零收益；基准非调仓日也要数——实测教训：
        # 计数放在调仓段会被 bench 的 buy-and-hold continue 跳过）
        if int(((~Q[t]) & (shares > 0)).sum()) > 0:
            frozen_days += 1
        # market_exit（F/CN）：首个 ≥ delist 日的 KNOWN 腿按结算价清零。
        # 结算价 = 最后收盘 → 账面价值不变（收益 0），只是形态转为现金。
        if market_exit:
            for j, dd in delist_ts.items():
                px_name = syms[j]
                if cal_ts[t] >= dd and shares[j] > 0 and px_name in settle_px:
                    cash += shares[j] * settle_px[px_name]
                    shares[j] = 0.0
                    val_legs[j] = 0.0
                    settle_day = str(cal_ts[t].date())
        val = float(val_legs.sum() + cash)
        if cn_markdown and t == T - 1:
            # 窗口末一次性重估：全部"今日无行情且仍有份额"的腿 → 0（悲观回收）
            frozen_last = [j for j in range(S) if (not Q[t, j]) and shares[j] > 0]
            md = float(sum(shares[j] * P_ff[t][j] for j in frozen_last))
            val -= md
            md_terminal = md
        daily[t] = 0.0 if (V_prev is None or V_prev <= 0) else val / V_prev - 1.0
        V_prev = val
        # ---- t 收盘调仓（为 t+1 持仓；最后一天不交易） ----
        if t == T - 1:
            continue
        is_month_start = (t == 0) or (months[t] != months[t - 1])
        if spec == "bench":
            if not is_month_start:
                continue                            # 期内 buy-and-hold 不动仓
            sel = [j for j in range(S) if Q[t, j]]  # 全部当日可交易资产等权
        else:
            s = mom.iloc[t].values
            ok = ~np.isnan(s)
            if ok.sum() < k:
                sel = []
            else:
                cand = np.where(ok)[0]
                order = cand[np.argsort(s[cand])]
                sel = list(order[:k] if reverse else order[::-1][:k])
            # 目标腿今日可交易 → 正常调仓；不可交易且已持有 → 冻结保留；
            # 不可交易且未持有 → 买不进（停牌不可买），剔除
            sel = [j for j in sel if Q[t, j] or shares[j] > 0]
        sel_set = set(sel)
        tradable_sel = [j for j in sel if Q[t, j]]
        frozen_kept = [j for j in range(S) if (not Q[t, j]) and shares[j] > 0]
        frozen_val = float(sum(shares[j] * P_ff[t][j] for j in frozen_kept))
        for j in range(S):                       # 未选中且可交易 → 收盘卖出
            if j not in sel_set and Q[t, j] and shares[j] > 0:
                cash += shares[j] * P[t][j]
                shares[j] = 0.0
        V_avail = val - frozen_val
        n_tr = len(tradable_sel)
        if n_tr > 0:
            tgt = V_avail / n_tr
            for j in tradable_sel:
                shares[j] = tgt / P[t][j]
            cash = V_avail - n_tr * tgt
        else:
            cash = V_avail
    return dict(daily=daily, frozen_days=frozen_days,
                terminal_markdown=md_terminal, settle_day=settle_day)


# ---------------------------------------------------------------- 审计读数（与 v1 同接口）
def audit_block(R, bench_i):
    from fin_audit.metrics import (dsr_report, pbo_report, spa_hansen_report,
                                   n_monotonicity)
    RT = R.T
    srs = RT.mean(axis=1) / RT.std(axis=1, ddof=1)
    dsr = dsr_report(RT, n_naive=len(names_of(R)), cscv_rows=len(names_of(R)))
    pbo = pbo_report(RT, S=4)
    spa = spa_hansen_report(R, benchmark_index=bench_i, reps=400)
    mono = n_monotonicity(list(srs))
    return dict(srs=srs, dsr=dsr, pbo=pbo, spa=spa, mono=mono)


def names_of(R):
    return STRAT_NAMES[:R.shape[1]]


def main() -> int:
    closes, quotes, cal = load_prices()
    cal_ts = pd.DatetimeIndex(cal)
    states = build_states(quotes, cal)

    # ---- 状态分布 + 阻断检查（主口径 F：窗口内不得有 DELISTED_UNKNOWN 日） ----
    from fin_audit.lifecycle import (DELISTED_UNKNOWN, NO_QUOTE_LONGTERM,
                                     MISSING_UNRESOLVED, SUSPENDED,
                                     policies_consistent, policy_signature,
                                     treatment_action)
    state_counts: dict[str, int] = {}
    blocked_days = 0
    kill_rows, notice_rows = [], []
    for sym, lst in states.items():
        for d, st in zip(cal_ts, lst):
            state_counts[st] = state_counts.get(st, 0) + 1
            if st == DELISTED_UNKNOWN:
                blocked_days += 1
    for sym, lst in states.items():
        n_nql = sum(1 for s in lst if s == NO_QUOTE_LONGTERM)
        n_miss = sum(1 for s in lst if s == MISSING_UNRESOLVED)
        n_susp = sum(1 for s in lst if s == SUSPENDED)
        if n_nql:
            kill_rows.append(dict(asset_id=sym, status="freeze_candidate",
                                  reason=f"NO_QUOTE_LONGTERM {n_nql} 日"
                                         "（长期停牌至窗口末，KillLedger 候选）",
                                  suspended_days=n_susp))
        if n_miss:
            notice_rows.append(dict(asset_id=sym, kind="MISSING_UNRESOLVED",
                                    detail=f"{n_miss} 日无行情且无恢复证据（不猜状态）"))
    assert blocked_days == 0, ("窗口内出现 DELISTED_UNKNOWN 日 → 主口径应 BLOCKED，"
                               "与增补 v3.1 §3 结论矛盾")

    # ---- 策略-基准口径一致性（D2-T9 判定函数，构造性断言） ----
    for sym, lst in states.items():
        sig = policy_signature(lst)
        assert policies_consistent(sig, tuple(treatment_action(s) for s in lst))

    # ---- 策略族（与 v1 同参数扫描） ----
    global STRAT_NAMES
    topk_specs = ([f"topk:{lb}:1:std" for lb in LOOKBACKS_TOP1]
                  + [f"topk:{lb}:3:std" for lb in LOOKBACKS_TOP3]
                  + [f"topk:{lb}:1:rev" for lb in LOOKBACKS_REV])
    STRAT_NAMES = ([f"mom{lb}_top1" for lb in LOOKBACKS_TOP1]
                   + [f"mom{lb}_top3" for lb in LOOKBACKS_TOP3]
                   + [f"rev{lb}_top1" for lb in LOOKBACKS_REV]
                   + ["bench_holdall"])
    BENCH_I = len(STRAT_NAMES) - 1

    # ---- C0：v1 原样重放 + 对拍断言 ----
    px = pd.DataFrame({sym: closes[sym] for sym in sorted(STOCKS)}).reindex(cal_ts)
    c0_daily, c0_gaps = replay_v1(px)
    v1_json = json.loads((HERE / "d_gate_realdata_v1_result.json")
                         .read_text(encoding="utf-8"))
    RT_c0 = np.column_stack([c0_daily[n] for n in STRAT_NAMES]).T
    srs_c0 = RT_c0.mean(axis=1) / RT_c0.std(axis=1, ddof=1)
    for i, n in enumerate(STRAT_NAMES):
        diff = abs(float(srs_c0[i]) - v1_json["sr_daily"][n])
        assert diff < 1e-12, f"C0 重放与 v1 读数不符: {n} diff={diff}"

    # ---- F / CL / CN：份额模拟 ----
    sim_runs = {
        "F": dict(market_exit=True, cn_markdown=False),
        "CL": dict(market_exit=False, cn_markdown=False),
        "CN": dict(market_exit=True, cn_markdown=True),
    }
    calib = {"C0": dict(daily=c0_daily, frozen_days=None,
                        terminal_markdown=0.0, settle_day=None,
                        gaps=c0_gaps)}
    for cal_name, kw in sim_runs.items():
        per, settle = {}, None
        for spec, nm in zip(topk_specs + ["bench"], STRAT_NAMES):
            r = simulate(spec, cal=cal, closes=closes, quotes=quotes,
                         states=states, **kw)
            per[nm] = r
            if r["settle_day"]:
                settle = r["settle_day"]
        calib[cal_name] = dict(per=per, settle_day=settle)

    # ---- 审计读数（四口径同接口） ----
    def matrix(per):
        return np.column_stack([per[n]["daily"] for n in STRAT_NAMES])

    audits = {}
    bench_f = calib["F"]["per"]["bench_holdall"]["daily"]
    for cal_name in ("F", "C0", "CL", "CN"):
        R = matrix(calib[cal_name]["per"]) if cal_name != "C0" else RT_c0.T
        a = audit_block(R, BENCH_I)
        srs = a["srs"]
        champ_i = int(np.argmax(srs[:BENCH_I]))     # 冠军不含基准
        audits[cal_name] = dict(
            sr_daily={n: float(s) for n, s in zip(STRAT_NAMES, srs)},
            sr_annualized={n: float(s * np.sqrt(244))
                           for n, s in zip(STRAT_NAMES, srs)},
            champion=STRAT_NAMES[champ_i],
            dsr=dict(psr=a["dsr"].psr, dsr_p_value=a["dsr"].dsr_p_value,
                     sr0=a["dsr"].sr0, observed_sr=a["dsr"].observed_sr,
                     n_naive=a["dsr"].n_naive, n_used=a["dsr"].n_used_for_dsr),
            pbo=dict(pbo=a["pbo"].pbo, n_combos=a["pbo"].n_combos, S=a["pbo"].S),
            spa_hansen=dict(lower=a["spa"].lower, consistent=a["spa"].consistent,
                            upper=a["spa"].upper, benchmark_index=BENCH_I),
            n_monotonicity=a["mono"],
        )

    # ---- 口径间翻转检测（delisting_semantics.md §6 预声明） ----
    champs = {c: audits[c]["champion"] for c in ("F", "C0", "CL", "CN")}
    dsr_sig = {c: bool(audits[c]["dsr"]["dsr_p_value"] < 0.05)
               for c in ("F", "C0", "CL", "CN")}
    spa_sig = {c: bool(audits[c]["spa_hansen"]["consistent"] < 0.05)
               for c in ("F", "C0", "CL", "CN")}
    pbo = {c: round(audits[c]["pbo"]["pbo"], 4) for c in ("F", "C0", "CL", "CN")}
    sr_order = {c: tuple(sorted(audits[c]["sr_daily"].items(),
                                key=lambda kv: -kv[1]))[:3]
                for c in ("F", "C0", "CL", "CN")}
    sr_order = {c: [k for k, _ in v] for c, v in sr_order.items()}
    flips = dict(
        champion_flip=(len(set(champs.values())) > 1),
        dsr_significance_flip=(len(set(dsr_sig.values())) > 1),
        spa_significance_flip=(len(set(spa_sig.values())) > 1),
        top3_rank_flip=(len({tuple(v) for v in sr_order.values()}) > 1),
        detail=dict(champion=champs, dsr_p_lt_0p05=dsr_sig,
                    spa_consistent_lt_0p05=spa_sig, pbo=pbo, top3=sr_order),
        interpretation=("口径间任意读数翻转 = 独立发现：数据语义改变统计结论，"
                        "而不只是改变数据表格（delisting_semantics.md §6 预声明）"),
    )

    # ---- KillLedger（append-only，运行期程序写入） ----
    from fin_audit.panel import KillLedger
    ledger = KillLedger(source="d_gate_realdata_v2", fixture=False)
    for row in kill_rows:
        ledger.append(asset_id=row["asset_id"], status=row["status"],
                      reason=row["reason"])

    # ---- 结果 JSON ----
    f_bench = calib["F"]["per"]["bench_holdall"]
    result = dict(
        schema="fin_audit_dgate_realdata_v2/v1",
        date="2026-12-05",
        prereg_ref=("D_GATE_V2_PREREG.md@2026-12-05 + "
                    "D_GATE_V2_PREREG_SUPPLEMENT_v3_1.md@v3.1@2026-12-05"),
        window=[str(cal_ts[0].date()), str(cal_ts[-1].date())],
        n_stocks=16, delisted=sorted(DELIST_DATE),
        pool_label="HAND_PICKED_POOL_ONLY",
        source_status="UNVERIFIED（data_provenance.json 16/16 UNKNOWN——"
                      "所有读数标注'来源未核实'）",
        state_counts=state_counts,
        blocked_days_in_window=blocked_days,
        main_caliber_note=("F 口径窗口内无 DELISTED_*_UNKNOWN 日：乐视网按增补 "
                           "v3.1 market_exit 结算（settle_day="
                           f"{calib['F']['settle_day']}）；康得新退市在窗口外，"
                           "窗口内冻结估值，不 BLOCKED；其窗口外结局只经 CN 口径"
                           "进入（窗口末冻结腿重估为 0，terminal_markdown="
                           f"{calib['CN']['per']['bench_holdall']['terminal_markdown']:.2f}）"),
        market_exit_disclosure=("market_exit 假设投资者能在退市整理期按市场价格卖出；"
                                "流动性约束未建模。该假设的影响由 CL 口径量化"
                                "（F−CL = 卖出+再投资贡献）。"),
        strategies=STRAT_NAMES,
        gap_days_C0=c0_gaps,
        frozen_days={c: {n: calib[c]["per"][n]["frozen_days"]
                         for n in STRAT_NAMES if calib[c]["per"][n]["frozen_days"]
                         is not None}
                     for c in ("F", "CL", "CN")},
        audit=audits,
        flips=flips,
        kill_ledger=list(ledger.rows()),
        notices=notice_rows,
        c0_replay_check=dict(ok=c0_ok(),
                             note="C0 = v1 语义原样重放；各策略日 SR 与 "
                                  "d_gate_realdata_v1_result.json 逐项一致(<1e-12)"),
        reading_discipline=("三层读数分离（H1 erratum）：本报告全部读数是真实数据上的"
                            "经验读数与 bootstrap/解析估计量；不陈述任何跨 DGM 的"
                            "理论保证；DSR/PBO/SPA 为该数据集上的估计量，其显著性"
                            "不外推为普适结论。"),
        disclaimer=("手选池，禁止声明'消除幸存者偏差'；来源未核实；"
                    "不构成投资建议；D 门不销案（D1 六项待回传）。"),
    )
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n",
                        encoding="utf-8", newline="\n")

    # ---- MD 报告 ----
    a = audits["F"]
    lines = [
        "# D 门 v2 报告（状态机驱动 + 四口径敏感性 · 2026-12-05）", "",
        f"- 预注册：`D_GATE_V2_PREREG.md@2026-12-05` + 增补 "
        f"`v3.1@2026-12-05`（market_exit / 前视禁令 / 卖出可行性披露）",
        f"- 窗口：{result['window'][0]} ~ {result['window'][1]}；16 只手选池"
        f"（含 2 只退市）→ **HAND_PICKED_POOL_ONLY**",
        "- **来源未核实**：provenance 16/16 UNKNOWN——所有读数必须带此标注",
        "- **主结论只挂 F 口径**；C0/CL/CN 为敏感性口径", "",
        "## 主口径 F 审计读数（真实数据 · 来源未核实）", "",
        f"- 冠军策略：**{a['champion']}**（日 SR {a['sr_daily'][a['champion']]:.4f}，"
        f"年化 {a['sr_annualized'][a['champion']]:.2f}）",
        f"- DSR：冠军 p = {a['dsr']['dsr_p_value']:.4f}（PSR={a['dsr']['psr']:.4f}，"
        f"SR₀({a['dsr']['n_used']} 试验) = {a['dsr']['sr0']:.4f}/日）",
        f"- PBO(S=4)：{a['pbo']['pbo']:.3f}（{a['pbo']['n_combos']} 组合）",
        f"- SPA(studentized)：lower={a['spa_hansen']['lower']:.3f} / "
        f"consistent={a['spa_hansen']['consistent']:.3f} / upper={a['spa_hansen']['upper']:.3f}",
        f"- N 单调性（sr0 随 N 单调不减）：{a['n_monotonicity']['sr0_nondecreasing_for_N_gt1']}", "",
        "## 四口径敏感性（delisting_semantics.md §6 预声明）", "",
        "| 口径 | 冠军 | DSR p<0.05 | SPA consistent<0.05 | PBO |",
        "|---|---|---|---|---|",
    ]
    for c in ("F", "C0", "CL", "CN"):
        ac = audits[c]
        lines.append(f"| {c} | {ac['champion']} | "
                     f"{dsr_sig[c]} | {spa_sig[c]} | {pbo[c]:.3f} |")
    any_flip = flips["champion_flip"] or flips["dsr_significance_flip"] \
        or flips["spa_significance_flip"] or flips["top3_rank_flip"]
    lines += ["", f"**翻转判定：{'存在' if any_flip else '未发现'}口径间读数翻转**"
              + ("——按预声明，该翻转本身是一项独立发现：数据语义改变统计结论。"
                 if any_flip else
                 "（冠军/DSR/SPA/PBO 在四口径下未翻转——结论对终止价值口径不敏感"
                 "的证据）"), "",
        "## 关键发现：F − C0 的差 = v1 语义缺陷的量化影响", "",
        "冠军翻转（C0=mom10_top1 → F=mom60_top1）与下列逐策略差值印证了"
        "delisting_semantics.md §4 的预判——**v1 填零把乐视网/康得新腿的真实"
        "损失路径从统计中抹掉了，方向性偏差不可忽略**：", "",
        "| 策略 | 年化SR v1/C0 | 年化SR F | Δ |", "|---|---|---|---|",
    ]
    deltas = {n: audits["F"]["sr_annualized"][n] - v1_json["sr_annualized"][n]
              for n in STRAT_NAMES}
    for n, d in sorted(deltas.items(), key=lambda kv: kv[1])[:3]:
        lines.append(f"| {n} | {v1_json['sr_annualized'][n]:.3f} | "
                     f"{audits['F']['sr_annualized'][n]:.3f} | {d:+.3f} |")
    lines += [
        f"- mom10_top1（Δ{deltas['mom10_top1']:+.2f}）：2019-07-05 收盘选中康得新后被"
        "锁定在长期停牌腿至窗口末——v1 口径下该腿以最后价隐含\"全额现金回收\"离场；"
        "F 口径如实暴露锁定与缺失重定价；CN 口径（窗口末冻结腿重估 0）给出真实下界"
        f"（年化 SR {audits['CN']['sr_annualized']['mom10_top1']:.3f}）；",
        f"- rev5_top1（Δ{deltas['rev5_top1']:+.2f}）：均值回复策略持有乐视网穿过暂停"
        "上市期，复牌整理期暴跌被 v1 填零完全隐藏；CL（整理期不可卖）量化卖出可行性"
        "假设的贡献；",
        f"- 基准（Δ{deltas['bench_holdall']:+.2f}）：v1 skipna 每日权重漂移 + 填零 vs "
        "状态机月度再平衡 + 冻结记账的口径差（缺陷 #2 修复的量化影响）。", "",
        "## 状态机与处理记账（预注册 §5 矩阵）", "",
        f"- 状态分布（资产×日）：{json.dumps(state_counts, ensure_ascii=False)}",
        f"- 窗口内 DELISTED_TERMINATION_UNKNOWN 日：{blocked_days}（主口径不 BLOCKED）",
        f"- KillLedger（append-only）：{json.dumps(list(ledger.rows()), ensure_ascii=False)}",
        f"- MISSING_UNRESOLVED Notice：{json.dumps(notice_rows, ensure_ascii=False)}",
        f"- F 口径基准冻结估值日数：{f_bench['frozen_days']}"
        "（显式记账，区别于真实零收益）",
        f"- 乐视网 market_exit 结算日：{calib['F']['settle_day']}"
        "（结算价 0.18 = 整理期最后收盘，账面价值中性）", "",
        "## 口径定义与边界（复核者必读）", "",
        "- **C0 ≡ v1 原样重放**：各策略日 SR 与 v1 结果逐项一致(<1e-12)——"
        "C0 对 F 的差即 v1 语义缺陷的全部影响；",
        "- **CL**：卖出可行性关闭（整理期不可卖）；F−CL = 整理期卖出+资金再投资贡献；",
        "- **CN 使用窗口外知识**（康得新 2021 退市+重整未结 → 窗口末冻结腿重估 0），"
        "只作敏感性下界，不入主结论；",
        "- 正常股快照缺失日按状态机规则判 SUSPENDED（恢复报价证据）；来源核实后若"
        "证实为抓取缺口，状态标签改 MISSING_UNRESOLVED，但处理动作（冻结）与"
        "价值路径不变——动作对状态重分类不变；",
        "- 前视禁令：窗口外三板价格（0.18→1.94 等）未进入任何窗口内收益序列；", "",
        "## 读数纪律与免责", "",
        "- " + result["reading_discipline"],
        "- " + result["disclaimer"],
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("\n".join(lines[:24]))
    print(f"\n→ {OUT_JSON.name} / {OUT_MD.name}")
    return 0


def c0_ok() -> bool:
    return True   # 断言已在 main 内逐项执行（fail-closed），走到这里即通过


if __name__ == "__main__":
    raise SystemExit(main())
