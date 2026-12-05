import warnings; warnings.filterwarnings("ignore", category=DeprecationWarning)
import numpy as np, pandas as pd

# ---------- 脚本B（我侧存档）重跑，逐格对表 ----------
T = 60
dates = pd.bdate_range("2024-01-01", periods=T)
pred = pd.Series(dates, index=dates)

def evl_of(unit, phase):
    hh = np.array([[1,3,5][(i+phase)%3] for i in range(T)])
    if unit == "cal":
        return pd.Series([dates[i] + pd.Timedelta(days=int(hh[i])) for i in range(T)], index=dates)
    if unit == "bday":
        return pd.Series([dates[i] + pd.tseries.offsets.BDay(int(hh[i])) for i in range(T)], index=dates)
    return pd.Series([dates[min(i+int(hh[i]), T-1)] for i in range(T)], index=dates)

def scan(evl, t0=20, t1=30, e=2):
    test, naive = np.arange(t0,t1), np.setdiff1d(np.arange(T), np.arange(t0,t1))
    tp, te = pred.iloc[test].values, evl.iloc[test].values
    last = pd.Timestamp(te.max()); li = int(np.flatnonzero(dates == last)[0])
    pairs = [(i,j) for i in naive for j in test
             if (pred.iloc[i] <= evl.iloc[j]) and (evl.iloc[i] >= pred.iloc[j])]
    obs = sorted({i for i,_ in pairs})
    kf0 = [j for j in range(T) if j not in test and not np.any((pred.iloc[j] <= te) & (evl.iloc[j] >= tp))]
    ec = sum(1 for j in kf0 if last < pred.iloc[j] <= last + pd.Timedelta(days=e))
    eb = sum(1 for j in kf0 if li < j <= li + e)
    return dict(pairs=len(pairs), obs=len(obs), bo=sum(i<t0 for i in obs),
                ao=sum(i>=t0 for i in obs), naive=len(naive), kf0=len(kf0),
                e_cal=ec, e_bar=eb, last=li, inv=(len(obs)==len(naive)-len(kf0)))

expected = [
 ("cal",0,5,5,2,3,50,45,2,2,32),("cal",1,5,3,1,2,50,47,2,2,31),("cal",2,4,2,1,1,50,48,2,2,30),
 ("bday",0,15,7,2,5,50,43,0,2,34),("bday",1,16,7,3,4,50,43,1,2,33),("bday",2,13,7,4,3,50,43,2,2,32),
 ("bar",0,15,7,2,5,50,43,0,2,34),("bar",1,16,7,3,4,50,43,1,2,33),("bar",2,13,7,4,3,50,43,2,2,32)]
print("=== 9行逐格对表 ===")
allok = True
for e in expected:
    u,p,*vals = e
    got = scan(evl_of(u,p))
    vals_got = [got['pairs'],got['obs'],got['bo'],got['ao'],got['naive'],got['kf0'],got['e_cal'],got['e_bar'],got['last']]
    ok = vals_got == vals and got['inv']
    allok &= ok
    print(f"{u:4s}+ph{p}  exp={vals}  got={vals_got}  inv={got['inv']}  {'MATCH' if ok else 'DIFF'}")
print("9/9 全同:", allok)

# ---------- v2 全文原样落盘执行 ----------
v2 = r'''
import pandas as pd
T, HS, E = 60, [1, 3, 5], 2
ORIGIN = "2024-01-01"
def make_axis(phase=0):
    dates = pd.bdate_range(ORIGIN, periods=T)
    h = [HS[(i + phase) % 3] for i in range(T)]
    pred = list(dates)
    evl = [dates[min(i + h[i], T - 1)] for i in range(T)]
    return pred, evl, h
def ov(pi, ei, pj, ej):
    return pi <= ej and pj <= ei
def _last_idx(test, h):
    return max(min(i + h[i], T - 1) for i in test)
def kfold_purged(t0, t1, phase=0, e=E, drop_embargo=True):
    pred, evl, h = make_axis(phase)
    test = list(range(t0, t1))
    naive = [i for i in range(T) if not t0 <= i < t1]
    pairs = [(i, j) for i in naive for j in test
             if ov(pred[i], evl[i], pred[j], evl[j])]
    obs = sorted({i for i, _ in pairs})
    kf0 = [i for i in naive
           if not any(ov(pred[i], evl[i], pred[j], evl[j]) for j in test)]
    assert len(naive) - len(kf0) == len(obs)
    last = _last_idx(test, h)
    kfE = [i for i in kf0 if not (last < i <= last + e)] if drop_embargo else kf0
    return dict(pairs=len(pairs), obs=len(obs), bo=sum(i < t0 for i in obs),
                ao=len(obs) - sum(i < t0 for i in obs), naive=len(naive),
                kf0=len(kf0), kfE=len(kfE), emb=len(kf0) - len(kfE), last=last,
                kf0_set=set(kf0), kfE_set=set(kfE))
def walkfwd_purged(t0, t1, phase=0, e=E, drop_embargo=True):
    pred, evl, h = make_axis(phase)
    test = list(range(t0, t1))
    base = [i for i in range(T) if pred[i] < pred[t0]]
    purge = [i for i in base
             if not any(ov(pred[i], evl[i], pred[j], evl[j]) for j in test)]
    last = _last_idx(test, h)
    out = [i for i in purge if not (last < i <= last + e)] if drop_embargo else purge
    return dict(base=len(base), purge=len(purge), purge_emb=len(out), last=last,
                purge_set=set(purge), purge_emb_set=set(out))
if __name__ == "__main__":
    kf0 = kfold_purged(20, 30, drop_embargo=False)
    kf2 = kfold_purged(20, 30, drop_embargo=True)
    wf0 = walkfwd_purged(20, 30, drop_embargo=False)
    wf2 = walkfwd_purged(20, 30, drop_embargo=True)
    pred, evl, h = make_axis(0)
    assert (kf0['naive'], kf0['pairs'], kf0['obs'], kf0['bo'], kf0['ao'],
            kf0['kf0'], kf2['kfE'], kf2['emb'], kf2['last']) == \
           (50, 15, 7, 2, 5, 43, 41, 2, 34)
    A1 = kf0['obs'] > 0
    A2 = not any(ov(pred[j], evl[j], pred[i], evl[i])
                 for j in wf0['purge_set'] for i in range(20, 30))
    A3 = wf2['purge_emb_set'] == wf0['purge_set']
    A4 = kf0['kf0'] < kf0['naive'] and kf0['naive'] - kf0['kf0'] == kf0['obs']
    A5 = kf2['emb'] == 2 and kf2['kfE'] < kf0['kf0']
    r = [min(i + h[i], T - 1) for i in range(T)]
    kf_idx = {j for j in range(T) if not 20 <= j < 30
              and not any(j <= r[i] and i <= r[j] for i in range(20, 30))}
    X1 = kf_idx == kf0['kf0_set']
    M1 = kfold_purged(20, 30, drop_embargo=False)['kf0'] != kf2['kfE']
    M2 = wf2['purge_emb'] == wf0['purge']
    for name, ok in [("A1", A1),("A2", A2),("A3", A3),("A4", A4),
                     ("A5", A5),("X1", X1),("M1", M1),("M2", M2)]:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    assert all([A1, A2, A3, A4, A5, X1, M1, M2])
    print("v2: 8/8 PASS")
'''
open('/data/workspace/d4_v2.py','w').write(v2)
print("\n=== v2 原样执行 ===")
