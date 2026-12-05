# ================== d4_crosscheck.py v3.1 — 2026-12-02 — D4 封板件(审计回套版) ==================
import pandas as pd
def _ov(pi, ei, pj, ej):
    return pi <= ej and pj <= ei
def purge_audit(pred, evl, t0, t1, e, drop_embargo=True):
    T = len(pred)
    test = list(range(t0, t1))
    naive = [i for i in range(T) if not t0 <= i < t1]
    pairs = [(i, j) for i in naive for j in test if _ov(pred[i], evl[i], pred[j], evl[j])]
    obs = sorted({i for i, _ in pairs})
    kf0 = [i for i in naive
           if not any(_ov(pred[i], evl[i], pred[j], evl[j]) for j in test)]
    assert len(naive) - len(kf0) == len(obs)
    last_idx = list(pred).index(max(evl[j] for j in test))
    if drop_embargo:
        kfE = [i for i in kf0 if not (last_idx < i <= last_idx + e)]
    else:
        kfE = list(kf0)
    return dict(T=T, test=test, naive=naive, pairs=pairs, obs=obs,
                bo=sum(i < t0 for i in obs), ao=sum(i >= t0 for i in obs),
                kf0=kf0, kfE=kfE, emb=len(kf0)-len(kfE), last_idx=last_idx,
                kf0_set=set(kf0), kfE_set=set(kfE))
def walkfwd_audit(pred, evl, t0, t1, e, drop_embargo=True):
    T = len(pred)
    test = list(range(t0, t1))
    base = [i for i in range(T) if pred[i] < pred[t0]]
    purge = [i for i in base
             if not any(_ov(pred[i], evl[i], pred[j], evl[j]) for j in test)]
    last_idx = list(pred).index(max(evl[j] for j in test))
    if drop_embargo:
        emb = [i for i in purge if not (last_idx < i <= last_idx + e)]
    else:
        emb = list(purge)
    return dict(base=base, purge=purge, emb=emb,
                purge_set=set(purge), emb_set=set(emb))
def run_checks(pred, evl, t0, t1, e):
    kf0 = purge_audit(pred, evl, t0, t1, e, drop_embargo=False)
    kfE = purge_audit(pred, evl, t0, t1, e, drop_embargo=True)
    wf0 = walkfwd_audit(pred, evl, t0, t1, e, drop_embargo=False)
    wfE = walkfwd_audit(pred, evl, t0, t1, e, drop_embargo=True)
    A2 = not any(_ov(pred[i], evl[i], pred[j], evl[j])
                 for i in wf0["purge_set"] for j in kf0["test"])
    A3 = wfE["emb_set"] == wf0["purge_set"]
    A4 = len(kf0["naive"]) - len(kf0["kf0"]) == len(kf0["obs"])
    M1 = len(kf0["kf0"]) != len(kfE["kfE"])
    M2 = len(wfE["emb"]) == len(wf0["purge"])
    r = [list(pred).index(x) for x in evl]
    kf_idx = {i for i in kf0["naive"]
              if not any(i <= r[j] and j <= r[i] for j in kf0["test"])}
    X1 = kf_idx == kf0["kf0_set"]
    L = list(pred).index(max(evl[j] for j in kf0["test"]))
    X2 = {i for i in kf0["kf0_set"] if not (L < i <= L + e)} == kfE["kfE_set"]
    return dict(A2=A2, A3=A3, A4=A4, M1=M1, M2=M2, X1=X1, X2=X2,
                emb=len(kf0["kf0"]) - len(kfE["kfE"]))
def gate_keys(emb):
    return ("A2", "A3", "A4", "M2", "X1", "X2") + (("M1",) if emb > 0 else ())
def ci(axes):
    out = {}
    for name, (pred, evl, t0, t1, e) in axes.items():
        c = run_checks(pred, evl, t0, t1, e)
        out[name] = {k: c[k] for k in gate_keys(c["emb"])}
    return out
def fixture_axes():
    dates = pd.bdate_range("2024-01-01", periods=60)
    h = [[1, 3, 5][i % 3] for i in range(60)]
    main = (list(dates), [dates[min(i + h[i], 59)] for i in range(60)], 20, 30, 2)
    d5 = pd.bdate_range("2024-03-04", periods=5)
    tie = (list(d5), [d5[1], d5[2], d5[3], d5[4], d5[4]], 3, 5, 2)
    return {"main": main, "tie": tie}
def test_fixture():
    axes = fixture_axes()
    m = purge_audit(*axes["main"])
    assert (len(m["naive"]), len(m["pairs"]), len(m["obs"]), m["bo"], m["ao"],
            len(m["kf0"]), len(m["kfE"]), m["emb"], m["last_idx"]) == \
           (50, 15, 7, 2, 5, 43, 41, 2, 34)
    w = walkfwd_audit(*axes["main"])
    assert (len(w["base"]), len(w["purge"])) == (20, 18)
    t = purge_audit(*axes["tie"])
    assert (len(t["naive"]), len(t["pairs"]), t["obs"], len(t["kf0"]),
            t["emb"], t["last_idx"]) == (3, 1, [2], 2, 0, 4)
    assert t["pairs"] == [(2, 3)]
    assert m["obs"] and t["obs"]
if __name__ == "__main__":
    res = ci(fixture_axes())
    ok = True
    for ax, checks in res.items():
        for k, v in checks.items():
            ok &= v
            print(f"[{'PASS' if v else 'FAIL'}] gate_{ax}/{k}")
    assert ok
    test_fixture()
    print("d4_crosscheck v3.1: 门禁 main 7/7 + tie 6/6 + 夹具全绿(gate 由 emb 推导)")
