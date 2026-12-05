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

# H1 样本量：只读 h1_prereg.md 的钉死参数（此处硬编码=预注册值，不改变），精确算 N*
# 不依赖任何模拟结果；输出 h1_samplesize_result.txt 与 h1_config.json
import json
from scipy.stats import beta, binom

alpha=0.05; dmin=0.03; eta=0.02; delta=0.05; power_target=0.90
p0=alpha+dmin; pdesign=alpha+dmin+eta
lo=delta/2; hi=1-delta/2

def cp_lower(k,N):
    if k<=0: return 0.0
    return float(beta.ppf(lo,k,N-k+1))
def cp_upper(k,N):
    if k>=N: return 1.0
    return float(beta.ppf(hi,k+1,N-k))

def k_min(N):
    # L(k,N) 随 k 单调增；线性扫描足够（N 量级千）
    for k in range(1,N+1):
        if cp_lower(k,N)>p0: return k
    return N+1  # 不可达

def power(N):
    km=k_min(N)
    return float(1.0-binom.cdf(km-1,N,pdesign)), km

# 二分/线性搜索最小 N（N 从 100 起，步长自适应）
N=100
while power(N)[0] < power_target and N < 200000:
    N = int(N*1.4)+1
loN,hiN=N//2,N
while loN<hiN:
    mid=(loN+hiN)//2
    if power(mid)[0]>=power_target: hiN=mid
    else: loN=mid+1
Nstar=loN
pw,km=power(Nstar)

# 边界对照：功效若针对 p0 会是多少（只作诊断，不改预注册）
pw_at_p0=float(1.0-binom.cdf(km-1,Nstar,p0))

cfg=dict(alpha=alpha,Delta_min=dmin,eta=eta,delta=delta,power_target=power_target,
         p0=p0,p_design=pdesign,cp_lower_tail=lo,cp_upper_tail=hi,
         N=Nstar,k_min=km,power_at_p_design=pw,power_at_p0=pw_at_p0,
         G=8,T_max=20,rho=0.5,lambda_=0.5,master_seed=20261204,
         primary_object="实验B_seBH_决策停止",
         verdict_rule=dict(support="L > p0",falsify="U <= alpha",else_="UNCERTAIN"))
open(out_path(__file__,'h1_config.json'),'w',encoding='utf-8').write(json.dumps(cfg,indent=2,ensure_ascii=False)+'\n')

lines=[
 'H1 样本量（Clopper–Pearson 双侧 1−δ，功效针对 p_design）',
 '',
 f'alpha        = {alpha}',
 f'Delta_min    = {dmin}',
 f'eta          = {eta}',
 f'delta        = {delta}  (双侧: 下 {lo}, 上 {hi})',
 f'1-beta       = {power_target}',
 f'p_0          = {p0:.4f}   (alpha + Delta_min)',
 f'p_design     = {pdesign:.4f}   (alpha + Delta_min + eta)',
 '',
 f'N*           = {Nstar}          <== 冻结，正式实验前写死',
 f'k_min(N*)    = {km}          (最小 k 使 L(k,N*) > p_0)',
 f'power(p_design) = {pw:.6f}  >= {power_target}',
 f'power(p_0)      = {pw_at_p0:.6f}  (诊断: 边界上拒绝概率≈显著性水平, 印证 v1.6 B/G)',
 '',
 '判据: L>p_0 支持 H1^MC | U<=alpha 证伪 | 其余 UNCERTAIN',
 '对照: 若功效针对 p_0 计算则远达不到 0.9 —— 这正是设计备择值必须存在的原因',
 '',
 'h1_config.json 已冻结；h1_montecarlo.py 只读此文件，不接受命令行覆盖。',
]
open(out_path(__file__,'h1_samplesize_result.txt'),'w',encoding='utf-8').write('\n'.join(lines)+'\n')
print('\n'.join(lines))
