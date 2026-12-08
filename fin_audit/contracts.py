# -*- coding: utf-8 -*-
"""contracts.py — pandera 形式化数据契约（round-34，MIT 许可依赖）。

定位（选型裁定 STACK_ADOPTION_RULING.md）：
* pandera 是**加法**不是替换——ingest.load_returns 的行级可行动报错原样保留，
  本模块在其后做第二道形式化 schema 校验，并产出可归档的
  ``data_quality_report.json``（进哈希账目，随复核包可复验）。
* schema 校验只裁"数据形态"，不裁统计结论、不裁语义真实性（后者是
  data_kind / 来源核实的地盘）。
* 统计行为零改动：校验不变换数据；fixture 读数与既有测试断言不变。
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

__all__ = ["validate_returns_long", "validate_contract_long",
           "data_quality_report", "PanderaUnavailable"]

PANDERA_NOTE = ("schema 级校验（pandera）：只裁数据形态（列/类型/有限值/唯一键），"
                "不裁统计结论，不裁数据语义真实性。")


class PanderaUnavailable(ImportError):
    """pandera 未安装（可选依赖，懒加载）。"""


def _pa():
    try:
        import pandera.pandas as pa
        import pandera.extensions as _  # noqa: F401  确认扩展可用
        return pa
    except ImportError as ex:
        raise PanderaUnavailable(
            "pandera 未安装（可选依赖）——pip install 'pandera[pandas]'") from ex


def returns_long_schema():
    """load_returns 归一化长表 [asset_id(str), date(YYYY-MM-DD), ret(float)]。"""
    pa = _pa()
    return pa.DataFrameSchema(
        {
            "asset_id": pa.Column(str, pa.Check.str_length(min_value=1),
                                  coerce=False, nullable=False),
            "date": pa.Column(str, pa.Check.str_matches(r"^\d{4}-\d{2}-\d{2}$"),
                              coerce=False, nullable=False),
            "ret": pa.Column(float, pa.Check(lambda s: s.map(lambda v: v == v and abs(v) != float("inf")),
                                             element_wise=False, name="finite"),
                             coerce=True, nullable=False),
        },
        unique=["asset_id", "date"],          # 同资产同日只允许一条观测
        strict=False,                          # 容忍额外列（如用户自带字段）
        ordered=False,
    )


def contract_long_schema():
    """web_runs 存档契约长表 [asset_id, bar_index, pred_time, eval_time, ret]。"""
    pa = _pa()
    return pa.DataFrameSchema(
        {
            "asset_id": pa.Column(str, pa.Check.str_length(min_value=1), nullable=False),
            "bar_index": pa.Column(int, pa.Check.ge(0), coerce=True, nullable=False),
            "pred_time": pa.Column(str, pa.Check.str_matches(r"^\d{4}-\d{2}-\d{2}$"),
                                   nullable=False),
            "eval_time": pa.Column(str, pa.Check.str_matches(r"^\d{4}-\d{2}-\d{2}$"),
                                   nullable=False),
            "ret": pa.Column(float, pa.Check(lambda s: s.map(lambda v: v == v and abs(v) != float("inf")),
                                             element_wise=False, name="finite"),
                             coerce=True, nullable=False),
        },
        unique=["asset_id", "bar_index"],    # 同资产同 bar 只允许一条观测（读时校验）
        strict=False, ordered=False,
    )


def _fail_summary(err) -> list[dict]:
    """pandera SchemaError → 精简失败清单（列/check/失败数/示例）。"""
    cases = getattr(err, "failure_cases", None)
    out: list[dict] = []
    if cases is None:
        return [{"check": str(err), "failure_count": None, "examples": []}]
    try:
        for (col, chk), g in cases.groupby(["column", "check"], dropna=False):
            ex = [str(v)[:40] for v in g["failure_case"].head(3)]
            out.append({"column": None if pd.isna(col) else str(col),
                        "check": str(chk), "failure_count": int(len(g)),
                        "examples": ex})
    except Exception:                       # pandera 版本间结构差异 → 保底
        return [{"check": str(err), "failure_count": None, "examples": []}]
    return out


def _finite_ok(df: pd.DataFrame, col: str) -> bool:
    import numpy as np
    v = pd.to_numeric(df[col], errors="coerce").to_numpy(dtype=float)
    return bool(np.isfinite(v).all())


def validate_returns_long(df: pd.DataFrame) -> dict:
    """校验归一化长表；通过 → 摘要 dict；失败 → IngestError（可行动报错）。"""
    from .ingest import IngestError
    if "ret" in df.columns and not _finite_ok(df, "ret"):
        bad = df[~df["ret"].map(lambda v: v == v and abs(v) != float("inf"))]
        rows = [int(i) + 2 for i in bad.index[:5]]
        raise IngestError(f"ret 存在 ±inf（示例行 {rows}）——ingest 不代填，请修复数据源")
    schema = returns_long_schema()
    try:
        schema.validate(df, lazy=True)
        return {"tool": "pandera", "schema": "returns_long/1", "ok": True, "failures": [],
                "rows": int(len(df)), "assets": int(df["asset_id"].nunique()),
                "date_min": str(df["date"].min()), "date_max": str(df["date"].max())}
    except Exception as ex:                  # pandera.errors.SchemaErrors 等
        failures = _fail_summary(ex)
        top = failures[0] if failures else {"check": str(ex)}
        raise IngestError(
            f"数据契约校验未通过（pandera returns_long/1）：{top['check']}；"
            f"明细将随 data_quality_report.json 归档") from ex


def validate_contract_long(df: pd.DataFrame) -> dict:
    """校验存档契约长表（只读端点用；失败返回报告不抛，避免挡渲染）。"""
    schema = contract_long_schema()
    try:
        schema.validate(df, lazy=True)
        return {"tool": "pandera", "schema": "contract_long/1", "ok": True, "failures": []}
    except Exception as ex:
        try:
            failures = _fail_summary(ex)
        except Exception:
            failures = [{"check": str(ex)}]
        return {"tool": "pandera", "schema": "contract_long/1", "ok": False,
                "failures": failures}


def data_quality_report(df: pd.DataFrame, *, source_frame: str = "returns_long/1") -> dict:
    """生成可归档数据质量报告（schema 级）。校验失败由调用方先拦（IngestError）。"""
    pa = _pa()
    import pandera as _pankera_mod
    schema = (returns_long_schema() if source_frame == "returns_long/1"
              else contract_long_schema())
    try:
        schema.validate(df, lazy=True)
        ok, failures = True, []
    except Exception as ex:
        ok, failures = False, _fail_summary(ex)
    return {
        "schema": "fin_audit_data_quality/1",
        "tool": f"pandera {_pankera_mod.__version__}",
        "frame": source_frame,
        "ok": ok,
        "failures": failures,
        "shape": {"rows": int(len(df)), "assets": int(df["asset_id"].nunique()),
                  "date_min": str(df["date"].min()) if "date" in df.columns else
                              str(df["pred_time"].min()),
                  "date_max": str(df["date"].max()) if "date" in df.columns else
                              str(df["pred_time"].max())},
        "note": PANDERA_NOTE,
    }


def write_quality_report(df: pd.DataFrame, out_dir: str | Path, *,
                         source_frame: str = "returns_long/1") -> Path:
    """data_quality_report.json 写入契约目录（build_contract 调用）。"""
    import json
    p = Path(out_dir) / "data_quality_report.json"
    p.write_text(json.dumps(data_quality_report(df, source_frame=source_frame),
                            ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return p
