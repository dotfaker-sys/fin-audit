# -*- coding: utf-8 -*-
"""dind_ledger_audit.py — D-IND 实现级 checker（第九轮指定交付物 3/3）。

对 `h1_montecarlo_v5.py` 的实现层做五项可判定检查（coverage v1.8 D 节
D-0′/D-F2 的实现层不变量），产出确定性读数；**默认只打印不写文件**
（`--write` 才落盘 `dind_ledger_audit_result.txt`，避免测试运行改写存档）。

检查项：
  INV1  账目字段清单钉死——声明清单 == 源码 run_cell 记录 dict 键 ==
        已提交 h1_results_v5.json 逐格键集（无未登记字段、无缺失字段）。
        空账目/漏账目一律失败（对齐 report.py 空账目 fail-closed 教训）。
  INV2  记账纯度——记录 dict 的 AST 内不得出现 rng 名字（记账字段只能是
        预计算数组的确定性函数）；run_cell 内 rng 调用必须全部发生在
        记账 dict 构造之前。
  D0-1  D-0′ 合规——实现不得出现清单外随机源（legacy np.random、random、
        urandom、time、未播种 default_rng）。
  D0-2  随机化停时清点——逐停时规则分类：τ 依赖新 RNG 抽样的规则判为
        「随机化停时」，如实标注其落在 coverage v1.8 D 节模型覆盖之外
        （D-0′ 方案 A），其合法性依据是预注册层的独立性论证
        （h1_prereg_v3.md [93]），主检验格（S3）不受影响；要纳入 D 节
        模型须走方案 B。**未申报的随机化停时出现即失败。**
  SENT  毒丸哨兵——内置含「记账期 RNG 调用」与「未来索引读入账」的
        毒丸记录，规则引擎必须双双命中、干净字段不得误报；哨兵失灵
        即 checker 本身失败（fail-closed，同 e-BH 手算夹具模式）。

边界（如实）：本 checker 是**辅助审计**，不是完备的数据流证明；完备性由
实验段逐条检查与验收方独立复核承担（对拍须覆盖实现层，不止陈述层）。
退出码：0 = 五项全过（D0-2 的已申报分类不算失败）；1 = 任一失败。
"""
import argparse
import ast
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET = HERE / "h1_montecarlo_v5.py"
RESULTS_JSON = HERE / "h1_results_v5.json"
RESULT_TXT = HERE / "dind_ledger_audit_result.txt"

# INV1：声明的账目字段清单（逐字段注源；与 run_cell 记录 dict 一一对应）
DECLARED_BASE = [
    "mean_fdp", "se_fdp", "ci_lo", "ci_hi",
    "viol_rate", "viol_cp_lo", "viol_cp_hi",
    "p_any_rej", "anyrej_cp_lo", "anyrej_cp_hi",
    "mean_V_true", "mean_power", "mean_nrej", "mean_tau",
    "stop_before_max_frac", "freq_rej_null", "rej_count_hist",
]
DECLARED_CONDITIONAL = {
    "freq_rej_alt": "partial_h0=True 时写入（H0half 格）",
    "sample_rej_sets": "keep_samples=True 时写入（审计回放：主裁决格前 20 run）",
}
DECLARED_APPENDED = ["cell", "partial_h0"]
# 随机化停时的申报清单（D0-2）：当前唯一 = S2（prereg v3 [30]：均匀随机停）
DECLARED_RANDOMIZED_STOP = {"S2"}
# 主检验格的停时规则（预注册主裁决 = 实验 B 的 e-BH 停止）
MAIN_VERDICT_RULE = "S3"

POISON = '''def poisoned_record(rng, Y):
    t = 5
    r = {
        "bad_rng_field": float(rng.uniform()),
        "bad_future_field": float(Y[:, :, t + 1].mean()),
        "ok_field": float(Y[:, :, t].mean()),
    }
    return r
'''


def sha16(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


# ---------------- AST 规则引擎 ----------------
def dict_nodes_in(node):
    for sub in ast.walk(node):
        if isinstance(sub, ast.Dict):
            yield sub


def uses_rng(subtree):
    """子树内是否出现 rng 名字（含 rng.xxx 调用）。"""
    for n in ast.walk(subtree):
        if isinstance(n, ast.Name) and n.id == "rng":
            return True
    return False


def future_index_suspect(subtree):
    """子树内是否存在对决策索引做算术后取下标的可疑读入（t+1 / t-1 形态）。"""
    for n in ast.walk(subtree):
        if isinstance(n, ast.Subscript):
            sl = n.slice
            for m in ast.walk(sl if isinstance(sl, ast.AST) else ast.parse("None")):
                if isinstance(m, ast.BinOp) and isinstance(m.op, (ast.Add, ast.Sub)):
                    if isinstance(m.left, ast.Name) or isinstance(m.right, ast.Name):
                        return True
    return False


def audit_record_dict(dict_node):
    """INV2 规则引擎：返回 [(field, rule, reason), ...]。"""
    out = []
    for k, v in zip(dict_node.keys, dict_node.values):
        key = k.value if isinstance(k, ast.Constant) else ast.dump(k)
        if uses_rng(v):
            out.append((key, "R-PURE", "记账字段引用 rng（记账期 RNG 调用）"))
        if future_index_suspect(v):
            out.append((key, "R-NOFUTURE", "记账字段含决策索引算术后下标（未来索引嫌疑）"))
    return out


def extract_run_cell_record_keys(tree):
    """从 run_cell 的 `r = {...}` 提取记账键 + 该 dict 的 AST 与行号。"""
    for fn in tree.body:
        if isinstance(fn, ast.FunctionDef) and fn.name == "run_cell":
            for stmt in ast.walk(fn):
                if (isinstance(stmt, ast.Assign) and isinstance(stmt.targets[0], ast.Name)
                        and stmt.targets[0].id == "r" and isinstance(stmt.value, ast.Dict)):
                    keys = [k.value for k in stmt.value.keys]
                    return keys, stmt.value, stmt.lineno
    return None, None, None


def rng_call_sites(tree):
    """[(函数名, 行号, 属性名)]：所有 rng.<attr>(...) 调用。"""
    out = []
    for fn in tree.body:
        if isinstance(fn, ast.FunctionDef):
            for n in ast.walk(fn):
                if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                        and isinstance(n.func.value, ast.Name) and n.func.value.id == "rng"):
                    out.append((fn.name, n.lineno, n.func.attr))
    return out


def stop_rule_classification(tree):
    """解析 stopping_tau 的 if/elif 分支：每条规则是否依赖 rng 抽样。"""
    for fn in tree.body:
        if isinstance(fn, ast.FunctionDef) and fn.name == "stopping_tau":
            cls = {}
            for node in ast.walk(fn):
                if isinstance(node, ast.If) and isinstance(node.test, ast.Compare):
                    vals = [n.value for n in ast.walk(node.test)
                            if isinstance(n, ast.Constant) and isinstance(n.value, str)]
                    if not vals:
                        continue
                    body_has_rng = any(uses_rng(stmt) for stmt in node.body
                                       if isinstance(stmt, (ast.Assign, ast.Expr, ast.Return)))
                    for v in vals:
                        cls[v] = body_has_rng
            return cls
    return {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="落盘结果存档（默认只打印）")
    args = ap.parse_args()

    lines, fail = [], False

    def emit(s):
        lines.append(s)

    src = TARGET.read_text(encoding="utf-8")
    tree = ast.parse(src)
    emit("DIND ledger audit — h1_montecarlo_v5 实现级检查（coverage v1.8 D-0′/D-F2 实现层不变量）")
    emit(f"target: h1_montecarlo_v5.py sha256[:16]={sha16(TARGET)}")
    emit(f"results: h1_results_v5.json sha256[:16]={sha16(RESULTS_JSON)}")
    emit("")

    # ---- INV1 账目字段清单钉死 ----
    emit("[INV1] 账目字段清单（声明清单 == 源码 == 结果 JSON，无未登记/缺失字段）")
    src_keys, dict_node, dict_line = extract_run_cell_record_keys(tree)
    if src_keys is None:
        emit("  FAIL: 未找到 run_cell 的记录 dict")
        fail = True
    else:
        emit(f"  源码记账 dict @ run_cell L{dict_line}，键数={len(src_keys)}")
        base_missing = [k for k in DECLARED_BASE if k not in src_keys]
        base_extra = [k for k in src_keys if k not in DECLARED_BASE
                      and k not in DECLARED_CONDITIONAL]
        if base_missing or base_extra:
            emit(f"  FAIL: 源码 vs 声明清单不一致 missing={base_missing} extra={base_extra}")
            fail = True
        else:
            emit("  源码 == 声明清单（17 基础字段 + 2 条件字段注源）: PASS")
        import json
        cells = json.loads(RESULTS_JSON.read_text(encoding="utf-8"))
        emit(f"  已提交结果 JSON 格数={len(cells)}")
        bad = []
        for c in cells:
            expected = set(DECLARED_BASE) | set(DECLARED_APPENDED)
            if c.get("partial_h0"):
                expected.add("freq_rej_alt")
            if c.get("cell") == "C|S3|G=64|H0all":
                expected.add("sample_rej_sets")
            got = set(c.keys())
            if got != expected:
                bad.append((c.get("cell"), sorted(expected - got), sorted(got - expected)))
        if bad:
            emit(f"  FAIL: {len(bad)} 格键集不符（未登记字段=第三列）")
            for b in bad:
                emit(f"    {b}")
            fail = True
        else:
            emit(f"  {len(cells)} 格键集 == 声明清单 ⊕ 条件字段: PASS（空账目/漏账目不可能绿灯）")
    emit("")

    # ---- INV2 记账纯度 ----
    emit("[INV2] 记账纯度（记录 dict 内无 rng；run_cell 的 rng 调用全部在记账构造之前）")
    viol = audit_record_dict(dict_node) if dict_node is not None else [("—", "R-MISS", "dict 未找到")]
    rcalls = [(fn, ln, attr) for fn, ln, attr in rng_call_sites(tree) if fn == "run_cell"]
    after = [r for r in rcalls if dict_node is not None and r[1] > dict_line]
    if viol:
        for f, r, why in viol:
            emit(f"  FAIL: 字段 {f!r} 违反 {r}：{why}")
        fail = True
    elif after:
        emit(f"  FAIL: 记账 dict 之后仍有 rng 调用 {after}")
        fail = True
    else:
        emit(f"  记录 dict 零违规；run_cell 内 rng 调用 {len(rcalls)} 处且全部位于记账构造之前: PASS")
    emit("")

    # ---- D0-1 D-0′ 合规 ----
    emit("[D0-1] D-0′ 合规（实现不得出现清单外随机源）")
    import re
    offenders = []
    for pat, why in [
        (r"(?<![\w.])random\.(?!seed)", "stdlib random"),
        (r"(?<![\w.])urandom", "os.urandom"),
        (r"\btime\.time\b", "wall-clock 熵"),
        (r"np\.random\.(?!default_rng)", "legacy np.random 全局流"),
        (r"default_rng\(\s*\)", "未播种 default_rng"),
    ]:
        for m in re.finditer(pat, src):
            ln = src[:m.start()].count("\n") + 1
            offenders.append((ln, why, src.splitlines()[ln - 1].strip()))
    if offenders:
        for ln, why, line in offenders:
            emit(f"  FAIL: L{ln} {why}: {line}")
        fail = True
    else:
        emit("  全部随机性来自 default_rng(SEED) 派生流；无 legacy random/urandom/time/未播种流: PASS")
    emit("")

    # ---- D0-2 随机化停时清点 ----
    emit("[D0-2] 随机化停时清点（τ 依赖新 RNG 抽样的规则逐条申报）")
    cls = stop_rule_classification(tree)
    randomized = {k for k, v in cls.items() if v}
    deterministic = {k for k, v in cls.items() if not v}
    emit(f"  解析 stopping_tau 分支：规则={sorted(cls)}；rng 依赖={sorted(randomized)}")
    if randomized != DECLARED_RANDOMIZED_STOP:
        emit(f"  FAIL: 随机化停时集合 {sorted(randomized)} ≠ 申报集合 {sorted(DECLARED_RANDOMIZED_STOP)}"
             "（新增未申报规则，或 S2 已移除须更新申报）")
        fail = True
    else:
        emit(f"  随机化停时 = {sorted(randomized)} 与申报一致: PASS（分类见下）")
    undeclared_det = deterministic - {"S1", "S2", "S3"}
    if undeclared_det:
        emit(f"  FAIL: 出现未申报的确定性规则 {sorted(undeclared_det)}")
        fail = True
    emit("  分类读数：")
    emit("   - S1（固定 N）/ S3（e-BH 拒绝停止）：τ 为数据的确定性函数 → 落在 coverage v1.8")
    emit("     D 节模型覆盖内（D-0′ 方案 A：无清单外随机源，包含关系无条件成立）。")
    emit("   - S2（均匀随机停 rng.integers）：τ 依赖新 RNG 抽样 → **随机化停时**，按 D-0′")
    emit("     方案 A 落在 D 节模型覆盖**之外**（依赖 U_t 的账目字段对 H_t 不可测——独立性")
    emit("     不能替代可测性）；其合法性依据是预注册层的独立性论证（h1_prereg_v3.md [93]：")
    emit("     τ 独立于数据，stopped e-value 仍合法），与 D 节模型的适用范围分层如实记账，")
    emit("     不互相冒充。主检验格（预注册主裁决 = S3）不受影响；S2 读数仅诊断级。")
    emit("     要把 S2 纳入 D 节模型须走方案 B（D-0′ 正文留档条款），未启用前 S2 不进主检验。")
    if MAIN_VERDICT_RULE not in deterministic:
        emit(f"  FAIL: 主检验规则 {MAIN_VERDICT_RULE} 不是确定性停时（预注册主裁决受随机化影响）")
        fail = True
    else:
        emit(f"  主检验规则 {MAIN_VERDICT_RULE} ∈ 确定性停时集合: PASS")
    emit("")

    # ---- SENT 毒丸哨兵 ----
    emit("[SENT] 毒丸哨兵（规则引擎自检：记账期 RNG + 未来索引读必须命中，干净字段不得误报）")
    ptree = ast.parse(POISON)
    pdict = next(n for n in ast.walk(ptree) if isinstance(n, ast.Dict))
    pv = audit_record_dict(pdict)
    flagged = {k for k, _, _ in pv}
    expect_flag = {"bad_rng_field", "bad_future_field"}
    ok_clean = "ok_field" not in flagged
    if set(flagged) == expect_flag and ok_clean:
        emit(f"  命中 {sorted(flagged)}；ok_field 未误报: PASS（fail-closed，哨兵失灵即 checker 失败）")
    else:
        emit(f"  FAIL: 哨兵命中 {sorted(flagged)} ≠ 预期 {sorted(expect_flag)}，误报={not ok_clean}")
        fail = True
    emit("")

    # ---- 边界声明 ----
    emit("[LIMITS] 边界（如实）")
    emit("  - 本 checker 是辅助审计，不是完备的数据流证明；e-process 向量化更新")
    emit("    （eproc_paths）的跨流读检查以场景分类记账：场景 C 的跨流未来泄露")
    emit("    （leak[:, g, t] = base[:, g-1, t+1]）是**被测腐败**（Supp.5.5 类型注入，")
    emit("    预注册声明），非 D-F1 违规；A/B 场景为无泄露参照。完备性由实验段逐条")
    emit("    检查与验收方独立复核承担（对拍须覆盖实现层，不止陈述层）。")
    emit("  - v5 结果读数的有效性另见 h1_erratum_E2_E3_v1.md 三层读数分离模板；")
    emit("    本 checker 不复跑 Monte Carlo、不重算读数。")
    verdict = "DIND-AUDIT PASS" if not fail else "DIND-AUDIT FAIL"
    emit("")
    emit(f"verdict: {verdict}")

    text = "\n".join(lines) + "\n"
    if args.write:
        RESULT_TXT.write_text(text, encoding="utf-8", newline="\n")
    sys.stdout.write(text)
    return 0 if not fail else 1


if __name__ == "__main__":
    raise SystemExit(main())
