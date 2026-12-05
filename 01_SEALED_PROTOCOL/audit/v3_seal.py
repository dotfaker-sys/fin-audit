import warnings; warnings.filterwarnings("ignore", category=DeprecationWarning)
import pandas as pd

V3 = r'''
import pandas as pd
def _ov(pi, ei, pj, ej):
    return pi <= ej and pj <= ei
def purge_audit(pred, evl, t0, t1, e, drop_embargo=True):
    T = len(pred)
    test = list(range(t0, t1)); naive = [i for i in range(T) if not t0 <= i < t1]
    pairs = [(i, j) for i in naive for j in test if _ov(pred[i], evl[i], pred[j], evl[j])]
    obs = sorted({i for i, _ in pairs})
    kf0 = [i for i in naive if not any(_ov(pred[i], evl[i], pred[j], evl[j]) for j in test)]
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
    T = len(pred); test = list(range(t0, t1))
    base = [i for i in range(T) if pred[i] < pred[t0]]
    purge = [i for i in base if not any(_ov(pred[i], evl[i], pred[j], evl[j]) for j in test)]
    last_idx = list(pred).index(max(evl[j] for j in test))
    if drop_embargo:
        emb = [i for i in purge if not (last_idx < i <= last_idx + e)]
    else:
        emb = list(purge)
    return dict(base=base, purge=purge, emb=emb, purge_set=set(purge), emb_set=set(emb))
def run_checks(pred, evl, t0, t1, e):
    kf0 = purge_audit(pred, evl, t0, t1, e, drop_embargo=False)
    kfE = purge_audit(pred, evl, t0, t1, e, drop_embargo=True)
    wf0 = walkfwd_audit(pred, evl, t0, t1, e, drop_embargo=False)
    wfE = walkfwd_audit(pred, evl, t0, t1, e, drop_embargo=True)
    A2 = not any(_ov(pred[i], evl[i], pred[j], evl[j]) for i in wf0["purge_set"] for j in kf0["test"])
    A3 = wfE["emb_set"] == wf0["purge_set"]
    A4 = len(kf0["naive"]) - len(kf0["kf0"]) == len(kf0["obs"])
    M1 = len(kf0["kf0"]) != len(kfE["kfE"])
    M2 = len(wfE["emb"]) == len(wf0["purge"])
    r = [list(pred).index(x) for x in evl]
    kf_idx = {i for i in kf0["naive"] if not any(i <= r[j] and j <= r[i] for j in kf0["test"])}
    X1 = kf_idx == kf0["kf0_set"]
    L = list(pred).index(max(evl[j] for j in kf0["test"]))
    X2 = {i for i in kf0["kf0_set"] if not (L < i <= L + e)} == kfE["kfE_set"]
    return dict(A2=A2, A3=A3, A4=A4, M1=M1, M2=M2, X1=X1, X2=X2)
GATES = {"main": ("A2","A3","A4","M1","M2","X1","X2"),
         "tie":  ("A2","A3","A4","M2","X1","X2")}
def ci(axes):
    out = {}
    for name, (pred, evl, t0, t1, e) in axes.items():
        c = run_checks(pred, evl, t0, t1, e)
        out[name] = {k: c[k] for k in GATES[name]}
    return out
def fixture_axes():
    dates = pd.bdate_range("2024-01-01", periods=60)
    h = [[1,3,5][i%3] for i in range(60)]
    main = (list(dates), [dates[min(i+h[i],59)] for i in range(60)], 20, 30, 2)
    d5 = pd.bdate_range("2024-03-04", periods=5)
    tie = (list(d5), [d5[1],d5[2],d5[3],d5[4],d5[4]], 3, 5, 2)
    return {"main": main, "tie": tie}
def test_fixture():
    axes = fixture_axes()
    m = purge_audit(*axes["main"])
    assert (len(m["naive"]),len(m["pairs"]),len(m["obs"]),m["bo"],m["ao"],
            len(m["kf0"]),len(m["kfE"]),m["emb"],m["last_idx"]) == (50,15,7,2,5,43,41,2,34)
    w = walkfwd_audit(*axes["main"])
    assert (len(w["base"]),len(w["purge"])) == (20,18)
    t = purge_audit(*axes["tie"])
    assert (len(t["naive"]),len(t["pairs"]),t["obs"],len(t["kf0"]),t["emb"],t["last_idx"]) == (3,1,[2],2,0,4)
    assert t["pairs"] == [(2,3)]
    assert m["obs"] and t["obs"]
'''

def load(src):
    ns = {"__name__": "v3mod"}
    exec(compile(src, "<v3>", "exec"), ns)
    return ns

def diag(ns):
    m = ns["purge_audit"](*ns["fixture_axes"]()["main"])
    return f"P{len(m['pairs'])}/O{len(m['obs'])}/K{len(m['kf0'])}/E{len(m['kfE'])}/emb{m['emb']}/L{m['last_idx']}"

clean = load(V3)
res = clean["ci"](clean["fixture_axes"]())
print("=== v3 clean 门禁 ===")
for ax, checks in res.items():
    print(f"  gate_{ax}: {sum(checks.values())}/{len(checks)}  " + " ".join(f"{k}={'T' if v else 'F'}" for k,v in checks.items()))
clean["test_fixture"]()
print("  test_fixture: PASS")
print("  clean 诊断:", diag(clean))

MUTS = [
 ("emb-del",  "        kfE = [i for i in kf0 if not (last_idx < i <= last_idx + e)]", "        kfE = list(kf0)", 1),
 ("emb-open", "last_idx < i <= last_idx + e", "last_idx < i < last_idx + e", 2),
 ("iv-open",  "return pi <= ej and pj <= ei", "return pi < ej and pj < ei", 1),
]

print("\n=== KILL 电池 (夹具删除态: 仅 ci() 的 L0-L2 门禁判定, test_fixture 不调用) ===")
print(f"{'变异':<10}{'替换点':>6}{'诊断':<34}{'gate_main 捕手':<18}{'gate_tie 捕手':<14}{'判定'}")
base = {ax: set(k for k,v in checks.items() if v) for ax, checks in res.items()}
for name, old, new, want in MUTS:
    cnt = V3.count(old)
    assert cnt == want, f"{name} 替换点 {cnt} != {want}"
    ns = load(V3.replace(old, new))
    r = ns["ci"](ns["fixture_axes"]())          # 只调门禁, 不调 test_fixture
    caught_main = sorted(set(r["main"]) - {k for k,v in r["main"].items() if v} | set())
    caught_main = sorted(k for k,v in r["main"].items() if not v)
    caught_tie  = sorted(k for k,v in r["tie"].items() if not v)
    killed = bool(caught_main or caught_tie)
    d = diag(ns)
    print(f"{name:<10}{cnt:>6}{d:<34}{','.join(caught_main) or '—':<18}{','.join(caught_tie) or '—':<14}{'灭' if killed else '存活'}")

# 逐条核验用户表读数
print("\n=== 三条读数核验 ===")
ns = load(V3.replace(MUTS[1][1], MUTS[1][2]))
m = ns["purge_audit"](*ns["fixture_axes"]()["main"])
print(f"emb-open: M1 = (len(kf0)!=len(kfE)) = {43}!={len(m['kfE'])} -> {43!=len(m['kfE'])} (True=放行, 故 M1 非捕手)")
ns2 = load(V3.replace(MUTS[2][1], MUTS[2][2]))
m2 = ns2["purge_audit"](*ns2["fixture_axes"]()["main"])
shared = [(i,j) for i,j in [(17,22),(19,22),(31,26),(31,28),(34,29)]]
print(f"iv-open : pairs 15->{len(m2['pairs'])}, obs 7->{len(m2['obs'])}, kf0 43->{len(m2['kf0'])}; 34 号溢出 = {34 in m2['kf0_set']}")
print(f"          A4 = 50-{len(m2['kf0'])} == {len(m2['obs'])} -> {50-len(m2['kf0'])==len(m2['obs'])} (不变量仍绿, 非捕手)")
tie = clean["purge_audit"](*clean["fixture_axes"]()["tie"])
print(f"tie 轴  : kf0={len(tie['kf0'])}, kfE={len(tie['kfE'])}, emb={tie['emb']} -> M1={len(tie['kf0'])!=len(tie['kfE'])} (合法空转, 故 gate_tie 不含 M1)")
