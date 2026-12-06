# -*- coding: utf-8 -*-
"""D2-01/D2-05 语义与入口测试 — 先红后绿，钉住 D2-00 冻结规则。

锚：D_GATE_V2_PREREG.md（时间线/状态机/缺失政策矩阵/BLOCKED 规则）
    delisting_semantics.md §5（T1–T10）+ 用户裁定新增三项横向性质测试
    （状态优先级 / 信息缺失单调性 / 来源真实性）。

纪律：
* T1–T5 锚定状态机语义（收益数值计算属 D2-04 实验层，此处锁定
  状态判定与处理动作的唯一性——收益正确性的前置条件）。
* T6/T7 走 Panel.from_dir strict 入口（不是 Panel 类直调）。
* CLI 端到端测试验证实际行为（strict 传播可观察），不只测类内部。
* X2 单调性：删除终止结算证据不允许资产从 UNKNOWN 变 KNOWN。
* X3 来源真实性：provenance 校验必须重算文件哈希，伪造不通过。
"""
import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from fin_audit._paths import repo_root

D2_SCHEMA = repo_root() / "03_EXPERIMENTS" / "d_gate" / "data_provenance.schema.json"


# ---------------------------------------------------------------- lifecycle 目标契约
def test_t1_normal_trading_day_is_normal():
    """T1 正常上市交易：状态 NORMAL，动作 normal。"""
    from fin_audit.lifecycle import classify_asset_day, treatment_action, NORMAL
    st = classify_asset_day("2024-01-05", listing_date="2024-01-01",
                            has_quote=True)
    assert st == NORMAL
    assert treatment_action(st) == "normal"


def test_t2_pre_listing_produces_no_fictitious_return():
    """T2 中途上市：上市前 PRE_LISTING，动作 not_held（不产生虚假收益）。"""
    from fin_audit.lifecycle import classify_asset_day, treatment_action, PRE_LISTING
    st = classify_asset_day("2023-12-01", listing_date="2024-01-01",
                            has_quote=False)
    assert st == PRE_LISTING
    assert treatment_action(st) == "not_held"


def test_t3_short_suspension_is_not_delisting():
    """T3 短期停牌：SUSPENDED（估值冻结），不得按退市处理。"""
    from fin_audit.lifecycle import (classify_asset_day, treatment_action,
                                     SUSPENDED)
    st = classify_asset_day("2024-02-05", listing_date="2024-01-01",
                            has_quote=False, quote_recovered_later=True)
    assert st == SUSPENDED
    assert treatment_action(st) == "freeze_valuation"
    # 明确不等于退市动作
    from fin_audit.lifecycle import DELISTED_KNOWN, DELISTED_UNKNOWN
    assert treatment_action(st) not in (
        treatment_action(DELISTED_KNOWN), treatment_action(DELISTED_UNKNOWN))


def test_t4_delisted_with_known_termination_settles_once():
    """T4 正式退市+终止价值可识别：DELISTED_TERMINATION_KNOWN，一次性结算。"""
    from fin_audit.lifecycle import (classify_asset_day, treatment_action,
                                     DELISTED_KNOWN)
    st = classify_asset_day("2020-08-10", listing_date="2010-01-01",
                            delist_date="2020-07-20", has_quote=False,
                            termination={"kind": "cash_recovery", "price": 1.20})
    assert st == DELISTED_KNOWN
    assert treatment_action(st) == "settle_termination"
    from fin_audit.lifecycle import termination_semantics
    sem = termination_semantics({"kind": "cash_recovery", "price": 1.20})
    assert sem["identifiable"] is True
    assert sem["settlement_kind"] == "cash_recovery"


def test_t5_unknown_termination_blocks_conclusions():
    """T5 终止价值未知：DELISTED_TERMINATION_UNKNOWN → BLOCKED（不填 0/NaN）。"""
    from fin_audit.lifecycle import (classify_asset_day, treatment_action,
                                     DELISTED_UNKNOWN)
    # 退市成立但无价格证据
    st = classify_asset_day("2020-08-10", listing_date="2010-01-01",
                            delist_date="2020-07-20", has_quote=False)
    assert st == DELISTED_UNKNOWN
    assert treatment_action(st) == "blocked"
    # 只有 kind 无 price 也必须 UNKNOWN（price 是"可核验"的必要条件）
    st2 = classify_asset_day("2020-08-10", listing_date="2010-01-01",
                             delist_date="2020-07-20", has_quote=False,
                             termination={"kind": "cash_recovery"})
    assert st2 == DELISTED_UNKNOWN
    # forbidden paths：任何输入组合下未知终止都不得映射到 normal/freeze
    assert treatment_action(st) not in ("normal", "freeze_valuation",
                                        "settle_termination", "not_held")


# ---------------------------------------------------------------- 入口与数据完整性
def _make_contract_dir(tmp: Path, *, dup_bar: bool = False,
                       nan_ret: bool = False) -> Path:
    """构造最小离线数据契约目录（T6/T7 用）。"""
    d = tmp / "contract"
    d.mkdir(parents=True)
    cal = pd.DataFrame({"date": pd.bdate_range("2024-01-01", periods=10)})
    cal.to_csv(d / "trading_calendar.csv", index=False)
    meta = pd.DataFrame({
        "asset_id": ["A1"], "listed_date": ["2024-01-01"],
        "delisted_date": [""], "is_delisted": [0]})
    meta.to_csv(d / "asset_meta.csv", index=False)
    n = 10
    rets = pd.DataFrame({
        "asset_id": ["A1"] * n,
        "bar_index": list(range(n)),
        "pred_time": [str(x.date()) for x in cal["date"]],
        "eval_time": [str(x.date()) for x in cal["date"]],
        "ret": [0.01 * (i % 3) for i in range(n)],
    })
    if dup_bar:
        rets.loc[3, "bar_index"] = 2          # 重复 bar_index
    if nan_ret:
        rets.loc[5, "ret"] = float("nan")
    rets.to_csv(d / "returns.csv", index=False)
    (d / "env_manifest.json").write_text("{}", encoding="utf-8")
    return d


def test_t6_duplicate_bars_fail_strict_from_dir(tmp_path):
    """T6 重复交易日：from_dir strict=True 阻断；默认路径保留旧行为。"""
    from fin_audit.panel import Panel
    d = _make_contract_dir(tmp_path, dup_bar=True)
    with pytest.raises(ValueError, match="bar_index 重复"):
        Panel.from_dir(d, strict=True)
    # 历史兼容路径：默认不 raise（但 Panel 内部记 Notice —— 旧行为保留）
    p = Panel.from_dir(d)
    assert any(n.kind == "DUPLICATE_BARS" for n in p.notices)


def test_t7_nonfinite_returns_fail_strict_from_dir(tmp_path):
    """T7 收益 NaN/Inf：from_dir strict=True 阻断。"""
    from fin_audit.panel import Panel
    d = _make_contract_dir(tmp_path, nan_ret=True)
    with pytest.raises(ValueError, match="NaN|Inf|有限"):
        Panel.from_dir(d, strict=True)


def test_t8_hand_picked_pool_cannot_claim_survivorship_fixed():
    """T8 股票池缺历史成分：禁止声明消除幸存者偏差。"""
    from fin_audit.lifecycle import survivorship_claim
    # v1 现实状态：手选池 + 2 退市股 + 无点时成分证据
    r = survivorship_claim(point_in_time=False, delisted_count=2,
                           delisting_evidence_verifiable=False)
    assert r["allowed"] is False
    assert r["label"] == "HAND_PICKED_POOL_ONLY"
    # 点时成分 + 退市证据可核验才可声明
    r2 = survivorship_claim(point_in_time=True, delisted_count=2,
                            delisting_evidence_verifiable=True)
    assert r2["allowed"] is True
    # 点时成分但退市证据不可核验 → 仍不可声明
    r3 = survivorship_claim(point_in_time=True, delisted_count=2,
                            delisting_evidence_verifiable=False)
    assert r3["allowed"] is False


def test_policy_signature_smoke_totality():
    """冒烟级（round-10 F1 降级改名——本测试**不构成 T9**）。

    历史：本测试原名 test_t9_policy_consistency_strategy_vs_benchmark，以
    「同一 states 对象调两次 policy_signature 再断言相等」冒充策略-基准一致性——
    对注入错误天然免疫（同函数调两次必相等），P0-3 验收条款要求移除或降级改名。
    真实 T9 = 引擎级独立执行日志对拍 + 错误注入检出：
    tests/test_d2_v3_engine.py::test_t9_error_injection_detected 与
    d_gate_realdata_v3.t9_compare（mismatch=0、注入检出=1，常驻 CI）。
    本测试只保留 policy_signature 全射性与 policies_consistent 判定函数的冒烟检查。
    """
    from fin_audit.lifecycle import (classify_asset_day, treatment_action,
                                     policy_signature)
    dates = ["2024-01-0%d" % i for i in range(1, 6)] + ["2024-02-01"]
    states = [classify_asset_day(d, listing_date="2024-01-01",
                                 delist_date="2024-02-01" if d == "2024-02-01" else None,
                                 has_quote=(d < "2024-02-01"),
                                 termination={"kind": "cash_recovery", "price": 0.8}
                                 if d == "2024-02-01" else None)
              for d in dates]
    sig = policy_signature(states)
    # 冒烟 1：签名必须由处理动作（而非状态名）构成
    assert sig == tuple(treatment_action(s) for s in states)
    # 冒烟 2：一致性检查函数本身行为正确（不同动作序列必须报不一致）
    from fin_audit.lifecycle import policies_consistent
    assert policies_consistent(sig, sig) is True
    mixed = sig[:-1] + ("normal",)
    assert policies_consistent(sig, mixed) is False


# ---------------------------------------------------------------- provenance（T10 + X3）
def _make_provenance(tmp: Path, *, sha_ok: bool = True,
                     fake_source: bool = False,
                     drop_source: bool = False) -> Path:
    snap = tmp / "600519.csv"
    snap.write_text("date,close\n2024-01-02,100.0\n", encoding="utf-8")
    sha = hashlib.sha256(snap.read_bytes()).hexdigest()
    asset = {"symbol": "600519", "market": "SSE",
             "source": "eastmoney.push2" if fake_source else "UNKNOWN",
             "source_verifiable": False,
             "interface_name": "UNKNOWN", "interface_version": "UNKNOWN",
             "fetch_date": None, "file": "600519.csv",
             "file_sha256": sha if sha_ok else "0" * 64,
             "rows": 1, "date_range": ["2024-01-02", "2024-01-02"],
             "fields_mapping": {}}
    if drop_source:
        asset.pop("source")
    prov = {"schema": "fin_audit_data_provenance/v2",
            "created_at": "2026-12-05",
            "prereg_ref": "D_GATE_V2_PREREG.md@2026-12-05",
            "dataset": {"window": ["2024-01-02", "2024-01-02"],
                        "adjust_method": "UNKNOWN", "price_unit": "CNY",
                        "return_calc": "close_to_close",
                        "corporate_actions": "implicit_in_adjusted_prices",
                        "transform_steps": []},
            "assets": [asset],
            "unknown_policy": {"statement": "UNKNOWN 表示来源无法核实。UNKNOWN 条目不得事后猜测补全；新建 provenance 文件不得把未知历史变成已知历史。含 UNKNOWN 来源资产的结果必须整体标注'来源未核实'。",
                               "unknown_count": 0 if fake_source else 1}}
    p = tmp / "data_provenance.json"
    p.write_text(json.dumps(prov, ensure_ascii=False), encoding="utf-8")
    return p


def test_t10_replaced_file_fails_hash_verification(tmp_path):
    """T10 数据文件被替换：file_sha256 重算比对失败。"""
    from fin_audit.provenance import validate_provenance, ProvenanceError
    p = _make_provenance(tmp_path, sha_ok=False)
    with pytest.raises(ProvenanceError, match="sha|SHA|哈希"):
        validate_provenance(p, schema_path=D2_SCHEMA, base_dir=tmp_path)


def test_x1_state_priority_is_unique():
    """横向1 状态优先级：多异常标记并存时给出唯一状态（预注册 §2 顺序）。"""
    from fin_audit.lifecycle import (classify_asset_day, NORMAL, SUSPENDED,
                                     PRE_LISTING, DELISTED_KNOWN,
                                     DELISTED_UNKNOWN, MISSING_UNRESOLVED,
                                     NO_QUOTE_LONGTERM)
    # 退市日 vs 停牌/长期无报价标记冲突：DELISTED 优先（date >= delist_date）
    st = classify_asset_day("2020-08-10", listing_date="2010-01-01",
                            delist_date="2020-07-20", has_quote=False,
                            quote_recovered_later=True, missing_streak=30)
    assert st == DELISTED_UNKNOWN          # delist 优先于停牌/长期无报价
    # 对照：同证据但日期在退市日之前 → SUSPENDED（尚未退市，停牌成立）
    st_pre = classify_asset_day("2020-06-01", listing_date="2010-01-01",
                                delist_date="2020-07-20", has_quote=False,
                                quote_recovered_later=True, missing_streak=30)
    assert st_pre == SUSPENDED
    # 停牌 vs 长期无报价：恢复报价证据优先
    st2 = classify_asset_day("2024-02-05", listing_date="2024-01-01",
                             has_quote=False, quote_recovered_later=True,
                             missing_streak=25)
    assert st2 == SUSPENDED
    # 无恢复证据 + 长期缺失 → NO_QUOTE_LONGTERM
    st3 = classify_asset_day("2024-02-05", listing_date="2024-01-01",
                             has_quote=False, missing_streak=25)
    assert st3 == NO_QUOTE_LONGTERM
    # 全体状态两两不等（唯一性）
    assert len({NORMAL, SUSPENDED, PRE_LISTING, DELISTED_KNOWN,
                DELISTED_UNKNOWN, MISSING_UNRESOLVED, NO_QUOTE_LONGTERM}) == 7


def test_x2_information_monotonicity_unknown_never_upgrades():
    """横向2 信息缺失单调性：删除终止结算证据不允许 KNOWN 保持/升级。"""
    from fin_audit.lifecycle import classify_asset_day, DELISTED_KNOWN
    full = {"kind": "cash_recovery", "price": 1.20, "date": "2020-08-01"}
    # 完整证据 → KNOWN
    st = classify_asset_day("2020-08-10", listing_date="2010-01-01",
                            delist_date="2020-07-20", has_quote=False,
                            termination=full)
    assert st == DELISTED_KNOWN
    # 系统性删证据扫描：删除任何**决定性证据**（kind/price）不得回到 KNOWN
    from itertools import combinations
    decisive = ["kind", "price"]             # KNOWN 判定的决定性字段
    for r in range(1, len(decisive) + 1):
        for drop in combinations(decisive, r):
            sub = {k: v for k, v in full.items() if k not in drop}
            st2 = classify_asset_day("2020-08-10", listing_date="2010-01-01",
                                     delist_date="2020-07-20", has_quote=False,
                                     termination=sub)
            assert st2 != DELISTED_KNOWN, f"删决定性证据 {drop} 后仍判 KNOWN"
    # 对照：删除无关元数据（date）不影响判定——信息单调性只约束决定性证据
    st3 = classify_asset_day("2020-08-10", listing_date="2010-01-01",
                             delist_date="2020-07-20", has_quote=False,
                             termination={"kind": "cash_recovery", "price": 1.20})
    assert st3 == DELISTED_KNOWN
    # 空 dict / None → UNKNOWN
    assert classify_asset_day("2020-08-10", listing_date="2010-01-01",
                              delist_date="2020-07-20", has_quote=False,
                              termination=None) == "DELISTED_TERMINATION_UNKNOWN"
    assert classify_asset_day("2020-08-10", listing_date="2010-01-01",
                              delist_date="2020-07-20", has_quote=False,
                              termination={}) == "DELISTED_TERMINATION_UNKNOWN"


def test_x3_provenance_forgery_fails_acceptance(tmp_path):
    """横向3 来源真实性：伪造/缺失 provenance 字段不能通过正式验收。"""
    from fin_audit.provenance import validate_provenance, ProvenanceError
    # 伪造：source_verifiable=False 却声称具体来源（把未知历史写成已知历史）
    with pytest.raises(ProvenanceError, match="source|来源"):
        validate_provenance(_make_provenance(tmp_path, fake_source=True),
                            schema_path=D2_SCHEMA, base_dir=tmp_path)
    # 缺必需字段 source
    with pytest.raises(ProvenanceError):
        validate_provenance(_make_provenance(tmp_path, drop_source=True),
                            schema_path=D2_SCHEMA, base_dir=tmp_path)
    # 诚实 UNKNOWN + 哈希一致 → 通过（但结果须标注来源未核实）
    rep = validate_provenance(_make_provenance(tmp_path),
                              schema_path=D2_SCHEMA, base_dir=tmp_path)
    assert rep["ok"] is True
    assert rep["unverified_source_assets"] == ["600519"]


# ---------------------------------------------------------------- CLI 端到端（实际行为）
def test_cli_strict_mode_is_visible_and_propagated(tmp_path):
    """CLI 端到端：--strict 下报告可观察 strict_mode=True；默认 False。

    纪律：测 CLI 实际行为，不只测 Panel 类内部；正式审计路径不允许
    内部静默降级到宽松模式。
    """
    from fin_audit import cli
    cfg = repo_root() / "03_EXPERIMENTS" / "cli_fixture" / "verify_config.json"
    out = tmp_path / "cli_out"
    rc_strict = cli.main(["verify", "--config", str(cfg), "--out", str(out),
                          "--strict"])
    rep = json.loads((out / "report.json").read_text(encoding="utf-8"))
    dg_stage = next(s for s in rep["stages"] if s["name"] == "d_gate")
    assert "strict_mode=True" in dg_stage.get("summary", "") or \
        dg_stage.get("strict_mode") is True
    out2 = tmp_path / "cli_out_default"
    rc_default = cli.main(["verify", "--config", str(cfg), "--out", str(out2)])
    rep2 = json.loads((out2 / "report.json").read_text(encoding="utf-8"))
    dg2 = next(s for s in rep2["stages"] if s["name"] == "d_gate")
    assert "strict_mode=True" not in dg2.get("summary", "")
    # 干净合成夹具下两种模式都应跑通
    assert rc_strict == 0 and rc_default == 0


# ------------------------------------------- CLI 违规数据端到端（补充审查 1）
# 承诺：违规数据进入正式 CLI 路径后必须阻断，不能通过宽松构造或异常
# 处理绕过去；失败原因留在报告里；失败报告不得长得像成功验收。
# 三条路径分别验证：站 1（契约）、站 3（Panel 数据完整性）、
# 贯通矩阵（与站 3 同一 Panel 语义，随站 3 阻断 SKIP——不产生独立违规面）。
def _run_cli_strict(tmp: Path, contract_dir: Path):
    from fin_audit import cli
    cfg = tmp / "cfg.json"
    cfg.write_text(json.dumps({"data_dir": str(contract_dir)}), encoding="utf-8")
    out = tmp / "cli_out"
    rc = cli.main(["verify", "--config", str(cfg), "--out", str(out), "--strict"])
    rep_path = out / "report.json"
    rep = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.is_file() else None
    return rc, rep


def test_cli_e2e_duplicate_bars_blocked_in_report(tmp_path):
    """T6 端到端：重复 bar_index → 正式 CLI 阻断 + 失败原因进报告。"""
    from fin_audit import cli
    d = _make_contract_dir(tmp_path, dup_bar=True)
    rc, rep = _run_cli_strict(tmp_path, d)
    assert rc == 4, f"strict 正式路径违规数据必须非零退出，实得 rc={rc}"
    assert rep is not None
    ps = next(s for s in rep["stages"] if s["name"] == "panel_split")
    assert ps["status"] == "EXCEPTION" and "bar_index 重复" in ps["summary"]
    assert ps.get("strict_mode") is True
    # 后续统计/聚合站 SKIP：不产出任何读数
    stat = next(s for s in rep["stages"] if s["name"] == "statistics")
    assert stat["status"] == "SKIP"
    # 失败报告不得长得像成功验收
    assert "阻断" in rep["verdict"] and "不是成功验收" in rep["verdict"]


def test_cli_e2e_nan_returns_blocked_in_report(tmp_path):
    """T7 端到端：NaN 收益 → 正式 CLI 阻断 + 失败原因进报告。"""
    from fin_audit import cli
    d = _make_contract_dir(tmp_path, nan_ret=True)
    rc, rep = _run_cli_strict(tmp_path, d)
    assert rc == 4
    ps = next(s for s in rep["stages"] if s["name"] == "panel_split")
    assert ps["status"] == "EXCEPTION" and "NaN/Inf" in ps["summary"]
    assert "阻断" in rep["verdict"]


def test_cli_e2e_contract_conflict_still_reported(tmp_path):
    """站 1 路径端到端：契约例外在 strict 下进报告（不静默吞）。"""
    from fin_audit import cli
    # 复制真实夹具（轴长满足封板件对拍）并篡改 declared_fields 制造契约冲突
    src = repo_root() / "03_EXPERIMENTS" / "panel_fixture"
    d = tmp_path / "fixture_conflict"
    d.mkdir()
    for f in ("trading_calendar.csv", "asset_meta.csv", "returns.csv",
              "env_manifest.json"):
        (d / f).write_bytes((src / f).read_bytes())
    man = json.loads((d / "env_manifest.json").read_text(encoding="utf-8"))
    man["declared_fields"]["interval"] = "half_open"     # 与冻结口径冲突
    (d / "env_manifest.json").write_text(json.dumps(man, ensure_ascii=False),
                                         encoding="utf-8")
    rc, rep = _run_cli_strict(tmp_path, d)
    assert rc == 4
    dg_s = next(s for s in rep["stages"] if s["name"] == "d_gate")
    assert dg_s["status"] == "EXCEPTION"
    assert dg_s.get("strict_mode") is True


# ------------------------------------------- schema 校验器 fail-closed（补充审查 2）
def test_schema_validator_rejects_unsupported_keywords(tmp_path):
    """fail-closed：未支持关键字必须明确报错，不得静默忽略。"""
    from fin_audit.provenance import validate_provenance, ProvenanceError
    p = _make_provenance(tmp_path)
    # 给 schema 塞一个校验器不认识的约束关键字
    schema = json.loads(D2_SCHEMA.read_text(encoding="utf-8"))
    schema["properties"]["created_at"]["minProperties"] = 1
    bad = tmp_path / "bad_schema.json"
    bad.write_text(json.dumps(schema, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ProvenanceError, match="未支持的约束关键字"):
        validate_provenance(p, schema_path=bad, base_dir=tmp_path)


def test_schema_validator_enforces_enum_const_pattern(tmp_path):
    """enum/const/pattern/additionalProperties/format 逐条执行（非摆设）。"""
    from fin_audit.provenance import validate_provenance, ProvenanceError
    p = _make_provenance(tmp_path)
    ok = validate_provenance(p, schema_path=D2_SCHEMA, base_dir=tmp_path)
    assert ok["ok"] is True

    # enum 违反：adjust_method 不在枚举内
    schema = json.loads(D2_SCHEMA.read_text(encoding="utf-8"))
    prov = json.loads(p.read_text(encoding="utf-8"))
    prov["dataset"]["adjust_method"] = "magic"
    bad = tmp_path / "prov_enum.json"
    bad.write_text(json.dumps(prov, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ProvenanceError, match="enum"):
        validate_provenance(bad, schema_path=D2_SCHEMA, base_dir=tmp_path)

    # const 违反：unknown_policy.statement 与冻结文本不符（政策软化 = 违规）
    prov2 = json.loads(p.read_text(encoding="utf-8"))
    prov2["unknown_policy"]["statement"] = "UNKNOWN 好像也行吧"
    bad2 = tmp_path / "prov_const.json"
    bad2.write_text(json.dumps(prov2, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ProvenanceError, match="const"):
        validate_provenance(bad2, schema_path=D2_SCHEMA, base_dir=tmp_path)

    # pattern 违反：symbol 不是 6 位代码
    prov3 = json.loads(p.read_text(encoding="utf-8"))
    prov3["assets"][0]["symbol"] = "ABC"
    bad3 = tmp_path / "prov_pat.json"
    bad3.write_text(json.dumps(prov3, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ProvenanceError, match="pattern"):
        validate_provenance(bad3, schema_path=D2_SCHEMA, base_dir=tmp_path)

    # additionalProperties=false：塞未声明字段
    prov4 = json.loads(p.read_text(encoding="utf-8"))
    prov4["fabricated_field"] = "y"
    bad4 = tmp_path / "prov_extra.json"
    bad4.write_text(json.dumps(prov4, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ProvenanceError, match="additionalProperties|未声明字段"):
        validate_provenance(bad4, schema_path=D2_SCHEMA, base_dir=tmp_path)


def test_provenance_hash_recomputed_from_real_bytes(tmp_path):
    """哈希必须基于真实文件字节重算（不信任声明值）：换文件内容即失败。"""
    from fin_audit.provenance import validate_provenance, ProvenanceError
    p = _make_provenance(tmp_path)          # 声明哈希 = 当前文件内容
    (tmp_path / "600519.csv").write_text("date,close\n2024-01-02,999.0\n",
                                         encoding="utf-8")
    with pytest.raises(ProvenanceError, match="SHA|sha|哈希"):
        validate_provenance(p, schema_path=D2_SCHEMA, base_dir=tmp_path)


# ---------------------------------------------------------------- v3.1 增补：第四类终止语义 market_exit
# 规则来源：D_GATE_V2_PREREG_SUPPLEMENT_v3_1.md §1（kind 集合扩展 +
# 信息缺失单调性不变）——kind/price 任一缺失 → unknown_termination。

def test_t11a_market_exit_with_verifiable_price_is_known():
    """整理期价格可核验（kind=market_exit + price>0）→ DELISTED_KNOWN，
    处理动作 = settle（按真实行情结算、份额清零）。"""
    from fin_audit.lifecycle import (classify_asset_day, DELISTED_KNOWN,
                                     termination_semantics,
                                     treatment_action, ACT_SETTLE)
    term = {"kind": "market_exit", "price": 0.18,
            "evidence": "退市整理期最后交易日收盘（窗口内真实行情）"}
    assert termination_semantics(term)["identifiable"] is True
    assert termination_semantics(term)["settlement_kind"] == "market_exit"
    st = classify_asset_day("2020-07-21", delist_date="2020-07-21",
                            has_quote=False, termination=term)
    assert st == DELISTED_KNOWN
    assert treatment_action(st) == ACT_SETTLE


def test_t11b_market_exit_without_price_is_unknown():
    """price 缺失 → market_exit 不识别为 KNOWN（删证据不升级，单调性）。"""
    from fin_audit.lifecycle import (classify_asset_day, DELISTED_UNKNOWN,
                                     termination_semantics)
    no_price = {"kind": "market_exit", "price": None}
    assert termination_semantics(no_price)["identifiable"] is False
    st = classify_asset_day("2020-07-21", delist_date="2020-07-21",
                            has_quote=False, termination=no_price)
    assert st == DELISTED_UNKNOWN
    # price<=0 同样不可识别（可核验价格为必要条件）
    bad = {"kind": "market_exit", "price": 0.0}
    assert termination_semantics(bad)["identifiable"] is False


def test_t11c_kind_outside_v3_1_set_is_still_unknown():
    """转板继续交易但无核验结算价（如三板挂牌价被误当回收价）→ 不可识别；
    未登记的 kind 字符串一律 unknown_termination，不许静默放行。"""
    from fin_audit.lifecycle import termination_semantics
    for term in ({"kind": "neeq_trading", "price": 1.94},
                 {"kind": "market_price_observable", "price": 0.48},
                 {"kind": "", "price": 0.18}):
        assert termination_semantics(term)["identifiable"] is False
        assert termination_semantics(term)["settlement_kind"] == "unknown_termination"


def test_t11d_market_exit_information_monotonicity():
    """v3.1 单调性专项：从 market_exit 证据中删 kind 或删 price，
    状态只允许不变（KNOWN）或更保守（UNKNOWN），绝不反向。"""
    from fin_audit.lifecycle import classify_asset_day, DELISTED_KNOWN, DELISTED_UNKNOWN
    full = {"kind": "market_exit", "price": 0.18}
    st_full = classify_asset_day("2020-07-21", delist_date="2020-07-21",
                                 has_quote=False, termination=full)
    assert st_full == DELISTED_KNOWN
    for trimmed in ({"price": 0.18}, {"kind": "market_exit"}, {}):
        st = classify_asset_day("2020-07-21", delist_date="2020-07-21",
                                has_quote=False, termination=dict(trimmed))
        assert st in (DELISTED_KNOWN, DELISTED_UNKNOWN)
        # 删了决定性证据后绝不允许仍是 KNOWN 除非证据完整——这里只有 {} 完整
        if trimmed != full:
            assert st == DELISTED_UNKNOWN, f"删证据后仍 KNOWN: {trimmed}"


def test_t11e_market_exit_in_window_state_conclusion_leitv():
    """v2 窗口结论锚（增补 §3）：乐视网 2020-07-21（摘牌日，delist_date
    窗口内）= DELISTED_KNOWN；最后交易日 2020-07-20 有行情 = NORMAL。"""
    from fin_audit.lifecycle import (classify_asset_day, DELISTED_KNOWN, NORMAL)
    term = {"kind": "market_exit", "price": 0.18}
    assert classify_asset_day("2020-07-20", delist_date="2020-07-21",
                              has_quote=True, termination=term) == NORMAL
    assert classify_asset_day("2020-07-21", delist_date="2020-07-21",
                              has_quote=False, termination=term) == DELISTED_KNOWN
    # 康得新（增补 §3）：退市日 2021-05-31 在窗口外——窗口内任一日
    # （delist_date > d）都不判 DELISTED_*；2019-07-08 起停牌判 SUSPENDED
    from fin_audit.lifecycle import SUSPENDED
    st = classify_asset_day("2019-08-15", delist_date="2021-05-31",
                            has_quote=False, quote_recovered_later=False,
                            missing_streak=30)
    assert st == "NO_QUOTE_LONGTERM"
    st2 = classify_asset_day("2018-09-10", delist_date="2021-05-31",
                             has_quote=False, quote_recovered_later=True,
                             missing_streak=70)
    assert st2 == SUSPENDED
