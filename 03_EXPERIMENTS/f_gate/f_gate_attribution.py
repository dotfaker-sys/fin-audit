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

import importlib.util, inspect, numpy as np, purgedcv
from statistics import NormalDist as ND
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

d4=load('d4',str(artifact('seal/d4_crosscheck.py'))); sm=load('smoke',str(artifact('smoke/eval_smoke_v11.py')))

out=[]
# 转录补齐(v2): 此行原先单独 print, 只进 stdout 未进存档 → 纳入 out 首项, stdout==txt 逐字一致
out.append('purgedcv.probabilistic_sharpe_ratio sig: ' + str(inspect.signature(purgedcv.probabilistic_sharpe_ratio)))
out.append('F 门精确归因（补，不猜）')
out.append('')
out.append('=== F-A 对称差 [34,35,36] 逐项归因 ===')
pred,evl,t0,t1,e=d4.fixture_axes()['main']
a=d4.purge_audit(pred,evl,t0,t1,e,drop_embargo=False)
aE=d4.purge_audit(pred,evl,t0,t1,e,drop_embargo=True)
d4_0,d4_E=a['kf0_set'],aE['kfE_set']
cv=purgedcv.PurgedKFold(n_splits=6,prediction_times=np.array(pred,dtype='datetime64[ns]'),
                        evaluation_times=np.array(evl,dtype='datetime64[ns]'),embargo_observations=2)
folds=list(cv.split(np.arange(60))); tr,te=folds[2]; pkg=set(map(int,tr))
rep=purgedcv.audit_splitter(cv,np.arange(60))
out.append('  audit_splitter 第2折（实际中间索引）:')
out.append('  '+str(rep.iloc[2].to_dict())[:600])
out.append(f'  d4 kf0={len(d4_0)} kfE={len(d4_E)} | purgedcv train={len(pkg)}')
out.append(f'  34 ∈ d4_kf0 = {34 in d4_0} | 34 ∈ pkg = {34 in pkg}')
out.append(f'  35,36 ∈ d4_kf0 = {35 in d4_0},{36 in d4_0} | d4 embargo 剔除 = {sorted(d4_0-d4_E)}')
out.append(f'  purgedcv 多出的索引 = {sorted(pkg-d4_E)}')
out.append('  归因: 34 是共享端点观测(closed 判交叠 / 半开不判); 35,36 是 d4 按 last_idx=34 的 (34,36] embargo 窗;')
out.append('        purgedcv 的 embargo_observations 锚在 test fold 末端(29) 而非 max(eval_time)=34 ⇒ 两组口径都不同')
out.append('')
out.append('=== F-C 互补量验证 ===')
rng=np.random.default_rng(20261204); M=rng.standard_normal((10,240)); M[0]+=0.45
srs=np.array([sm.sharpe(M[j]) for j in range(10)]); best=int(np.argmax(srs))
g3,g4=sm.skew_kurt(M[best]); s0=sm.sr0(srs,10)
z=sm.psr_z(srs[best],s0,240,g3,g4)
psr_pkg=purgedcv.probabilistic_sharpe_ratio(M[best],benchmark_skill=s0)
out.append(f'  srs[best]={srs[best]:.6f} SR0={s0:.6f} z={z:.6f}')
out.append(f'  smoke.dsr_p(N=10)      = {sm.dsr_p(M,N=10):.6f}   (= 1 − Φ(z))')
out.append(f'  1 − Φ(z)               = {1-ND().cdf(z):.6f}')
out.append(f'  purgedcv.probabilistic_sharpe_ratio(returns, sr_star=SR0) = {psr_pkg:.6f}')
out.append(f'  1 − PSR_pkg            = {1-psr_pkg:.6f}')
out.append(f'  smoke.dsr_p ≈ 1 − DSR_pkg = {abs(sm.dsr_p(M,N=10)-(1-purgedcv.deflated_sharpe_ratio(M[best],n_trials=10,var_sharpe=float(np.var(srs,ddof=1)))))<0.02}')
out.append('  归因: **两者是互补量** —— smoke 返回 p 值形式(1−PSR), purgedcv.deflated_sharpe_ratio 返回')
out.append('        DSR 置信度(PSR)。数值相差近 1 不是实现写错, 是**输出量定义不同**;')
out.append('        但论文表述里若把 smoke.dsr_p 当 DSR 报会报出反的数 ⇒ 列 F2 待核首要项。')
out.append('')
out.append('=== F-B 相等的边界 ===')
out.append('  PBO 两边都是 0.000000, 但这是阳性夹具上的**饱和巧合**(注入 μ=0.45 使全部组合冠军 OOS 靠前);')
out.append('  v1.1 原则「一致性覆盖必须构造、不能观察」: 相等 ≠ 实现一致, 仍归 F3 待核。')
print('\n'.join(out))
open(out_path(__file__,'f_gate_attribution.txt'),'w',encoding='utf-8').write('\n'.join(out)+'\n')
