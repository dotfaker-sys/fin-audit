# -*- coding: utf-8 -*-
"""h1_montecarlo_v4.py — 勘误版 E2：修复 e-BH 公式（v3 全部 FDP 结论作废）。

勘误 E2（2026-12-05，外部对拍触发）：v3 的 ebh_reject 双重公式错误——
  k* 判定用了 E_(k) >= k·alpha/G（门槛递增方向），cut 用了 k*/(alpha·G)。
  错误 cut 在 ks=G 时恰等于 1/alpha，与 S3 停止阈值重合 → 停止即拒绝，
  多重性惩罚完全失效。v3 全部 FDP 结论（含主裁决 C|S3|G=64=0.3475）作废，
  测的是错误实现而非 stopped e-BH；v3 脚本与结果保留作错误实现存证，不回改。
  正确定义（Wang & Ramdas 2022, arXiv:2009.02824）：k* = max{k: #{i: E_i >=
  G/(alpha*k)} >= k}，拒绝 {E_i >= G/(alpha*k*)}——门槛 G/(alpha*k) 随 k 递减
  （k=1 -> G/alpha，k=G -> 1/alpha）。
  【v4 修订记录】v4 初版又误写为 k·G/alpha（仍是递增方向，双重乌龙），经
  原文定义核对后本版修正为 G/(alpha*k)。同轮核对确认：包内 fin_audit/ebh.py
  为正确实现（测试阈值 K/(alpha*k) 与原文一致），93 项测试与真实数据首跑
  的 e-BH 读数不受本次勘误影响。
发现路径：arXiv:2502.08539 原文核对（定理对齐预检）→ 表面冲突 → 倒查实现
  → 抓出公式错误。哨兵夹具未捕获（哨兵钉构造合法性，阈值公式在盲区外）
  ——入抓错案例集；教训：S4 当时对拍的是定理陈述层，未对拍到定义/实现层。

语义标注（勘误 E3）：场景 Bp（AR(1)+GARCH）的 H0all 数据满足边际对称
  （中位数=0）但违反条件对称（E[sign(Y_t)|F_{t-1}] != 0），而 sign-betting
  押注的 null 是条件对称 → Bp 格子的 FDP 读数语义无效（数据不在检验 null
  内）。Bp 读数仅作"条件对称违反下的通胀观察"，不作为 FDR 失真证据。

其余：修复仅限 ebh_reject；预注册 v3 冻结参数（§3）逐字不动；
  S3 停止规则、场景 A/B/Bp/C 生成过程、哨兵、partial-h0 副判据均与 v3 一致。
"""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT_TXT = HERE / "h1_results_v4.txt"
OUT_JSON = HERE / "h1_results_v4.json"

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
    """e-BH（Wang & Ramdas 2022, arXiv:2009.02824 定义；勘误 E2 修订版）：
    k* = max{k: #{i: E_i >= G/(alpha*k)} >= k}，拒绝 {M >= G/(alpha*k*)}。
    门槛 G/(alpha*k) 随 k 递减（k=1 -> G/alpha；k=G -> 1/alpha）。"""
    ks_arr = np.arange(1, G + 1)
    thr = G / (alpha * ks_arr)
    cnt = (M_tau[:, None, :] >= thr[None, :, None]).sum(axis=2)
    ok = cnt >= ks_arr[None, :]
    ks = np.where(ok, ks_arr, 0).max(axis=1)
    cut = np.where(ks > 0, G / (alpha * np.maximum(ks, 1)), np.inf)[:, None]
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
    lines.append("H1 候选 A v4 — e-BH 公式勘误 E2 修订版（冻结参数同 v3；v3 FDP 结论作废）")
    lines.append(f"alpha={ALPHA_MAIN}(main)/{ALPHA_SUB}(sub) G={list(G_GRID)} N=[{N_MIN},{N_MAX}] "
                 f"R={R_REPEATS} seed={SEED} |Λ|={N_LAM} 构造=sign-betting(1+λ·sign(Y))")
    lines.append("实现注记见 docstring（勘误 E2: e-BH G/(alpha*k) 定义修复；E3: Bp 读数语义无效标注）")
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
