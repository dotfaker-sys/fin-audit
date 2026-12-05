# -*- coding: utf-8 -*-
"""h1_montecarlo_v5.py — v5：真实拒绝集合 + 真实 FDP/Power 分离 + Clopper-Pearson 精确区间。

v5 变更（2026-12-05，外部审查第三阶段 + 勘误 E4 落地；预注册冻结参数与裁决规则逐字不动）：

1. ebh_reject 返回布尔拒绝矩阵 [R, G]（真实拒绝集合），不再只返回计数。
2. 真实 FDP：V = |拒绝 ∩ 真 null 流|（逐 run 精确定位），替换 v4 的
   V_r = min(nrej, n_null) 保守上界（勘误 E4：上界把 H0half 分子推满到
   n_null，产生 FDP≈0.999 伪影）。H0half 同步报 Power = |拒绝 ∩ 真策略流| / G_alt。
   - 一致性保证：H0all 时全部流为 null，V = nrej，mean_fdp 与 v4 同 seed 逐格一致
     （脚本内对照 h1_results_v4.json 断言，diff < 1e-9）。
3. Clopper-Pearson 精确二项区间（预注册 §口径回归：h1_prereg.md 声明的区间
   方法即 CP；v4 用正态近似属实现偏离）：
   - 违规率 p_viol = P(run FDP > alpha) 的 CP 95% 区间（补充审计读数，不改预注册裁决规则）
   - p_any_rej 的 CP 95% 区间
   - mean FDP 的正态 CI 保留（预注册 §4 裁决规则挂在它上，不回改口径）
4. 哨兵增补（勘误 E2 记档 L47 待办落地）：e-BH 阈值手算夹具——
   fail-closed 断言，抓"构造合法但公式错"的独立失效面。
5. 真实拒绝集合入档：每格逐流拒绝频率向量（H0all: [G]；H0half: null/alt 分段）
   + 拒绝数分布；主裁决格另存前 20 run 的拒绝矩阵供审计回放。

语义标注（勘误 E3 沿用）：Bp 格读数语义无效（数据违反条件对称，不在检验
null 内），仅作通胀观察，不作 FDR 失真证据。
"""
import json
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
OUT_TXT = HERE / "h1_results_v5.txt"
OUT_JSON = HERE / "h1_results_v5.json"
V4_JSON = HERE / "h1_results_v4.json"

# ---------------- 预注册冻结参数（字面，与 h1_prereg_v3.md §3 一致，不动） ----------------
ALPHA_MAIN, ALPHA_SUB = 0.05, 0.10
G_GRID = (8, 64)
N_MIN, N_MAX = 100, 1000
R_REPEATS = 2000
CHUNK = 250
SEED = 20261205
BETA_FACTOR = 0.6
RHO_AR = 0.3
GARCH_W, GARCH_A, GARCH_B = 0.05, 0.10, 0.85
TAIL_MIX_P, TAIL_MIX_S1, TAIL_MIX_S2 = 0.9, 0.5, 3.0
LAM = np.arange(-0.95, 0.96, 0.1)
N_LAM = LAM.size
assert N_LAM == 20, N_LAM
CAP_CLIP = 1e30

SIGMA_A = float(np.sqrt(TAIL_MIX_P * TAIL_MIX_S1**2 + (1 - TAIL_MIX_P) * TAIL_MIX_S2**2))
SIGMA_B = float(np.sqrt(BETA_FACTOR**2 + SIGMA_A**2))
SIGMA_BP = float(np.sqrt(1.0 / (1.0 - RHO_AR**2)))
DELTA_BY_SCEN = {"A": 0.5 * SIGMA_A, "B": 0.5 * SIGMA_B,
                 "Bp": 0.5 * SIGMA_BP, "C": 0.5 * SIGMA_A}


# ---------------- v5 新增：CP 精确区间 + e-BH 手算夹具 ----------------
def cp_interval(x, n, conf=0.95):
    """Clopper-Pearson 精确二项区间（h1_prereg.md 声明的口径）。"""
    a = 1.0 - conf
    lo = 0.0 if x == 0 else float(stats.beta.ppf(a / 2, x, n - x + 1))
    hi = 1.0 if x == n else float(stats.beta.ppf(1 - a / 2, x + 1, n - x))
    return lo, hi


def ebh_threshold_fixture():
    """e-BH 手算夹具（勘误 E2 记档 L47：哨兵必须钉住公式失效面）。

    用例 1：M=(2000,1,...,1), G=64, alpha=0.05
      k=1: thr=G/alpha=1280, cnt=1>=1 OK；k=2: thr=640, cnt=1<2 FAIL → k*=1,
      cut=1280, 拒绝 {E>=1280} = 仅第 1 流。
    用例 2：M=(1000,1000,1,...,1)（前 2 流 1000），G=64, alpha=0.05
      k=1: thr=1280, cnt=0<1 FAIL；k=2: thr=640, cnt=2>=2 OK；
      k=3: thr≈426.7, cnt=2<3 FAIL → k*=2, cut=640, 拒绝前 2 流。
      （该用例只有递减门槛 G/(alpha*k) 才能给 k*=2；递增方向公式给不出。）
    fail-closed：任一不符直接 AssertionError 终止全跑。
    """
    alpha, G = ALPHA_MAIN, 64
    thr = G / (alpha * np.arange(1, G + 1))

    def reject_mask(M_row):
        cnt = (M_row[:, None] >= thr[None, :]).sum(axis=0)
        ok = cnt >= np.arange(1, G + 1)
        ks = int((np.where(ok, np.arange(1, G + 1), 0)).max())
        cut = G / (alpha * ks) if ks > 0 else np.inf
        return M_row >= cut, ks, cut

    M1 = np.full(G, 1.0); M1[0] = 2000.0
    m1, ks1, cut1 = reject_mask(M1)
    assert ks1 == 1 and cut1 == 1280.0 and m1.sum() == 1 and m1[0], (ks1, cut1, m1.sum())

    M2 = np.full(G, 1.0); M2[0] = M2[1] = 1000.0
    m2, ks2, cut2 = reject_mask(M2)
    assert ks2 == 2 and abs(cut2 - 640.0) < 1e-9 and m2.sum() == 2 and m2[0] and m2[1], (ks2, cut2)
    return True


def tail_noise(rng, shape):
    pick = rng.random(shape) < TAIL_MIX_P
    return np.where(pick, rng.normal(0, TAIL_MIX_S1, shape), rng.normal(0, TAIL_MIX_S2, shape))


def gen_returns(scen, G, N, R, rng):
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
            base = tail_noise(rng, (m, G, N))
            leak = np.empty_like(base)
            leak[:, 0, :] = base[:, 0, :]
            for g in range(1, G):
                leak[:, g, : N - 1] = base[:, g - 1, 1:]
                leak[:, g, N - 1] = base[:, g - 1, 0]
            y = leak
        else:
            raise ValueError(scen)
        out[lo:hi] = y.astype(np.float32)
    return out


def eproc_paths(Y):
    R, G, N = Y.shape
    S = np.sign(Y).astype(np.float32)
    Mn = np.zeros((R, G, N), dtype=np.float32)
    for lam in LAM:
        cap = np.full((R, G), 1.0 / N_LAM, dtype=np.float32)
        for t in range(N):
            cap *= 1.0 + lam * S[:, :, t]
            np.minimum(cap, CAP_CLIP, out=cap)
            np.maximum(Mn[:, :, t], cap, out=Mn[:, :, t])
    return Mn


def stopping_tau(Mn, rule, rng):
    R, G, N = Mn.shape
    mx = Mn.max(axis=1)
    if rule == "S1":
        tau = np.full(R, N, dtype=np.int64)
    elif rule == "S2":
        tau = rng.integers(N_MIN, N_MAX + 1, size=R)
    elif rule == "S3":
        thresh = 1.0 / ALPHA_MAIN
        hit = mx >= thresh
        hit[:, : N_MIN - 1] = False
        has = hit.any(axis=1)
        tau = np.where(has, hit.argmax(axis=1) + 1, N)
    else:
        raise ValueError(rule)
    idx = tau - 1
    rows = np.arange(R)
    return tau, Mn[rows, :, idx]


def ebh_reject(M_tau, alpha, G):
    """e-BH（Wang & Ramdas 2022；勘误 E2 修订版，公式同 v4 终版）。

    v5 变更：返回布尔拒绝矩阵 [R, G]（真实拒绝集合），供真实 V 定位与审计回放。
    """
    ks_arr = np.arange(1, G + 1)
    thr = G / (alpha * ks_arr)
    cnt = (M_tau[:, None, :] >= thr[None, :, None]).sum(axis=2)
    ok = cnt >= ks_arr[None, :]
    ks = np.where(ok, ks_arr, 0).max(axis=1)
    cut = np.where(ks > 0, G / (alpha * np.maximum(ks, 1)), np.inf)[:, None]
    return M_tau >= cut


def run_cell(scen, rule, G, rng, partial_h0=False, keep_samples=False):
    Y = gen_returns(scen, G, N_MAX, R_REPEATS, rng)
    half = G // 2
    if partial_h0:
        Y[:, half:, :] += DELTA_BY_SCEN[scen]
    Mn = eproc_paths(Y)
    tau, M_tau = stopping_tau(Mn, rule, rng)
    rej = ebh_reject(M_tau, ALPHA_MAIN, G)            # [R, G] bool — 真实拒绝集合
    if partial_h0:
        null_mask = np.zeros(G, dtype=bool); null_mask[:half] = True
    else:
        null_mask = np.ones(G, dtype=bool)
    V = (rej & null_mask).sum(axis=1).astype(np.float64)   # 真实假发现数（逐 run 定位）
    TP = (rej & ~null_mask).sum(axis=1).astype(np.float64)
    nrej = rej.sum(axis=1).astype(np.float64)
    fdp = V / np.maximum(nrej, 1)
    n_alt = G - int(null_mask.sum())
    power = float((TP / n_alt).mean()) if n_alt > 0 else float("nan")  # H0half 才有定义
    viol = (fdp > ALPHA_MAIN).astype(float)
    viol_cp = cp_interval(int(viol.sum()), len(viol))
    anyrej_cp = cp_interval(int((nrej > 0).sum()), len(nrej))
    r = {
        "mean_fdp": float(fdp.mean()),
        "se_fdp": float(fdp.std(ddof=1) / np.sqrt(len(fdp))),
        "ci_lo": float(fdp.mean() - 1.96 * fdp.std(ddof=1) / np.sqrt(len(fdp))),
        "ci_hi": float(fdp.mean() + 1.96 * fdp.std(ddof=1) / np.sqrt(len(fdp))),
        "viol_rate": float(viol.mean()),
        "viol_cp_lo": viol_cp[0], "viol_cp_hi": viol_cp[1],
        "p_any_rej": float((nrej > 0).mean()),
        "anyrej_cp_lo": anyrej_cp[0], "anyrej_cp_hi": anyrej_cp[1],
        "mean_V_true": float(V.mean()),
        "mean_power": float(power),
        "mean_nrej": float(nrej.mean()),
        "mean_tau": float(tau.mean()),
        "stop_before_max_frac": float((tau < N_MAX).mean()),
        "freq_rej_null": [float(x) for x in rej[:, null_mask].mean(axis=0)],
        "rej_count_hist": {str(k): int(v) for k, v in
                           zip(*np.unique(nrej.astype(int), return_counts=True))},
    }
    if partial_h0:
        r["freq_rej_alt"] = [float(x) for x in rej[:, ~null_mask].mean(axis=0)]
    if keep_samples:
        r["sample_rej_sets"] = rej[:20].astype(np.int8).tolist()  # 审计回放：前 20 run
    return r


def fmt_row(cell, r):
    ci = "[{:.4f},{:.4f}]".format(r["ci_lo"], r["ci_hi"])
    vcp = "CP[{:.3f},{:.3f}]".format(r["viol_cp_lo"], r["viol_cp_hi"])
    pw = "-" if np.isnan(r["mean_power"]) else "{:.3f}".format(r["mean_power"])
    return "{:<28}{:>9.4f}{:>20}{:>9.3f}{:>16}{:>8}{:>9.1f}".format(
        cell, r["mean_fdp"], ci, r["viol_rate"], vcp, pw, r["mean_tau"])


def main():
    assert ebh_threshold_fixture(), "e-BH 手算夹具失败"
    v4 = json.loads(V4_JSON.read_text(encoding="utf-8"))
    v4_map = {r["cell"]: r for r in v4}

    rng_master = np.random.default_rng(SEED)
    lines, results = [], []
    verdict_cell = None
    lines.append("H1 v5 — 真实拒绝集合 + 真实 FDP/Power 分离 + Clopper-Pearson 精确区间")
    lines.append(f"alpha={ALPHA_MAIN}(main)/{ALPHA_SUB}(sub) G={list(G_GRID)} N=[{N_MIN},{N_MAX}] "
                 f"R={R_REPEATS} seed={SEED} |Λ|={N_LAM} 构造=sign-betting(1+λ·sign(Y))")
    lines.append("变更：E4 根治（真实 V 逐 run 定位，弃 min 上界）；CP 区间（预注册口径回归）；"
                 "e-BH 手算夹具（哨兵第二失效面）；预注册冻结参数与裁决规则逐字不动")
    lines.append("E3 语义标注沿用：Bp 格读数语义无效，仅作通胀观察")
    lines.append("")
    lines.append(f"{'cell':<28}{'meanFDP':>9}{'CI95':>20}{'violRate':>9}{'violCP95':>16}{'power':>8}{'meanTau':>9}")
    for scen in ("A", "B", "Bp", "C"):
        for G in G_GRID:
            for rule in ("S1", "S2", "S3"):
                rng = np.random.default_rng(rng_master.integers(0, 2**63 - 1))
                cell = f"{scen}|{rule}|G={G}|H0all"
                keep = (scen, rule, G) == ("C", "S3", 64)
                r = run_cell(scen, rule, G, rng, partial_h0=False, keep_samples=keep)
                r.update(cell=cell, partial_h0=False)
                # v4 一致性对照：H0all 全 null → V=nrej → mean_fdp 必须逐格一致
                ref = v4_map[cell]["mean_fdp"]
                d = abs(r["mean_fdp"] - ref)
                assert d < 1e-9, f"{cell}: v5={r['mean_fdp']} vs v4={ref} 不一致"
                results.append(r)
                lines.append(fmt_row(cell, r))
                if keep:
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
    lines.append("")
    lines.append("H0half 读数说明（E4 根治后语义）：meanFDP=真实假发现占比（逐 run 定位"
                 "拒绝∩null），power=真策略流被拒比例；v4 的 FDP≈0.999 上界伪影不复存在")
    # ---- 预注册 §4 裁决（规则不动） ----
    H_G = {8: sum(1 / i for i in range(1, 9)), 64: sum(1 / i for i in range(1, 65))}
    lines.append(f"上界对照 α·H_G：G=8 → {ALPHA_MAIN*H_G[8]:.4f}；G=64 → {ALPHA_MAIN*H_G[64]:.4f}")
    if verdict_cell is not None:
        lo = verdict_cell["ci_lo"]
        verdict = "失真坐实（CI 下界 > alpha）" if lo > ALPHA_MAIN else \
            "未击穿控制（CI 下界 <= alpha）— null result 入档"
        lines.append(f"主裁决 场景C|S3|G=64: mean={verdict_cell['mean_fdp']:.4f} "
                     f"CI=[{verdict_cell['ci_lo']:.4f},{verdict_cell['ci_hi']:.4f}] → {verdict}")
        lines.append(f"  补充审计读数（不参与预注册裁决）：violRate={verdict_cell['viol_rate']:.4f} "
                     f"CP95=[{verdict_cell['viol_cp_lo']:.4f},{verdict_cell['viol_cp_hi']:.4f}]；"
                     f"逐流拒绝频率前3流={verdict_cell['freq_rej_null'][:3]}")
    # ---- 哨兵（v4 规则保留 + 手算夹具已在 main 开头 fail-closed 断言） ----
    sent = [r for r in results if r["cell"].startswith("A|S1|")]
    ok_sent = all(r["ci_hi"] <= ALPHA_MAIN * 1.5 for r in sent)
    sent_mean = ", ".join("{:.4f}".format(r["mean_fdp"]) for r in sent)
    sent_hi = ", ".join("{:.4f}".format(r["ci_hi"]) for r in sent)
    lines.append(f"哨兵 A|S1（两 G 档，CI上界≤{ALPHA_MAIN*1.5:.3f}）：mean=[{sent_mean}] ci_hi=[{sent_hi}]"
                 f" → {'PASS' if ok_sent else 'FAIL（实现有 bug，按预注册 §4 先修实现）'}")
    lines.append("e-BH 手算夹具（M=(2000,1..)/G=64→cut=1280 拒 1 流；M=(1000,1000,1..)→cut=640 拒 2 流）："
                 "PASS（fail-closed，失败即中止）")
    OUT_TXT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    OUT_JSON.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
