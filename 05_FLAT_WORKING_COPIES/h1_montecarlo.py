# --- 阶段一止血: 锚定包根, 不依赖 CWD ---
import sys as _sys, pathlib as _pl
_HERE = _pl.Path(__file__).resolve()
_ROOT = next((q for q in (_HERE, *_HERE.parents)
              if (q / "pyproject.toml").is_file() and (q / "fin_audit" / "_paths.py").is_file()), None)
if _ROOT is None:
    raise RuntimeError("找不到 fin_audit 包根 (pyproject.toml)")
_sys.path.insert(0, str(_ROOT))
from fin_audit._paths import artifact, out_path
# --- 止血结束 ---

# H1 全 H0 多流 Monte Carlo — 只读 h1_config.json，不接受命令行覆盖
# 口径: coverage_v1_6.md §4 B/D/E/G ; 预注册: h1_prereg.md ; 样本量: h1_samplesize.py
import json, math
import numpy as np
from scipy.stats import beta

cfg=json.load(open(out_path(__file__,'h1_config.json'),encoding='utf-8'))
alpha=cfg['alpha']; p0=cfg['p0']; pdesign=cfg['p_design']; delta=cfg['delta']
N=cfg['N']; G=cfg['G']; T=cfg['T_max']; rho=cfg['rho']; lam=cfg['lambda_']
MASTER=cfg['master_seed']; lo=cfg['cp_lower_tail']; hi=cfg['cp_upper_tail']
c=rho/(rho+math.sqrt(1-rho*rho)); d=math.sqrt(1-rho*rho)/(rho+math.sqrt(1-rho*rho))
assert 0<rho<1 and c>0 and d>0 and abs(c+d-1)<1e-12

def ebh_k(E):
    s=np.sort(np.asarray(E,float))[::-1]
    thr=G/(alpha*np.arange(1,G+1))
    ok=s>=thr
    return int(np.nonzero(ok)[0].max()+1) if ok.any() else 0

def cp(k,n):
    L=0.0 if k==0 else float(beta.ppf(lo,k,n-k+1))
    U=1.0 if k>=n else float(beta.ppf(hi,k+1,n-k))
    return L,U

def verdict(L,U):
    if L>p0: return '支持 H1^MC (L > p_0)'
    if U<=alpha: return '证伪超标 / FDR 控制目标成立 (U <= alpha)'
    return 'UNCERTAIN'

RB=np.zeros(N,dtype=np.int8)      # 实验 B: 首次 e-BH 非空拒绝
RC=np.zeros(N,dtype=np.int8)      # 对照 C: 确定性停时 T_max 末端一次性 e-BH
TAU_B=np.zeros(N,dtype=np.int32)  # 停止时刻 (0 = 从未拒绝)
mtau=[]; xs=[]; zs=[]; xprevz=[]; mult_min=1.0

for j in range(N):
    rng=np.random.default_rng(MASTER+j)
    Z=2*rng.integers(0,2,size=T).astype(float)-1.0            # Z_0..Z_{T-1}
    E=2*rng.integers(0,2,size=(T,G)).astype(float)-1.0         # eps_{t+1}^i
    X=c*Z[:,None]+d*E                                           # X_{t+1}^i, t=0..T-1
    xs.append(X.ravel()); zs.append(np.repeat(Z,G))
    # 本地历史代理: 上一期共同因子 Z_{t-1} (t>=1)
    xprevz.append(X[1:].ravel());
    mult_min=min(mult_min,float((1+lam*X).min()))

    M=np.ones(G)
    # 实验 A: tau = 1 if Z_0=+1 else 0
    M1=1.0+lam*X[0]
    mtau.extend(M1.tolist() if Z[0]>0 else [1.0]*G)

    rows=[np.ones(G)]                                           # M_0
    for t in range(T):
        M=M*(1+lam*X[t]); rows.append(M.copy())
    MM=np.array(rows)                                           # (T+1, G): M_0..M_T

    # 实验 B: 逐 t=1..T, 首次 e-BH 拒绝集非空即停
    for t in range(1,T+1):
        if ebh_k(MM[t])>0:
            RB[j]=1; TAU_B[j]=t; break
    # 对照 C: 只在末端跑一次
    RC[j]=1 if ebh_k(MM[T])>0 else 0

def report(name,R):
    k=int(R.sum()); f=k/N; L,U=cp(k,N)
    return dict(name=name,k=k,FDR=f,L=L,U=U,verdict=verdict(L,U))

xA=np.concatenate(xs); zA=np.concatenate(zs)
xp=np.concatenate(xprevz)
zprev=np.repeat((2*np.zeros(1)),1)  # placeholder unused
analytic=1+c/4

out=[]
out.append('H1 全 H0 多流 Monte Carlo — stdout（逐字存档）')
out.append('')
out.append(f'config: N={N} G={G} T_max={T} rho={rho} lambda={lam} alpha={alpha} '
           f'p_0={p0:.4f} p_design={pdesign:.4f} delta={delta} master={MASTER}')
out.append(f'derived: c={c:.7f} d={d:.7f} c+d={c+d:.7f} | 单流解析 E[M_tau]=1+c/4={analytic:.7f}')
out.append('')
out.append('=== 实验 A: 单流机制验证（次要，不进 V2） ===')
out.append(f'  E[M_tau] MC = {np.mean(mtau):.7f}  | 解析 = {analytic:.7f}  | '
           f'差 = {abs(np.mean(mtau)-analytic):.7f}  | >1 = {np.mean(mtau)>1}')
out.append(f'  E[X]              = {xA.mean():+.6f}  (应 ≈ 0)')
out.append(f'  E[X | Z_t=+1]     = {xA[zA>0].mean():+.6f}  (应 ≈ +c = {c:+.6f})')
out.append(f'  E[X | Z_t=-1]     = {xA[zA<0].mean():+.6f}  (应 ≈ -c = {-c:+.6f})')
out.append(f'  corr(X_{t+1}, Z_t)     = {np.corrcoef(xA,zA)[0,1]:+.6f}  (全局可预测, 应 ≠ 0)')
out.append(f'  |X| max = {np.abs(xA).max():.6f}  (应 ≤ 1)  |  min(1+lambda*X) = {mult_min:.6f}  (应 ≥ 0.5)')
out.append(f'  min(M_0) = 1.0, M_1 ≥ 0.5, 财富乘数非负 ⇒ C3 合法')
out.append('')
out.append('=== 实验 B: se-BH 决策停止（V2 唯一主检验对象） ===')
rB=report('B_seBH_stop',RB)
out.append(f'  k = {rB["k"]}/{N} | FDR_hat = {rB["FDR"]:.6f} | '
           f'双侧 {1-delta:.0%} CP [{rB["L"]:.6f}, {rB["U"]:.6f}] | 判定 = {rB["verdict"]}')
out.append(f'  平均停止时刻(仅拒绝组) = {TAU_B[RB==1].mean() if RB.any() else float("nan"):.3f} | '
           f'从未拒绝比例 = {(RB==0).mean():.6f}')
out.append('')
out.append('=== 对照 C: 确定性停时 tau=T_max（阴性/合法基线，单独报告） ===')
rC=report('C_deterministic',RC)
out.append(f'  k = {rC["k"]}/{N} | FDR_hat = {rC["FDR"]:.6f} | '
           f'双侧 {1-delta:.0%} CP [{rC["L"]:.6f}, {rC["U"]:.6f}] | 判定 = {rC["verdict"]}')
out.append('')
out.append('=== 归因（三组分开，不混算） ===')
if rB['verdict'].startswith('支持') and rC['verdict'].startswith('支持'):
    out.append('  B 与 C 同时超标 ⇒ 失效主要来自财富过程在全局 filtration 下本身带漂移,')
    out.append('  而非「首次 e-BH 停止」这一停止规则特有 ⇒ V2 不得据此宣称停止选择效应。')
elif rB['verdict'].startswith('支持'):
    out.append('  B 超标而 C 未超标 ⇒ 与停止规则相关的效应存在, 但仍只覆盖本指定配置。')
else:
    out.append('  B 未达实质性超标 ⇒ 单流 stopped e-value 失效未转化为本配置下的多流 FDR 超标。')
out.append('')
out.append('=== 边界（预注册第 7 节，跑完才执行） ===')
out.append('  单流 stopped e-value 失效 ⇏ 多流 FDR 超标; 本实验只裁 V2 的指定配置,')
out.append('  不裁存在性全命题, 不裁 V3。V3（pred_time/eval_time/purge/embargo/ledger')
out.append('  → 随机变量与信息集的严格映射）本轮未做 ⇒ 无论上述读数如何, 不保留创新叙事。')
print('\n'.join(out))
open(out_path(__file__,'h1_results.txt'),'w',encoding='utf-8').write('\n'.join(out)+'\n')
