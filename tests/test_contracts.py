# -*- coding: utf-8 -*-
"""round-34：pandera 契约 / 数据质量报告 / MLflow CLI / Quarto 检测。"""
import json

import numpy as np
import pandas as pd
import pytest

from fin_audit.ingest import IngestError, build_contract, load_returns
from fin_audit.contracts import (
    contract_long_schema, data_quality_report, validate_contract_long,
    validate_returns_long)


def _long_df(rows):
    return pd.DataFrame(rows, columns=["asset_id", "date", "ret"])


def _fixture_dates():
    # 40 个不同交易日（两个月）——build_contract 最小规模夹具用
    return [f"2024-{m:02d}-{d:02d}" for m in (1, 2) for d in range(1, 21)]


VALID = _long_df([
    ("A001", "2024-01-01", 0.01), ("A001", "2024-01-02", -0.02),
    ("A001", "2024-01-03", 0.005),
    ("A002", "2024-01-01", 0.02), ("A002", "2024-01-02", 0.01),
    ("A002", "2024-01-03", -0.01),
])


# ---------- schema 正例 ----------
def test_returns_long_schema_accepts_valid():
    out = validate_returns_long(VALID.copy())
    assert out["ok"] is True and out["assets"] == 2 and out["rows"] == 6


def test_contract_long_schema_accepts_archived_form():
    df = pd.DataFrame({
        "asset_id": ["A001", "A001", "A002", "A002"],
        "bar_index": [0, 1, 0, 1],
        "pred_time": ["2024-01-01", "2024-01-02", "2024-01-01", "2024-01-02"],
        "eval_time": ["2024-01-02", "2024-01-03", "2024-01-02", "2024-01-03"],
        "ret": [0.01, -0.02, 0.02, 0.01],
    })
    r = validate_contract_long(df)
    assert r["ok"] is True and r["failures"] == []


# ---------- schema 反例（手写校验已覆盖的仍由手写先拦；inf 由新校验拦） ----------
def test_inf_return_rejected():
    bad = VALID.copy()
    bad.loc[0, "ret"] = np.inf
    with pytest.raises(IngestError, match="inf"):
        validate_returns_long(bad)


def test_contract_schema_reports_dup_keys_as_failure_not_exception():
    # 读时校验契约形态：唯一键破坏 → ok=False + 明细，不抛异常（读端点不挡渲染）
    df = pd.DataFrame({
        "asset_id": ["A001", "A001"],
        "bar_index": [0, 0],
        "pred_time": ["2024-01-01", "2024-01-01"],
        "eval_time": ["2024-01-02", "2024-01-02"],
        "ret": [0.01, 0.02],
    })
    r = validate_contract_long(df)
    assert r["ok"] is False and len(r["failures"]) >= 1


def test_missing_column_reports_failure():
    df = VALID.drop(columns=["ret"])
    with pytest.raises(IngestError):
        validate_returns_long(df)


# ---------- build_contract 落数据质量报告 + 进哈希账目 ----------
def test_build_contract_writes_quality_report(tmp_path):
    csv = tmp_path / "in.csv"
    # 两个资产各 40 行不同交易日——满足最小规模
    dates = _fixture_dates()
    rows = []
    for a in ("A001", "A002"):
        for d in dates:
            rows.append((a, d, 0.001))
    pd.DataFrame(rows, columns=["asset_id", "date", "ret"]).to_csv(csv, index=False)
    out = tmp_path / "contract"
    build_contract(load_returns(csv), out)
    qr = out / "data_quality_report.json"
    assert qr.is_file()
    j = json.loads(qr.read_text(encoding="utf-8"))
    assert j["schema"] == "fin_audit_data_quality/1" and j["ok"] is True
    assert j["frame"] == "contract_long/1"
    assert "pandera" in j["tool"] and j["note"]


def test_quality_report_enters_hash_ledger(tmp_path):
    # 新 run 的 input_hashes 应包含 data_quality_report.json（白名单 round-34 扩充）
    from fin_audit.report import input_hashes
    csv = tmp_path / "in.csv"
    dates = _fixture_dates()
    rows = []
    for a in ("A001", "A002"):
        for d in dates:
            rows.append((a, d, 0.001))
    pd.DataFrame(rows, columns=["asset_id", "date", "ret"]).to_csv(csv, index=False)
    out = tmp_path / "contract"
    build_contract(load_returns(csv), out)
    hs = input_hashes(out, out / "verify_config.json")
    assert "inputs/data_quality_report.json" in hs


# ---------- data_quality_report 兼容 returns_long 形态 ----------
def test_quality_report_on_long_frame():
    r = data_quality_report(VALID.copy(), source_frame="returns_long/1")
    assert r["ok"] is True and r["shape"]["assets"] == 2


# ---------- MLflow CLI：未装 mlflow 时如实 rc=2 ----------
def test_mlflow_ui_without_mlflow_is_honest():
    from fin_audit import cli
    try:
        import mlflow  # noqa: F401
        has_mlflow = True
    except ImportError:
        has_mlflow = False
    if has_mlflow:
        pytest.skip("mlflow 已安装——诚实报错分支不适用")
    rc = cli.main(["mlflow-ui", "--port", "8599"])
    assert rc == 2


def test_mlflow_export_without_mlflow_is_honest(tmp_path):
    from fin_audit import cli
    try:
        import mlflow  # noqa: F401
        has_mlflow = True
    except ImportError:
        has_mlflow = False
    if has_mlflow:
        pytest.skip("mlflow 已安装——诚实报错分支不适用")
    # 缺 report.json 的目录 → 结构错误 rc=2（不依赖 mlflow 先拦）
    rc = cli.main(["mlflow-export", "--run", str(tmp_path)])
    assert rc == 2


# ---------- Quarto：CLI 不在 → 诚实 None/退出码 2；在 → 真渲染 ----------
def test_quarto_unavailable_returns_none_or_renders(tmp_path):
    from fin_audit.render_quarto import quarto_available, render_report_html
    v = quarto_available()
    p = tmp_path / "report.md"
    p.write_text(VALID.to_csv(index=False), encoding="utf-8")
    if v is None:
        assert render_report_html(p, tmp_path) is None
    else:
        dst = render_report_html(p, tmp_path)
        assert dst is not None and dst.is_file()


def test_quarto_cli_exit_code_without_cli():
    from fin_audit.render_quarto import main, quarto_available
    if quarto_available() is not None:
        pytest.skip("quarto CLI 已安装——不可用分支不适用")
    rc = main([])
    assert rc == 2
