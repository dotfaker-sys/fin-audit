# -*- coding: utf-8 -*-
"""d_gate_realdata_v1.py — D 门真实数据首跑（演示级）。

背景：D 门此前 BLOCKED 的结构性理由是"免费源无退市股状态"。2026-12-05 实测
akshare(东方财富源) 可拉取已退市股票完整历史（乐视网 300104 至 2020-07-20、
康得新 002450 至 2021-05-28），缺口打通。本脚本做**真实数据首跑演示**：
真实 A 股日线 + 含退市股股票池 + 模拟真实研究的参数扫描策略族 →
跑 fin_audit 审计链路（DSR/PBO/studentized SPA/N 单调性）。

定位声明：
 1. 这是 D 门**首跑演示**，不是 D 门销案——D1 六项回传（env hash/日历核验/
    累积曲线/eval_time.unit/区间边界/leak.count）不在本版。
 2. 真实数据快照 CSV 随仓入库（可复算来源）；akshare 拉取接口可能随时间
    微调（复权因子），故真实数据报告**不承诺**与工具链合成夹具同级的
    字节确定性——快照哈希记录在报告内作为该轮证据锚。
 3. 策略族是演示用的参数扫描（多重检验场景的现实缩影），不构成任何
    投资建议；审计读数只陈述证据强度。
"""
import json
import sys
import time
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]     # 仓库根（staging）
sys.path.insert(0, str(_REPO))                  # 确保用仓库当前版 fin_audit，
                                                # 不吃 site-packages 里的旧 editable 安装

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SNAP = HERE / "realdata_snapshot"
SNAP.mkdir(exist_ok=True)
OUT_JSON = HERE / "d_gate_realdata_v1_result.json"
OUT_MD = HERE / "d_gate_realdata_v1_report.md"

# ---------------- 股票池（14 正常 + 2 退市，防幸存者偏差） ----------------
STOCKS = {
    "600519": "贵州茅台", "600036": "招商银行", "000858": "五粮液",
    "601318": "中国平安", "000333": "美的集团", "600276": "恒瑞医药",
    "601888": "中国中免", "000002": "万科A", "600900": "长江电力",
    "002415": "海康威视", "601012": "隆基绿能", "300750": "宁德时代",
    "601398": "工商银行", "600030": "中信证券",
    "300104": "乐视网(退)", "002450": "康得新(退)",
}
START, END = "20180701", "20201231"
DELISTED = {"300104", "002450"}


def _sina_symbol(sym: str) -> str:
    return ("sh" if sym.startswith("6") else "sz") + sym


def fetch_snapshot():
    """拉取/复用日线快照（前复权）。主源东财 push2，限流时回退新浪源。

    限流纪律：东财 push2 对短时批量请求限流且重试会延长封禁——单次失败
    即回退新浪源（不同服务器），不硬磕东财；快照落盘后永不重拉。
    每股数据源记入 SOURCES（诚实台账：混源快照必须可区分）。
    """
    import akshare as ak
    frames, sources = {}, {}
    for sym, name in STOCKS.items():
        fp = SNAP / f"{sym}.csv"
        if fp.is_file():
            df = pd.read_csv(fp, parse_dates=["日期"])
            sources[sym] = "cache"
        else:
            try:
                df = ak.stock_zh_a_hist_em(symbol=sym, period="daily",
                                           start_date=START, end_date=END,
                                           adjust="qfq")
                sources[sym] = "eastmoney"
            except Exception as e:
                print(f"[fallback] {sym} 东财失败({type(e).__name__}) → 新浪源",
                      flush=True)
                time.sleep(2)
                df = ak.stock_zh_a_hist_sina(symbol=_sina_symbol(sym),
                                             start_date=START, end_date=END,
                                             adjust="qfq")
                df = df.rename(columns={"date": "日期"})
                sources[sym] = "sina"
            df["日期"] = pd.to_datetime(df["日期"])
            df.to_csv(fp, index=False)
            time.sleep(1.5)
        if "close" in df.columns:
            df = df.rename(columns={"close": "收盘"})   # 新浪源英文列名归一
        frames[sym] = df.set_index("日期")["收盘"].rename(sym)
    px = pd.concat(frames.values(), axis=1)
    px = px.loc[(px.index >= START) & (px.index <= END)].sort_index()
    return px, sources


# ---------------- 策略族（12 个，模拟真实参数扫描 = 多重检验场景） ----------------
# 实现纪律：信号 shift(1) 防前视；缺口纪律见 build_strategies docstring。
LOOKBACKS_TOP1 = [5, 10, 15, 20, 30, 40, 60]
LOOKBACKS_TOP3 = [10, 20]
LOOKBACKS_REV = [5, 20]


def build_strategies(px: pd.DataFrame):
    """逐日信号（shift(1) 防前视）→ 组合日收益。

    缺口纪律：选中股票当日无行情（退市/停牌）→ 该腿收益记 0 并计数，
    不静默丢列、不前向填充价格。
    """
    ret = px.pct_change(fill_method=None)
    T = len(px.index)
    ret_arr = ret.values
    out, gaps = {}, {}

    def run_topk(lb: int, k: int, reverse=False, name=""):
        daily = np.zeros(T)
        gap = 0
        sig = px.pct_change(lb, fill_method=None).shift(1).values   # (T, S) t 日可用信号
        for t in range(T):
            s = sig[t]
            ok = ~np.isnan(s)
            if ok.sum() < k:
                continue                       # 窗口未满，空仓
            cand = np.where(ok)[0]
            order = cand[np.argsort(s[cand])]
            sel = order[:k] if reverse else order[::-1][:k]
            leg = ret_arr[t, sel]
            nan = np.isnan(leg)
            gap += int(nan.sum())              # 选中退市/停牌 → 该腿记 0
            daily[t] = float(np.nanmean(np.where(nan, 0.0, leg)))
        return daily, gap

    for lb in LOOKBACKS_TOP1:
        out[f"mom{lb}_top1"], gaps[f"mom{lb}_top1"] = run_topk(lb, 1)
    for lb in LOOKBACKS_TOP3:
        out[f"mom{lb}_top3"], gaps[f"mom{lb}_top3"] = run_topk(lb, 3)
    for lb in LOOKBACKS_REV:
        out[f"rev{lb}_top1"], gaps[f"rev{lb}_top1"] = run_topk(lb, 1, reverse=True)
    out["bench_holdall"], gaps["bench_holdall"] = run_topk(len(px) // 2, len(STOCKS), name="bench") if False else \
        (ret.mean(axis=1, skipna=True).fillna(0.0).values, int(ret.isna().sum(axis=1).gt(0).sum()))
    return out, gaps


def main():
    from fin_audit.metrics import (dsr_report, pbo_report, spa_hansen_report,
                                   n_monotonicity)
    px, sources = fetch_snapshot()
    strat_ret, gaps = build_strategies(px)
    names = list(strat_ret)
    R = np.column_stack([strat_ret[n] for n in names])          # (T, S)
    RT = R.T                                                    # (S, T) 行=策略
    srs = RT.mean(axis=1) / RT.std(axis=1, ddof=1)

    # ---- 审计链路 ----
    bench_i = names.index("bench_holdall")
    dsr = dsr_report(RT, n_naive=len(names), cscv_rows=len(names))
    pbo = pbo_report(RT, S=4)
    spa = spa_hansen_report(R, benchmark_index=bench_i, reps=400)
    mono = n_monotonicity(list(srs))

    result = dict(
        schema="fin_audit_dgate_realdata_first_run/v1",
        date="2026-12-05",
        window=[START, END],
        n_stocks=len(STOCKS), delisted_stocks=sorted(DELISTED),
        snapshot_files=sorted(p.name for p in SNAP.glob("*.csv")),
        snapshot_sources=sources,
        snapshot_mixed_source_note=("快照为混合源（东财/新浪/缓存），每股来源见 "
                                    "snapshot_sources；两源对退市股端点交叉一致"
                                    "（300104 至 2020-07-20）"),
        strategies=names,
        sr_annualized={n: float(s * np.sqrt(244)) for n, s in zip(names, srs)},
        sr_daily={n: float(s) for n, s in zip(names, srs)},
        gap_days={n: int(g) for n, g in gaps.items()},
        gap_note=("缺口=选中股票当日无行情(退市/停牌)的腿数合计；收益记 0，"
                  "不前向填充、不静默丢列——幸存者偏差由含退市股池显式暴露"),
        audit=dict(
            dsr=dict(psr=dsr.psr, dsr_p_value=dsr.dsr_p_value, sr0=dsr.sr0,
                     observed_sr=dsr.observed_sr, n_naive=dsr.n_naive,
                     n_used=dsr.n_used_for_dsr),
            pbo=dict(pbo=pbo.pbo, n_combos=pbo.n_combos, S=pbo.S),
            spa_hansen=dict(lower=spa.lower, consistent=spa.consistent,
                            upper=spa.upper, benchmark_index=bench_i),
            n_monotonicity=mono,
        ),
        verdict_note=("真实数据首跑演示：全部读数只陈述证据强度；"
                      "D1 六项回传未做，D 门不因此销案"),
    )
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")

    lines = [
        "# D 门真实数据首跑报告（演示级 · v1 · 2026-12-05）", "",
        f"- 窗口：{START} ~ {END}（真实 A 股日线，前复权，akshare/东财源）",
        f"- 股票池：{len(STOCKS)} 只，**含 2 只已退市**（300104 乐视网、002450 康得新）——防幸存者偏差",
        f"- 策略族：{len(names)} 个（动量 7 档参数 + top3 两档 + 均值回复两档 + 等权基准）——参数扫描即多重检验场景", "",
        "## 审计读数（描述性，不构成投资建议）", "",
        f"- **DSR**：冠军策略 p = {dsr.dsr_p_value:.4f}（PSR={dsr.psr:.4f}），"
        f"SR₀(12 试验) = {dsr.sr0:.4f}/日，冠军日 SR = {dsr.observed_sr:.4f}",
        f"- **PBO**(S=4)：{pbo.pbo:.3f}（{pbo.n_combos} 组合）",
        f"- **SPA**(studentized, 三档)：lower={spa.lower:.3f} / consistent={spa.consistent:.3f} / upper={spa.upper:.3f}",
        f"- **N 单调性**：sr0 随 N 单调不减 = {mono['sr0_nondecreasing_for_N_gt1']}", "",
        "## 各策略年化夏普（真实数据）", "",
        "| 策略 | 日SR | 年化SR | 缺口腿数 |", "|---|---|---|---|",
    ]
    for n, s in zip(names, srs):
        lines.append(f"| {n} | {s:.4f} | {s*np.sqrt(244):.2f} | {gaps[n]} |")
    lines += ["", "## 边界", "",
              "- 本轮为真实数据**首跑演示**：D1 六项回传未做，D 门不销案；",
              "- 快照 CSV 已入仓（realdata_snapshot/），接口复跑可能因复权因子微调有差异；",
              "- 乐视网退市后的持仓缺口以 0 收益计入并逐策略披露（gap 列）。", ""]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
