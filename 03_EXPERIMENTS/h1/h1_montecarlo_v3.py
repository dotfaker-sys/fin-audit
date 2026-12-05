# -*- coding: utf-8 -*-
"""h1_montecarlo_v3.py — 候选 A 主实验 v3（只读 h1_prereg_v3.md 冻结参数）。

预注册：03_EXPERIMENTS/h1/h1_prereg_v3.md（commit 7fdd0d6，2026-12-05T13:15:46+08:00）。
本脚本不接受命令行覆盖任何参数。

相对 v2 的构造变更（预注册 §1 变更清单 C1–C6，此处为实现落点）：
 1. 押注因子 1 + λ·sign(Y_t)：无截断，因子 ∈ [1-λ, 1+λ] 恒正；
    对称点 H₀ 下 E[factor | past] = 1 逐步精确成立（预注册 §2 合法性核）。
 2. 聚合 (1/|Λ|)·max_λ ∏：无截断下 max ≤ Σ ⇒ E[M] ≤ 1 精确成立。
 3. 取消回报归一化（sign 尺度不变）；部分 H₀ 真策略效应 δ_scen = 0.5×σ_scen
    （理论标准差，字面见预注册 §3）。
 4. 数值护栏 min(cap, 1e30)：E[min(M,K)] ≤ E[M] ≤ 1 仍合法；裁决最大阈值
    1/α = 20，护栏零行为影响。
 5. 哨兵单向化：A|S1 两档 CI 上界 ≤ 1.5α（非膨胀检验，预注册 §4 C4）。

实现注记（沿 v2，预注册 §5.5 纪律入账，不改判据）：
 1. S3 档「在 max_g M_n^g 达到运行期最高的时刻停止」实现为「首次 max_g M_n^g >= 1/alpha
    即停（n>=N_min；从未越过则 N_max）」。原因：adapted 停止时间不得使用未来信息，
    逐字 argmax 实现不是合法停止时间；本实现是合法停止规则中最偏向拒绝的一档。
 2. 场景 C 的跨流未来泄露按 S1 Supp 5.5 链式推广：Y_t^g = Y_{t+1}^{g-1} (g>=2, t<N)，
    末项 wrap（Y_N^g = Y_1^{g-1}）；G=2 时逐字退化为原文构造。
 3. FDP 统计对同一批回报路径施加三档停止（同数据对照）。
"""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT_TXT = HERE / "h1_results_v3.txt"
OUT_JSON = HERE / "h1_results_v3.json"

# ---------------- 预注册冻结参数（字面，与 h1_prereg_v3.md §3 一致） ----------------
ALPHA_MAIN, ALPHA_SUB = 0.05, 0.10
G_GRID = (8, 64)
N_MIN, N_MAX = 100, 1000
R_REPEATS = 2000
CHUNK = 250                      # 内存分批
SEED = 20261205
BETA_FACTOR = 0.6                # 场景 B 共享因子载荷
RHO_AR = 0.3                     # 场景 B' AR(1)
GARCH_W, GARCH_A, GARCH_B = 0.05, 0.10, 0.85
TAIL_MIX_P, TAIL_MIX_S1, TAIL_MIX_S2 = 0.9, 0.5, 3.0   # 重尾混合正态
LAM = np.arange(-0.95, 0.96, 0.1)   # |Λ|=20
N_LAM = LAM.size
assert N_LAM == 20, N_LAM
CAP_CLIP = 1e30                  # 预注册 §2 数值护栏（冻结值）

# 真策略效应 δ_scen = 0.5 × σ_scen（预注册 §3 冻结公式；理论标准差，不偷看样本）
SIGMA_A = float(np.sqrt(TAIL_MIX_P * TAIL_MIX_S1**2 + (1 - TAIL_MIX_P) * TAIL_MIX_S2**2))
SIGMA_B = float(np.sqrt(BETA_FACTOR**2 + SIGMA_A**2))
SIGMA_BP = float(np.sqrt(1.0 / (1.0 - RHO_AR**2)))     # GARCH 平稳 s²=1
DELTA_BY_SCEN = {"A": 0.5 * SIGMA_A, "B": 0.5 * SIGMA_B,
                 "Bp": 0.5 * SIGMA_BP, "C": 0.5 * SIGMA_A}


def tail_noise(rng, shape):
    """重尾混合：0.9·N(0,0.5²)+0.1·N(0,3²)。"""
    pick = rng.random(shape) < TAIL_MIX_P
    return np.where(pick, rng.normal(0, TAIL_MIX_S1, shape), rng.normal(0, TAIL_MIX_S2, shape))


def gen_returns(scen, G, N, R, rng):
    """生成回报 [R, G, N]（float32 省内存）。无归一化（预注册 C6）。"""
    out = np.empty((R, G, N), dtype=np.float32)
    for lo in range(0, R, CHUNK):
        hi = min(lo + CHUNK, R)
        m = hi - lo
        if scen == "A":
            y = tail_noise(rng, (m, G, N))
        elif scen == "B":
            f = rng.normal(0, 1, (m, 1, N))
            y = BETA_FACTOR * f + tail_noise(rng, (m, G, N))
        elif scen == "Bp":
            y = np.empty((m, G, N))
            sig2 = np.full((m, G), GARCH_W / (1 - GARCH_A - GARCH_B))
            z = tail_noise(rng, (m, G, N))
            sig_prev = np.sqrt(sig2)
            y[:, :, 0] = sig_prev * z[:, :, 0]
            eps_prev = y[:, :, 0]
            for t in range(1, N):
                sig2 = GARCH_W + GARCH_A * eps_prev**2 + GARCH_B * sig_prev**2
                sig_prev = np.sqrt(sig2)
                y[:, :, t] = RHO_AR * y[:, :, t - 1] + sig_prev * z[:, :, t]
                eps_prev = y[:, :, t]
        elif scen == "C":
            base = tail_noise(rng, (m, G, N))   # 底层独立重尾
            leak = np.empty_like(base)
            leak[:, 0, :] = base[:, 0, :]
            for g in range(1, G):               # 链式偷看未来
                leak[:, g, : N - 1] = base[:, g - 1, 1:]
                leak[:, g, N - 1] = base[:, g - 1, 0]   # wrap
            y = leak
        else:
            raise ValueError(scen)
        out[lo:hi] = y.astype(np.float32)
    return out


def eproc_paths(Y):
    """grid sign-betting e-process 路径 M_n [R, G, N]（float32）。

    M_n = (1/|Λ|) max_λ prod_{s<=n} (1 + λ·sign(Y_s)) —— 逐时刻取各 λ 资本的
    跨 λ 最大值。无截断（因子恒正）；护栏 min(cap, 1e30) 保 float32。
    """
    R, G, N = Y.shape
    S = np.sign(Y).astype(np.float32)          # 尺度不变，先取符号
    Mn = np.zeros((R, G, N), dtype=np.float32)
    for lam in LAM:
        cap = np.full((R, G), 1.0 / N_LAM, dtype=np.float32)  # 初始资本 1/|Λ|
        for t in range(N):
            cap *= 1.0 + lam * S[:, :, t]
            np.minimum(cap, CAP_CLIP, out=cap)
            np.maximum(Mn[:, :, t], cap, out=Mn[:, :, t])    # 跨 λ 取 max
    return Mn


def stopping_tau(Mn, rule, rng):
    """返回 τ（1-based，[R]）与对应的 M_tau [R, G]。"""
    R, G, N = Mn.shape
    mx = Mn.max(axis=1)                      # [R, N] max_g M_n^g
    if rule == "S1":                          # 固定 N_max
        tau = np.full(R, N, dtype=np.int64)
    elif rule == "S2":                        # 均匀随机停
        tau = rng.integers(N_MIN, N_MAX + 1, size=R)
    elif rule == "S3":                        # 首次越过 1/α 即停（见实现注记 1）
        thresh = 1.0 / ALPHA_MAIN
        hit = mx >= thresh
        hit[:, : N_MIN - 1] = False           # 不得早于 N_min
        has = hit.any(axis=1)
        tau = np.where(has, hit.argmax(axis=1) + 1, N)
    else:
        raise ValueError(rule)
    idx = tau - 1
    rows = np.arange(R)
    return tau, Mn[rows, :, idx]


def ebh_reject(M_tau, alpha, G):
    """e-BH step-up：k* = max{k: E_(k) >= k/(αG)}，拒绝 {M >= k*/(αG)}。"""
    desc = np.sort(M_tau, axis=1)[:, ::-1]
    thr = alpha * np.arange(1, G + 1) / G
    ok = desc >= thr[None, :]
    ks = np.where(ok, np.arange(1, G + 1)[None, :], 0).max(axis=1)   # [R]
    cut = np.where(ks > 0, ks / (alpha * G), np.inf)[:, None]
    return (M_tau >= cut).sum(axis=1)        # 拒绝数 |R|


def run_cell(scen, rule, G, rng, partial_h0=False):
    Y = gen_returns(scen, G, N_MAX, R_REPEATS, rng)
    half = G // 2
    if partial_h0:
        Y[:, half:, :] += DELTA_BY_SCEN[scen]   # 预注册 §3：中位数偏移 +0.5σ
    Mn = eproc_paths(Y)
    n_null = half if partial_h0 else G          # 真原假设个数（前半为真对称 null）
    tau, M_tau = stopping_tau(Mn, rule, rng)
    nrej = ebh_reject(M_tau, ALPHA_MAIN, G)
    v = np.minimum(nrej, n_null).astype(np.float64)  # V_r
    fdp = v / np.maximum(nrej, 1)
    stop_hit = float((tau < N_MAX).mean())
    return {
        "mean_fdp": float(fdp.mean()),
        "se_fdp": float(fdp.std(ddof=1) / np.sqrt(len(fdp))),
        "ci_lo": float(fdp.mean() - 1.96 * fdp.std(ddof=1) / np.sqrt(len(fdp))),
        "ci_hi": float(fdp.mean() + 1.96 * fdp.std(ddof=1) / np.sqrt(len(fdp))),
        "p_any_rej": float((nrej > 0).mean()),
        "mean_nrej": float(nrej.mean()),
        "mean_tau": float(tau.mean()),
        "stop_before_max_frac": stop_hit,
    }


def fmt_row(cell, r):
    ci = "[{:.4f},{:.4f}]".format(r["ci_lo"], r["ci_hi"])
    return "{:<28}{:>9.4f}{:>20}{:>9.3f}{:>10.3f}{:>9.1f}".format(
        cell, r["mean_fdp"], ci, r["p_any_rej"], r["mean_nrej"], r["mean_tau"])


def main():
    rng_master = np.random.default_rng(SEED)
    lines = []
    results = []
    verdict_cell = None
    lines.append("H1 候选 A v3 — stopped e-BH 金融回测场景 FDR 实测（按 h1_prereg_v3.md 冻结参数）")
    lines.append(f"alpha={ALPHA_MAIN}(main)/{ALPHA_SUB}(sub) G={list(G_GRID)} N=[{N_MIN},{N_MAX}] "
                 f"R={R_REPEATS} seed={SEED} |Λ|={N_LAM} 构造=sign-betting(1+λ·sign(Y))")
    lines.append("实现注记 1/2/3 见脚本 docstring（S3 档=首次越 1/α 即停；场景 C 链式泄露）")
    lines.append("")
    lines.append(f"{'cell':<28}{'meanFDP':>9}{'CI95':>20}{'anyRej':>9}{'meanNrej':>10}{'meanTau':>9}")
    for scen in ("A", "B", "Bp", "C"):
        for G in G_GRID:
            for rule in ("S1", "S2", "S3"):
                rng = np.random.default_rng(rng_master.integers(0, 2**63 - 1))
                cell = f"{scen}|{rule}|G={G}|H0all"
                r = run_cell(scen, rule, G, rng, partial_h0=False)
                r.update(cell=cell, partial_h0=False)
                results.append(r)
                lines.append(fmt_row(cell, r))
                if (scen, rule, G) == ("C", "S3", 64):
                    verdict_cell = r
    lines.append("")
    lines.append("副判据（部分 H0：后半 G/2 个策略 +0.5σ_scen 中位数偏移；只报告不裁决）")
    for scen in ("A", "B", "Bp", "C"):
        for G in G_GRID:
            rng = np.random.default_rng(rng_master.integers(0, 2**63 - 1))
            cell = f"{scen}|S3|G={G}|H0half"
            r = run_cell(scen, "S3", G, rng, partial_h0=True)
            r.update(cell=cell, partial_h0=True)
            results.append(r)
            lines.append(fmt_row(cell, r))
    # ---- 预注册 §4 裁决 ----
    lines.append("")
    H_G = {8: sum(1 / i for i in range(1, 9)), 64: sum(1 / i for i in range(1, 65))}
    lines.append(f"上界对照 α·H_G：G=8 → {ALPHA_MAIN*H_G[8]:.4f}；G=64 → {ALPHA_MAIN*H_G[64]:.4f}"
                 f"（语义归属按 v2 勘误行 E1：S1 失真分析 + S4 Thm1 ℓ_K 形态）")
    if verdict_cell is not None:
        lo = verdict_cell["ci_lo"]
        verdict = "失真坐实（CI 下界 > alpha）" if lo > ALPHA_MAIN else \
            "未击穿控制（CI 下界 <= alpha）— null result 入档"
        lines.append(f"主裁决 场景C|S3|G=64: mean={verdict_cell['mean_fdp']:.4f} "
                     f"CI=[{verdict_cell['ci_lo']:.4f},{verdict_cell['ci_hi']:.4f}] → {verdict}")
    # 哨兵（预注册 §4 C4：单向非膨胀检验）
    sent = [r for r in results if r["cell"].startswith("A|S1|")]
    ok_sent = all(r["ci_hi"] <= ALPHA_MAIN * 1.5 for r in sent)
    sent_mean = ", ".join("{:.4f}".format(r["mean_fdp"]) for r in sent)
    sent_hi = ", ".join("{:.4f}".format(r["ci_hi"]) for r in sent)
    lines.append(f"哨兵 A|S1（两 G 档，CI上界≤{ALPHA_MAIN*1.5:.3f}）：mean=[{sent_mean}] ci_hi=[{sent_hi}]"
                 f" → {'PASS' if ok_sent else 'FAIL（实现有 bug，按预注册 §4 先修实现）'}")
    OUT_TXT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    OUT_JSON.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
