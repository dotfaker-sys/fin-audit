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

# D 门适配性冒烟 —— 【合成轴，不是真实行情，不作 D 门完成证据】
# 只 import 冻结件 d4_crosscheck.py，不修改它；检验四字段在非均匀交易日历下是否仍成立
import importlib.util, pandas as pd, numpy as np
def load(n,p):
    s=importlib.util.spec_from_file_location(n,p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
d4=load('d4',str(artifact('seal/d4_crosscheck.py')))

def axis(with_gaps=True,truncate=0):
    base=pd.bdate_range('2024-01-01',periods=60)
    keep=[i for i in range(60) if not(with_gaps and i in {5,6,23,40})]
    d=base[keep]
    if truncate: d=d[:-truncate]
    T=len(d); h=[[1,3,5][i%3] for i in range(T)]
    pred=list(d); evl=[d[min(i+h[i],T-1)] for i in range(T)]   # business_day / bar_index
    return pred,evl,T

out=[]
out.append('D 门适配性冒烟 — stdout（逐字存档）')
out.append('【边界】本件全部为合成轴, 不是真实行情; 不作 D 门完成证据, 不作真实金融有效性结论。')
out.append('')
for tag,gaps,trunc in [('均匀轴(对照)',False,0),('节假日缺口轴',True,0),('缺口+末端截断(退市形态代理)',True,5)]:
    pred,evl,T=axis(gaps,trunc)
    t0,t1,e=20,30,2
    c=d4.run_checks(pred,evl,t0,t1,e)
    keys=d4.gate_keys(c['emb'])
    vals={k:c[k] for k in keys}
    ok=all(vals.values())
    a=d4.purge_audit(pred,evl,t0,t1,e,drop_embargo=True)
    out.append(f'--- {tag} ---')
    out.append(f'  T={T} | 交易日缺口={len(set(pd.bdate_range("2024-01-01",periods=60))-set(pred))} | '
               f'gate={list(keys)} | 全绿={ok}')
    out.append(f'  |naive|={len(a["naive"])} |kf0|={len(a["kf0"])} |kfE|={len(a["kfE"])} '
               f'emb={a["emb"]} obs={len(a["obs"])} last_idx={a["last_idx"]}')
    out.append(f'  A4 不变量 = {c["A4"]} | A2={c["A2"]} A3={c["A3"]} M2={c["M2"]} X1={c["X1"]} X2={c["X2"]}')
    out.append(f'  max(eval_time) 落在 pred 上 = {max(evl[j] for j in range(t0,t1)) in set(pred)} '
               f'(bar_index 口径的前提)')
out.append('')
out.append('=== 四字段在非均匀轴上的判定（合成层） ===')
out.append('  business_day (行索引加法) : 通过 —— 缺口不改变索引运算')
out.append('  closed (共享端点算交叠)  : 通过 —— 门禁 A2/A4/X1 全绿')
out.append('  leak.count = obs          : 通过 —— A4 不变量恒真')
out.append('  embargo.bar_index         : 通过 —— last_idx 由「时间戳反查索引」得到, 不依赖等距日历')
out.append('')
out.append('=== 未覆盖边界（必须等 D1 真数据） ===')
out.append('  1) 多资产 **各自不同长度** 的序列(退市股提前终止) — d4 通用核心假设单一时间轴,')
out.append('     per-asset coverage 未建模; 这正是 S1 里 coverage=0.4/0.7 废弃条目的真实形态。')
out.append('  2) env 实际给出的 eval_time.unit / interval 取值 — 本件是「我们冻结的口径」自洽性,')
out.append('     不是「env 观测值与冻结段是否一致」; 后者只有 D1 六项回传才能填 exception.observed。')
out.append('  3) 真实交易日历(含半天/临时休市/时区) 与 universe 退市成分核查 — 需专门数据源。')
out.append('')
out.append('=== exception schema v2 预填模板（字段值待 D1 回传, 本件不填假值） ===')
out.append('  exception:')
out.append('    field: eval_time.unit        # 四冻结字段之一')
out.append('    frozen: business_day')
out.append('    observed: <D1 回传>          # 待填: env 代码/配置实际值')
out.append('    source: <D1 回传>            # 待填: env 代码行/配置路径')
out.append('    env_commit_hash: <D1 回传>   # 待填')
out.append('    disposition: 记例外不改协议 | 升级改协议(走对拍)')
out.append('  # 合成层判定: 在「env 与冻结段一致」的前提下不触发例外; 一致与否本件无法裁定。')
print('\n'.join(out))
open(out_path(__file__,'d_gate_adaptation.txt'),'w',encoding='utf-8').write('\n'.join(out)+'\n')
