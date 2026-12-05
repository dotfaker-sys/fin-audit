# mutation_battery.py v3 — CI 变异作业(源码级, 冻结) — 2026-12-03
import ast, pathlib
SRC = pathlib.Path("d4_crosscheck.py").read_text()   # 目标工件 = d4_crosscheck v3.1(零改动)
MUTS = [  # 运行时变异(必须灭): (名, 原文, 替换, 替换点计数)
 ("emb-del",  "        kfE = [i for i in kf0 if not (last_idx < i <= last_idx + e)]",
              "        kfE = list(kf0)", 1),
 ("emb-open", "last_idx < i <= last_idx + e", "last_idx < i < last_idx + e", 2),
 ("iv-open",  "return pi <= ej and pj <= ei", "return pi < ej and pj < ei", 1),
]
SHARE_PRED = (  # 重构类: oracle 谓词改为复用实现谓词 _ov(合法重构, clean 门禁仍全绿)
 'if not any(i <= r[j] and j <= r[i] for j in kf0["test"])}',
 'if not any(_ov(pred[i], evl[i], pred[j], evl[j]) for j in kf0["test"])}')
IV_OPEN = ("return pi <= ej and pj <= ei", "return pi < ej and pj < ei")
X2_DISABLE = (  # 刺客的 X2 逃逸面: oracle 置恒真
 '    X2 = {i for i in kf0["kf0_set"] if not (L < i <= L + e)} == kfE["kfE_set"]',
 '    X2 = True')
def load(src):
    ns = {"__name__": "mut"}
    exec(compile(src, "<mut>", "exec"), ns)
    return ns
def caught_of(src, axes):
    r = load(src)["ci"](axes)                    # 断言层删除态: test_fixture 不参与
    return {ax: sorted(k for k, v in d.items() if not v) for ax, d in r.items()}
def oracle_redline(src):
    """注4b 静态红线(AST 级, 守卫自身零字面量):
    定位工件 run_checks 的 oracle 赋值节点(kf_idx/X2), 检查其调用表不得含实现谓词 _ov。"""
    tree = ast.parse(src)
    rc = next((n for n in tree.body
               if isinstance(n, ast.FunctionDef) and n.name == "run_checks"), None)
    assert rc is not None, "run_checks 缺失/已重构"
    found = {}
    for node in ast.walk(rc):
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id in ("kf_idx", "X2"):
                    found.setdefault(t.id, node.value)
    assert set(found) == {"kf_idx", "X2"}, f"oracle 赋值缺失/已重构: {sorted(found)}"
    for nm, val in found.items():
        callees = [getattr(c.func, "id", getattr(c.func, "attr", "?"))
                   for c in ast.walk(val) if isinstance(c, ast.Call)]
        assert "_ov" not in callees, f"{nm}: oracle 复用实现谓词 _ov → 检测力归零"
def gate_integrity(src, axes):
    """注4e 门禁完整性绊线(用户补丁): 变异不得改变判定集合本身。
    基准 = clean 工件在同一合成轴上的 gate_keys; 逐轴等集(只许 ==, 不许 ⊆ 蒙混)。
    与注4d 不冲突: 推导用于真实轴合法空转; 同一合成轴 + 仅源码变异前提下成员不变。
    返回被改变的轴(空 = 未触发)。"""
    clean_ns, mut_ns = load(SRC), load(src)
    fired = []
    for ax, (pred, evl, t0, t1, e) in axes.items():
        base = clean_ns["gate_keys"](clean_ns["run_checks"](pred, evl, t0, t1, e)["emb"])
        now = mut_ns["gate_keys"](mut_ns["run_checks"](pred, evl, t0, t1, e)["emb"])
        if set(now) != set(base):
            fired.append(ax)
    return fired
def battery():
    axes = load(SRC)["fixture_axes"]()
    assert all(all(v.values()) for v in load(SRC)["ci"](axes).values()), "clean 门禁未全绿"
    assert gate_integrity(SRC, axes) == [], "clean 自检: 绊线不得触发"
    oracle_redline(SRC)                           # 红线: clean 必须通过(与排版无关)
    out = []
    for name, old, new, n in MUTS:                # 运行时变异: 运行时捕手或绊线, 必须灭
        assert SRC.count(old) == n, f"{name} 替换点 {SRC.count(old)} != {n}"
        src = SRC.replace(old, new)
        caught = caught_of(src, axes)
        integ = gate_integrity(src, axes)
        assert any(caught.values()) or integ, f"{name} 存活: 无哨兵看见该分支"
        out.append((name, n, caught, integ))
    assert SRC.count(SHARE_PRED[0]) == 1, "share-pred 替换点漂移"
    shared = SRC.replace(*SHARE_PRED)             # 重构类三段判定 + 绊线静默, 全部必须成立:
    assert not any(caught_of(shared, axes).values()), "share-pred: clean 必须全绿(合法重构)"
    assert gate_integrity(shared, axes) == [], "share-pred: 绊线不得误报重构类(emb 未变)"
    stacked = shared.replace(*IV_OPEN)
    surv = caught_of(stacked, axes)
    assert not any(surv.values()), f"share-pred+iv-open: 运行时应存活(特征断言), 实际被捕 {surv}"
    assert gate_integrity(stacked, axes) == [], "share-pred+iv-open: 绊线不得越权(emb 未变)"
    fired = False
    try:
        oracle_redline(shared)
    except AssertionError as ex:
        fired = True
        assert "_ov" in str(ex), f"share-pred: 红线触发原因错误: {ex}"
    assert fired, "share-pred: 静态红线必须触发(该类唯一捕手)"
    out.append(("share-pred", 1, "运行时存活(特征断言) / 唯一捕手 = AST 红线", []))
    # 刺客金丝雀(注4e 隔离验证): emb→0 且 X2 置恒真 → 运行时零捕手(隔离) + 唯一捕手 = 绊线
    assert SRC.count(X2_DISABLE[0]) == 1, "X2 置换点漂移"
    assassin = SRC.replace(*X2_DISABLE).replace(MUTS[0][1], MUTS[0][2])
    surv = caught_of(assassin, axes)
    assert not any(surv.values()), f"刺客隔离性破坏: 运行时捕手 {surv}"
    integ = gate_integrity(assassin, axes)        # 夹具级期望: main 轴 emb 2→0
    assert integ == ["main"], f"刺客必须且仅由绊线击杀: 触发轴 {integ}"
    out.append(("assassin", "+", "运行时零捕手(隔离)", integ))
    return out
if __name__ == "__main__":
    for row in battery():
        print(row)
    print("mutation_battery v3: 3 运行时变异全灭(emb-del 含绊线第二捕手) + share-pred 三段判定"
          "+ 绊线静默 + 刺客隔离击杀 + 红线 clean 通过")
