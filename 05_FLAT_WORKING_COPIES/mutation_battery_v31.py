# mutation_battery.py v3.1 — CI 变异作业(源码级, 冻结) — 2026-12-03
# v3.1 相对 v3: 证词层补丁(回套第五发; 契约=不改任何读数——五行逐字, 机器对拍验证):
#   A-1 share-pred 第4项改为计算值 sp_integ —— 硬编码读数是可变异谎言(元变异实证:
#      同一进程断言知真相[], 读数印['main']); 计算值让证词默认从真相流出。
#   A-2 循环绊线状态断言 EXPECT_INTEG(夹具层期望, 归 ledger) —— '绊线静默'由转录升为已断言。
#   A-3 刺客唯一捕手补静态排除: oracle_redline(assassin) 必须通过 —— '唯一'由外测升为已断言。
#   闭合边界(如实): 断言弱化(元变异2)仍全绿且输出逐字不变 → 闭合点在读数通道(protocol.md 注5),
#   不在机器断言; 再硬编码 append 仍可行 → 只有对方复现能抓。哨兵防疏忽, 复现防伪造。
# v3 相对 v2 的三处增量(其余逐字继承 v2):
#   1) gate_integrity(注4e, 用户补丁): 变异不得改变判定集合本身 —— clean 基准逐轴等集
#      (不许 ⊆ 蒙混), 触发即记为该变异的捕手。攻击面: 让 emb→0 且绕开 X2 的变异会既删
#      分支又缩门禁。与注4d 不冲突: gate 由 emb 推导用于真实轴合法空转(clean tie 轴 emb=0
#      合法缺席); 同一合成轴 + 仅源码变异前提下, 成员必须与 clean 等集。
#   2) 刺客金丝雀(注4e 的隔离验证): emb-del + X2 oracle 置恒真 —— 运行时零捕手(隔离性
#      断言), 唯一捕手 = gate_integrity。假想类从推演变实证。
#   3) KILL 矩阵读数按 v3.1 口径机器转录(v2 交付文本沿用了 v3 轴名字典时代读数, 作废):
#      emb-del 捕手 = X2(运行时) + gate_integrity(绊线, main 7→6); M1 因 emb=0 被
#      gate_keys 剔除, 不参与判定, 不得出现在期望捕手。
# 读数纪律(本轮新增): 本文件一切读数由运行产出; print 只陈述已断言过的命题。
# 判定态(注4c 不变): 断言层删除态; 运行时变异全灭 + share-pred 三段判定+绊线静默
#   + 刺客隔离击杀 = 通过。
# 已知上限(继承 v2): 红线按名检查 _ov, 改名即绕过(调用图同源检查归 D5-7);
#   双实现降笔误、降不了共识错误。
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
    EXPECT_INTEG = {"emb-del": ["main"], "emb-open": [], "iv-open": []}   # 补丁A-2: 夹具层期望, 归 ledger
    for name, old, new, n in MUTS:                # 运行时变异: 运行时捕手或绊线, 必须灭
        assert SRC.count(old) == n, f"{name} 替换点 {SRC.count(old)} != {n}"
        src = SRC.replace(old, new)
        caught = caught_of(src, axes)
        integ = gate_integrity(src, axes)
        assert any(caught.values()) or integ, f"{name} 存活: 无哨兵看见该分支"
        assert integ == EXPECT_INTEG[name], f"{name}: 绊线状态与预注册不符"   # 补丁A-2
        out.append((name, n, caught, integ))
    assert SRC.count(SHARE_PRED[0]) == 1, "share-pred 替换点漂移"
    shared = SRC.replace(*SHARE_PRED)             # 重构类三段判定 + 绊线静默, 全部必须成立:
    assert not any(caught_of(shared, axes).values()), "share-pred: clean 必须全绿(合法重构)"
    sp_integ = gate_integrity(shared, axes)        # 补丁A-1: 读数由计算产生
    assert sp_integ == [], "share-pred: 绊线不得误报重构类(emb 未变)"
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
    out.append(("share-pred", 1, "运行时存活(特征断言) / 唯一捕手 = AST 红线", sp_integ))
    # 刺客金丝雀(注4e 隔离验证): emb→0 且 X2 置恒真 → 运行时零捕手(隔离) + 唯一捕手 = 绊线
    assert SRC.count(X2_DISABLE[0]) == 1, "X2 置换点漂移"
    assassin = SRC.replace(*X2_DISABLE).replace(MUTS[0][1], MUTS[0][2])
    surv = caught_of(assassin, axes)
    assert not any(surv.values()), f"刺客隔离性破坏: 运行时捕手 {surv}"
    integ = gate_integrity(assassin, axes)        # 夹具级期望: main 轴 emb 2→0
    assert integ == ["main"], f"刺客必须且仅由绊线击杀: 触发轴 {integ}"
    oracle_redline(assassin)   # 补丁A-3: 静态层排除(红线不触发) → "唯一捕手 = 绊线" 为已断言命题
    out.append(("assassin", "+", "运行时零捕手(隔离)", integ))
    return out
if __name__ == "__main__":
    for row in battery():
        print(row)
    print("mutation_battery v3.1: 3 运行时变异全灭(emb-del 含绊线第二捕手) + share-pred 三段判定"
          "+ 绊线静默 + 刺客隔离击杀 + 红线 clean 通过")
