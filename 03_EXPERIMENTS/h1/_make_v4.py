# -*- coding: utf-8 -*-
"""从 v3 生成 v4 最终版：E2 勘误（e-BH 正确定义）+ E3 语义标注。干净重写，无补丁。"""
import ast
from pathlib import Path

HERE = Path(__file__).resolve().parent
src = (HERE / "h1_montecarlo_v3.py").read_text(encoding="utf-8")

# --- 1) 替换 docstring（截取到闭合三引号）---
i0 = src.index('"""')
i1 = src.index('"""', i0 + 3) + 3
new_head = '''"""h1_montecarlo_v4.py — 勘误版 E2：修复 e-BH 公式（v3 全部 FDP 结论作废）。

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
"""'''
src = src[:i0] + new_head + src[i1:]

# --- 2) 整体替换 ebh_reject（按函数体精确匹配 v3 原文，v3 中它位于 stopping_tau 之后）---
old_fn = '''def ebh_reject(M_tau, alpha, G):
    """e-BH step-up：k* = max{k: E_(k) >= k/(αG)}，拒绝 {M >= k*/(αG)}。"""
    desc = np.sort(M_tau, axis=1)[:, ::-1]
    thr = alpha * np.arange(1, G + 1) / G
    ok = desc >= thr[None, :]
    ks = np.where(ok, np.arange(1, G + 1)[None, :], 0).max(axis=1)   # [R]
    cut = np.where(ks > 0, ks / (alpha * G), np.inf)[:, None]
    return (M_tau >= cut).sum(axis=1)        # 拒绝数 |R|'''
new_fn = '''def ebh_reject(M_tau, alpha, G):
    """e-BH（Wang & Ramdas 2022, arXiv:2009.02824 定义；勘误 E2 修订版）：
    k* = max{k: #{i: E_i >= G/(alpha*k)} >= k}，拒绝 {M >= G/(alpha*k*)}。
    门槛 G/(alpha*k) 随 k 递减（k=1 -> G/alpha；k=G -> 1/alpha）。"""
    ks_arr = np.arange(1, G + 1)
    thr = G / (alpha * ks_arr)
    cnt = (M_tau[:, None, :] >= thr[None, :, None]).sum(axis=2)
    ok = cnt >= ks_arr[None, :]
    ks = np.where(ok, ks_arr, 0).max(axis=1)
    cut = np.where(ks > 0, G / (alpha * np.maximum(ks, 1)), np.inf)[:, None]
    return (M_tau >= cut).sum(axis=1)        # 拒绝数 |R|'''
assert old_fn in src, "v3 ebh_reject 未匹配"
src = src.replace(old_fn, new_fn)

# --- 3) 输出文件名与报告行 ---
src = src.replace('OUT_TXT = HERE / "h1_results_v3.txt"', 'OUT_TXT = HERE / "h1_results_v4.txt"')
src = src.replace('OUT_JSON = HERE / "h1_results_v3.json"', 'OUT_JSON = HERE / "h1_results_v4.json"')
src = src.replace(
    'lines.append("H1 候选 A v3 — stopped e-BH 金融回测场景 FDR 实测（按 h1_prereg_v3.md 冻结参数）")',
    'lines.append("H1 候选 A v4 — e-BH 公式勘误 E2 修订版（冻结参数同 v3；v3 FDP 结论作废）")')
src = src.replace(
    'lines.append("实现注记 1/2/3 见脚本 docstring（S3 档=首次越 1/α 即停；场景 C 链式泄露）")',
    'lines.append("实现注记见 docstring（勘误 E2: e-BH G/(alpha*k) 定义修复；E3: Bp 读数语义无效标注）")')

ast.parse(src)
out = HERE / "h1_montecarlo_v4.py"
out.write_text(src, encoding="utf-8", newline="\n")
print("v4 final written:", len(src), "chars, syntax OK")
