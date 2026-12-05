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

# F 门公式对拍 — 同一批确定性合成数据，本地实现 vs purgedcv 1.0.4 / arch 9.0.0
# 目的不是"凑相等"，而是逐项判定【可比 / 口径不同不可比】，差异须可归因
import importlib.util, sys, numpy as np, pandas as pd
from math import comb
import purgedcv
from arch.bootstrap import SPA
from scipy.stats import skew, kurtosis

def load(name,path):
    s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s)
    s.loader.exec_module(m); return m

d4=load('d4',str(artifact('seal/d4_crosscheck.py')))
sm=load('smoke',str(artifact('smoke/eval_smoke_v11.py')))

SEED=20261204
rng=np.random.default_rng(SEED)
M=rng.standard_normal((10,240))              # 同一批 (n_configs, n_obs), 纯 H0 无注入
M[0]+=0.45                                    # 与 smoke 的 pos_matrix 同构
srs=np.array([sm.sharpe(M[j]) for j in range(M.shape[0])])
best=int(np.argmax(srs))
out=[]
out.append('F 门公式对拍 — stdout（逐字存档）')
out.append(f'env    : numpy {np.__version__} | pandas {pd.__version__} | purgedcv {purgedcv.__version__} | arch {__import__("arch").__version__}')
out.append(f'data   : seed={SEED} shape={M.shape} | best_config={best} SR={srs[best]:.6f}')
out.append(f'本地   : d4_crosscheck.py (seal) + eval_smoke_v11.py (smoke), 公式=F1..F6 待核清单')
out.append('')
out.append('=== F-A 切分器: d4.purge_audit vs purgedcv.PurgedKFold ===')
pred,evl,t0,t1,e=d4.fixture_axes()['main']
a=d4.purge_audit(pred,evl,t0,t1,e,drop_embargo=True)
d4set=a['kfE_set']
cv=purgedcv.PurgedKFold(n_splits=6,prediction_times=np.array(pred,dtype='datetime64[ns]'),
                        evaluation_times=np.array(evl,dtype='datetime64[ns]'),embargo_observations=2)
folds=list(cv.split(np.arange(len(pred))))
tr,te=folds[2]                               # 第 2 折 = [20,30)
out.append(f'  d4        : |naive|={len(a["naive"])} |kf0|={len(a["kf0"])} |kfE|={len(a["kfE"])} emb={a["emb"]}')
out.append(f'  purgedcv  : test={list(te)} |train|={len(tr)}')
out.append(f'  集合相等  : {set(map(int,tr))==d4set}')
sym=d4set.symmetric_difference(set(map(int,tr)))
out.append(f'  对称差    : {sorted(sym)}  (size={len(sym)})')
out.append('  口径提示  : 本地 interval=closed (pi<=ej & pj<=ei); purgedcv 文档为 [pred,eval) 半开;')
out.append('              embargo 本地=bar_index (last_idx,last_idx+e], purgedcv=embargo_observations=2')
out.append('')
out.append('=== F-B PBO/CSCV: smoke.cscv_pbo vs purgedcv.probability_of_backtest_overfitting ===')
p_local,nc_local=sm.cscv_pbo(M,4)
r=purgedcv.probability_of_backtest_overfitting(M,n_splits=4)
try: p_ext=float(r.pbo)
except Exception:
    try: p_ext=float(r[0])
    except Exception: p_ext=float('nan')
out.append(f'  smoke     : PBO={p_local:.6f} combos={nc_local} (C(4,2)={comb(4,2)})')
out.append(f'  purgedcv  : PBO={p_ext:.6f} | PBOResult={str(r)[:160]}')
out.append(f'  数值相等  : {abs(p_local-p_ext)<1e-9}  | 差={abs(p_local-p_ext):.6f}')
out.append('  口径差异  : smoke λ=(N−pos)/(N+1), fail=λ≤0.5; purgedcv 定义=IS 冠军 OOS 低于中位数的频率;')
out.append('              metric 默认 sharpe(ddof 未公开对齐); 分块边界与 Sharpe 聚合方式未对齐 ⇒ 归 F3 待核')
out.append('')
out.append('=== F-C DSR: smoke.dsr_p vs purgedcv.deflated_sharpe_ratio ===')
var_sr=float(np.var(srs,ddof=1))
d_local=sm.dsr_p(M,N=10)
d_ext=purgedcv.deflated_sharpe_ratio(M[best],n_trials=10,var_sharpe=var_sr)
d_ext12=purgedcv.deflated_sharpe_ratio(M[best],n_trials=12,var_sharpe=var_sr)
out.append(f'  V[SR] (caller 提供, ddof=1) = {var_sr:.8f}')
out.append(f'  smoke     : DSR(N=10) = {d_local:.6f}')
out.append(f'  purgedcv  : DSR(n_trials=10) = {d_ext:.6f} | DSR(n_trials=12) = {d_ext12:.6f}')
out.append(f'  数值相等(N=10) : {abs(d_local-d_ext)<1e-9} | 差={abs(d_local-d_ext):.6f}')
out.append(f'  N 单调性(包)   : DSR(12) < DSR(10) = {d_ext12<d_ext}  <== 高估 N ⇒ 更保守, 第二轮方向纠正实证')
out.append('  口径差异  : smoke.psr_z 用 n−1 与 g3/g4 矩; purgedcv.probabilistic_sharpe_ratio 的矩估计/单位')
out.append('              由调用方 var_sharpe 决定 ⇒ 数值不等不构成"实现写错"的证据, 归 F1/F2 待核')
out.append('')
out.append('=== F-D dsr_N vs effective_n_trials（用户指定：高估还是低估） ===')
neff=purgedcv.effective_n_trials(srs)
out.append(f'  kill-ledger dsr_N (含 2 条废弃)   = 12')
out.append(f'  CSCV 完整行集 cscv_rows          = 10')
out.append(f'  purgedcv.effective_n_trials(srs)  = {neff}  (输入=10 条完整 trial 的 Sharpe 序列)')
out.append(f'  判定: dsr_N(12) 相对 n_eff({neff}) = **{"高估" if 12>neff else "低估" if 12<neff else "相等"}**; '
           f'相对 cscv_rows(10) = **{"高估" if 12>10 else "低估" if 12<10 else "相等"}**')
out.append('  注: 按包文档, 高估 N 抬升 SR0 ⇒ DSR 更保守(功效损失), 不是"偏乐观";')
out.append('      废弃条目进 N 属口径选择, 需与 CSCV 行集并列报可比性脚注(smoke S1 已落码)')
out.append('')
out.append('=== F-E SPA: smoke.rc_spa_p vs arch.bootstrap.SPA ===')
D=M-M[0]                                       # (10,240) 相对基准的收益差分, 同一批
D=D[1:]                                        # 9 个模型 vs 基准
p_sm=sm.rc_spa_p(D,ell=20,B=400,rng=np.random.default_rng(SEED),stat='spa')
bench=-M[0]; models=-(M[1:].T)                # losses = −returns, (T,k)
spa=SPA(bench,models,bootstrap='stationary',studentize=True,reps=400,
        seed=np.random.default_rng(SEED))
spa.compute()
pv=spa.pvalues
out.append(f'  smoke     : SPA p = {p_sm:.6f}  (自定义 stationary bootstrap, 重中心化 c_j=max(d̄,0), studentize)')
out.append(f'  arch.SPA  : pvalues = {str(pv)[:180]}')
try: out.append(f'  arch.SPA  : critical_values = {str(spa.critical_values)[:140]}')
except Exception: pass
out.append('  口径差异  : 输入(losses vs 收益差分)、重中心化规则、studentize、stationary bootstrap 块长')
out.append('              与随机数流均不同 ⇒ **数值不可直接比**, 本项只确认两条路径都能跑通, 归 F4/F5/F6 待核')
out.append('')
out.append('=== F 门总结 ===')
out.append('  可比且可归因: F-A(closed vs 半开 + bar_index vs observations), F-C(N 单调性), F-D(高估/低估)')
out.append('  口径不同不可比: F-B(CSCV 定义/聚合), F-E(losses/重中心化/bootstrap)')
out.append('  **本轮不销 F1–F6**: 数值不等一律归"口径待核", 不写成"实现写错", 也不写成"实现已验真"')
print('\n'.join(out))
open(out_path(__file__,'f_gate_results.txt'),'w',encoding='utf-8').write('\n'.join(out)+'\n')
