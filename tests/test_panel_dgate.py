# -*- coding: utf-8 -*-
"""行动清单 04 门禁：多资产不等长面板 + 离线契约 + 自动 exception schema v2。

纪律继承：
  * 一致性覆盖必须**构造**，不能观察 —— A002 合法退市专门构造「全局口径会误伤」；
  * 哨兵自己必须是**结构**，不是字面量 —— 冻结值从 protocol.md 解析，注入改值文本后判定必须翻转；
  * D1 字段不填假值 —— env hash 读不到记 UNKNOWN 并阻塞，不拿本机 git 冒充；
  * 合成夹具不冒充真实行情 —— 每条记录带 fixture=True，D 门（行动清单 05）仍 BLOCKED。
"""
import json
import shutil
from pathlib import Path

import pytest

from fin_audit import d_gate as G
from fin_audit import panel as P
from fin_audit._paths import repo_root
from fin_audit.prereg import PREREG

FIX = repo_root() / "03_EXPERIMENTS" / "panel_fixture"


# ---------------------------------------------------------------- 面板
@pytest.fixture(scope="module")
def pan():
    return P.Panel.from_dir(FIX)


def test_ragged_panel_two_coverage_bases(pan):
    """构造性核心：合法退市 / 晚上市在全局分母下会被误伤，声明窗口口径不会。"""
    t = pan.coverage_table().set_index("asset_id")
    assert len(t) == 5 and set(t["status"]) == {"active", "discarded"}
    a2, a3 = t.loc["A002_DELISTED"], t.loc["A003_LATE"]
    assert a2["is_delisted"] and a2["coverage_window"] == 1.0
    assert a2["coverage_global"] < PREREG.min_asset_coverage       # 0.35
    assert a2["status"] == "active", "用全局日历做分母会把合法退市误废弃"
    assert a3["coverage_window"] == 1.0 and a3["coverage_global"] < 1.0
    assert a3["status"] == "active"
    assert t.loc["A001_FULL"]["coverage_window"] == t.loc["A001_FULL"]["coverage_global"] == 1.0


def test_low_coverage_asset_is_discarded_and_logged(pan):
    a4 = pan.axis("A004_GAPPY")
    assert a4.coverage_window < PREREG.min_asset_coverage
    assert a4.status == "discarded" and "预注册阈值" in a4.reason
    assert [a.asset_id for a in pan.discarded()] == ["A004_GAPPY"]
    rows = pan.kill_ledger.rows()
    assert len(rows) == 1 and rows[0]["asset_id"] == "A004_GAPPY"
    assert rows[0]["coverage_basis"] == PREREG.coverage_basis
    assert rows[0]["fixture"] is True and rows[0]["source"] == str(FIX)


def test_kill_ledger_is_append_only(pan):
    led = pan.kill_ledger
    with pytest.raises(ValueError, match="append-only"):
        led.append(asset_id="A004_GAPPY", status="discarded", reason="重复写")
    snap = led.rows()
    assert isinstance(snap, tuple)
    snap[0]["status"] = "TAMPERED"           # 外部改快照不得污染账本
    assert led.rows()[0]["status"] == "discarded"


def test_unlabeled_delisting_is_notice_not_exception(pan):
    """结构性告警不进 schema v2（field 只能取四冻结字段之一），也不自动改元数据。"""
    kinds = [n.kind for n in pan.notices]
    assert "SUSPECTED_UNLABELED_DELISTING" in kinds
    a5 = pan.axis("A005_UNLABEL")
    assert a5.status == "active" and a5.delisted_date == "" and a5.is_delisted is False
    assert all(n.fixture for n in pan.notices)


def test_panel_audit_matches_sealed_on_strictly_aligned_axis(pan):
    """与封板件 13 字段逐元素相等；相等只在该夹具成立，不推广为公式验真。"""
    c = pan.compare_with_sealed("A001_FULL", 20, 30, 2)
    assert c["all_equal"] is True, [k for k, v in c["fields"].items() if not v]
    assert "F 门" in c["note"]
    r = pan.audit_asset("A001_FULL", 20, 30, 2, interval="half_open")
    assert r["interval"] == "half_open"      # 契约参数透传 v0.2.0 适配层


def test_required_columns_and_files_are_loud(tmp_path):
    for f in PREREG.required_files:
        shutil.copy(FIX / f, tmp_path / f)
    bad = (tmp_path / "asset_meta.csv").read_text(encoding="utf-8").replace("delisted_date", "end_date")
    (tmp_path / "asset_meta.csv").write_text(bad, encoding="utf-8")
    with pytest.raises(ValueError, match="asset_meta 缺必需列"):
        P.Panel.from_dir(tmp_path)
    (tmp_path / "returns.csv").unlink()
    with pytest.raises(FileNotFoundError, match="离线数据契约缺文件"):
        G.validate_protocol_contract(tmp_path)


# ---------------------------------------------------------------- 冻结字段解析
def test_frozen_fields_parsed_from_protocol_not_hardcoded():
    f = G.load_frozen_fields()
    assert len(f) == 4 and set(f) == {"eval_time.unit", "interval", "leak.count", "embargo.unit"}
    src = (repo_root() / "fin_audit" / "d_gate.py").read_text(encoding="utf-8")
    for v in ('"closed"', '"business_day"', '"bar_index"', '"obs"'):
        assert v not in src, f"冻结取值 {v} 不得作为常量出现在校验器源码里"
    assert "rev-parse" not in src and "subprocess" not in src
    alt = (repo_root() / "01_SEALED_PROTOCOL" / "protocol.md").read_text(encoding="utf-8")
    alt = alt.replace("interval       = closed", "interval       = half_open")
    assert G.load_frozen_fields(text=alt)["interval"] == "half_open"
    r = G.validate_protocol_contract(FIX, strict=False, frozen_text=alt)
    assert [e.field for e in r.exceptions] == ["interval"], "判定必须来自工件，不来自代码常量"
    with pytest.raises(ValueError, match="未找到"):
        G.load_frozen_fields(text="# 无冻结段\n随便一段文本")


# ---------------------------------------------------------------- 契约与 schema v2
def test_clean_contract_passes():
    r = G.validate_protocol_contract(FIX, strict=False)
    assert r.ok is True and r.exceptions == ()
    assert r.fixture is True and r.declared_count == 4
    assert r.frozen_fields == G.load_frozen_fields()
    assert "符合性" in r.note


def _staged(tmp_path, manifest_name):
    for f in PREREG.required_files:
        shutil.copy(FIX / f, tmp_path / f)
    shutil.copy(FIX / manifest_name, tmp_path / "env_manifest.json")
    return tmp_path


def test_conflict_generates_schema_v2_records(tmp_path):
    d = _staged(tmp_path, "env_manifest_conflict.json")
    with pytest.raises(G.ProtocolContractError) as ei:
        G.validate_protocol_contract(d, strict=True)
    r = ei.value.report
    assert r.ok is False and len(r.exceptions) == 1
    e = r.exceptions[0]
    assert set(e.as_schema()) == set(G.SCHEMA_V2_FIELDS)
    assert e.field in r.frozen_fields
    assert e.observed != e.frozen and e.observed.endswith("_conflict")
    assert e.source.endswith(f"env_manifest.json#declared_fields.{e.field}")
    assert e.disposition == PREREG.disposition_default
    assert e.fixture is True and "机器比对" in e.reason
    assert e.env_commit_hash == "FIXTURE_ONLY_20261204" and e.env_commit_hash != PREREG.unknown_token


def test_env_hash_unknown_blocks_and_is_not_faked(tmp_path):
    d = _staged(tmp_path, "env_manifest_nohash.json")
    with pytest.raises(G.ProtocolContractError) as ei:
        G.validate_protocol_contract(d, strict=True)
    r = ei.value.report
    e = r.exceptions[0]
    assert e.env_commit_hash == PREREG.unknown_token == "UNKNOWN"
    kinds = [(n.kind, n.blocking) for n in r.notices]
    assert ("ENV_HASH_UNAVAILABLE", True) in kinds
    assert r.ok is False
    assert all(x.fixture for x in r.exceptions) and all(n.fixture for n in r.notices)


def test_synthetic_fixture_is_not_dressed_as_real():
    readme = FIX / "README.md"
    assert readme.is_file()
    txt = readme.read_text(encoding="utf-8")
    assert "合成" in txt and "不冒充" in txt and "BLOCKED" in txt
    r = G.validate_protocol_contract(FIX, strict=False)
    assert r.fixture is True
    man = json.loads((FIX / "env_manifest.json").read_text(encoding="utf-8"))
    assert man["fixture"] is True and man["env_commit_hash"].startswith("FIXTURE_ONLY_")


def test_sealed_files_unchanged():
    from fin_audit.guards import sealed_hashes_unchanged
    ok, bad = sealed_hashes_unchanged()
    assert ok, bad
