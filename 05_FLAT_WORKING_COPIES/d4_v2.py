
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
