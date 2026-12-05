# -*- coding: utf-8 -*-
"""provenance.py — D2-01 数据溯源校验的最小实现（来源真实性）。

纪律（data_provenance.schema.json + 用户裁定横向性质测试 X3）：
* 校验不止于 JSON 格式——必须重算每个资产快照文件的 SHA-256，
  与 file_sha256 比对（数据文件被替换 → 失败）。
* source_verifiable=False 而 source 声称具体来源 → 伪造（把未知历史
  写成已知历史）→ 失败。
* source 缺失 / schema 字段缺失 → 失败。
* UNKNOWN 政策冗余字段 unknown_count 与实际必须一致。
* 诚实 UNKNOWN + 哈希一致 → 通过，但报告 unverified_source_assets
  ——结果必须标注"来源未核实"，校验器把名单显式返回。
"""
from __future__ import annotations

import datetime
import hashlib
import json
import re
from pathlib import Path


class ProvenanceError(ValueError):
    """provenance 校验失败（格式、哈希、伪造、缺字段）。"""


def _sha256_file(fp: Path) -> str:
    h = hashlib.sha256()
    with fp.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


_TYPE_MAP = {"object": dict, "array": list, "string": str,
             "integer": int, "number": (int, float), "boolean": bool,
             "null": type(None)}

# 项目专用 schema 子集校验器支持的关键字白名单（**fail-closed**）：
# schema 中出现白名单之外的任何关键字 → 明确报错，绝不静默忽略。
# 理由（用户裁定 D2-01 补充审查）：若静默忽略未支持约束，未来 schema
# 收紧（新增约束关键字）而校验器不认识时，会出现"schema 变严、校验不变严"
# 的绕过入口。
SUPPORTED_KEYWORDS = {
    # 结构
    "type", "required", "properties", "items", "additionalProperties",
    # 值约束
    "enum", "const", "pattern", "minItems", "maxItems", "minimum",
    "maximum", "format",
    # 元数据（不构成约束，允许出现且不校验）
    "title", "description", "$schema", "$id",
}
_FORMAT_CHECKS = {"date"}          # 目前仅支持 date；其他 format 值 → 报错


def _check_schema_subset(data, schema, *, path: str) -> None:
    """**项目专用 JSON Schema 子集校验器**（不是完整 JSON Schema 实现）。

    覆盖：type（含联合类型含 null）/ required / properties / items /
    additionalProperties / enum / const / pattern（search 语义）/
    minItems / maxItems / minimum / maximum / format(date)。
    纪律：白名单之外的 schema 关键字 → ProvenanceError（fail-closed）；
    本函数弱于 jsonschema 全量校验，若未来需要更多关键字，必须在此处
    显式实现并扩展白名单 + 补测试，而不是放行。
    """
    if not isinstance(schema, dict):
        return
    # fail-closed：未支持关键字一律拒绝
    unsupported = sorted(set(schema.keys()) - SUPPORTED_KEYWORDS)
    if unsupported:
        raise ProvenanceError(
            f"{path}: schema 含未支持的约束关键字 {unsupported} —— "
            "子集校验器 fail-closed 拒绝（静默忽略会造成验收绕过入口）")
    # format 值本身也要白名单（format: "email" 这类不支持就别装支持）
    fmt = schema.get("format")
    if fmt is not None and fmt not in _FORMAT_CHECKS:
        raise ProvenanceError(
            f"{path}: 不支持的 format 值 {fmt!r} —— fail-closed 拒绝")

    # ---- type（含联合类型，含 null） ----
    t = schema.get("type")
    if t is not None:
        ts = t if isinstance(t, list) else [t]
        unknown_ts = [x for x in ts if x not in _TYPE_MAP]
        if unknown_ts:
            raise ProvenanceError(f"{path}: 不支持的 type 值 {unknown_ts}")
        if ts and not any(isinstance(data, _TYPE_MAP[x]) for x in ts):
            raise ProvenanceError(
                f"{path}: 类型不符（期望 {t}，实得 {type(data).__name__}）")
    # ---- enum / const ----
    if "enum" in schema and data not in schema["enum"]:
        raise ProvenanceError(f"{path}: 值 {data!r} 不在 enum {schema['enum']}")
    if "const" in schema and data != schema["const"]:
        raise ProvenanceError(f"{path}: 值不等于 const 声明")
    # ---- pattern（JSON Schema 为 search 语义） ----
    if "pattern" in schema and isinstance(data, str):
        if re.search(schema["pattern"], data) is None:
            raise ProvenanceError(
                f"{path}: 值不匹配 pattern {schema['pattern']!r}: {data!r}")
    # ---- format: date ----
    if fmt == "date" and isinstance(data, str):
        try:
            datetime.date.fromisoformat(data)
        except ValueError as e:
            raise ProvenanceError(f"{path}: 非法 ISO 日期 {data!r}") from e
    # ---- 数组约束 ----
    if isinstance(data, list):
        if len(data) < schema.get("minItems", 0):
            raise ProvenanceError(f"{path}: 元素数少于 minItems")
        if "maxItems" in schema and len(data) > schema["maxItems"]:
            raise ProvenanceError(f"{path}: 元素数多于 maxItems")
        if "items" in schema:
            for i, item in enumerate(data):
                _check_schema_subset(item, schema["items"], path=f"{path}[{i}]")
    # ---- 数值界 ----
    if isinstance(data, (int, float)) and not isinstance(data, bool):
        if "minimum" in schema and data < schema["minimum"]:
            raise ProvenanceError(
                f"{path}: 值 {data} 小于 minimum {schema['minimum']}")
        if "maximum" in schema and data > schema["maximum"]:
            raise ProvenanceError(
                f"{path}: 值 {data} 大于 maximum {schema['maximum']}")
    # ---- object：required / properties / additionalProperties ----
    if isinstance(data, dict):
        for k in schema.get("required", []):
            if k not in data:
                raise ProvenanceError(f"{path}: 缺必需字段 {k!r}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            extra = sorted(set(data.keys()) - set(props.keys()))
            if extra:
                raise ProvenanceError(
                    f"{path}: additionalProperties=false 但出现未声明字段 {extra}")
        for k, v in data.items():
            if k in props:
                _check_schema_subset(v, props[k], path=f"{path}.{k}")


def validate_provenance(path, *, schema_path=None, base_dir=None,
                        strict: bool = True) -> dict:
    """校验 data_provenance.json。

    * 结构：required 字段 + **项目专用 JSON Schema 子集校验**
      （fail-closed：白名单外关键字一律拒绝，绝不静默忽略——见
      _check_schema_subset docstring；不是完整 JSON Schema 校验器）
    * 哈希：逐资产按真实文件字节重算 SHA-256 比对（不信任输入声明值）
    * 真实性：source_verifiable=False 时 source 必须为 "UNKNOWN"
    * 返回报告（ok / unverified_source_assets / checked 数）；
      strict=True（正式验收口径）下任何异常 raise ProvenanceError。
    """
    p = Path(path)
    try:
        prov = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ProvenanceError(f"provenance 不是合法 JSON: {e}") from e

    # ---- 结构：必需顶层字段 ----
    for k in ("schema", "created_at", "prereg_ref", "dataset", "assets"):
        if k not in prov:
            raise ProvenanceError(f"provenance 缺必需字段 {k!r}")
    if prov["schema"] != "fin_audit_data_provenance/v2":
        raise ProvenanceError(f"schema 版本不符: {prov['schema']!r}")

    # ---- JSON Schema 全量校验（若提供 schema） ----
    # 依赖纪律：不引入 jsonschema（REQUIREMENTS_LOCKED.txt 是 verified-working
    # 冻结清单，D2 不扩依赖）。此处实现 schema 的最小子集校验器
    # （required + properties 递归 + object/array 类型），覆盖 D2 验收所需的
    # 结构检查；枚举/模式级约束由下方显式规则承担。全量 jsonschema 校验
    # 留作 D2-04 可选增强（若引入则同步更新锁定清单并重验）。
    if schema_path is not None:
        schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
        _check_schema_subset(prov, schema, path="provenance")

    base = Path(base_dir) if base_dir is not None else p.parent
    unverified, checked = [], 0
    for a in prov["assets"]:
        sym = a.get("symbol", "<no-symbol>")
        # 必需字段（schema required 的资产级字段，防御性重查——drop_source 场景）
        for k in ("symbol", "market", "source", "source_verifiable",
                  "interface_name", "fetch_date", "file", "file_sha256",
                  "fields_mapping", "date_range"):
            if k not in a:
                raise ProvenanceError(f"资产 {sym} 缺必需字段 {k!r}")
        source = a["source"]
        verifiable = a["source_verifiable"]
        # 真实性：来源不可核实却声称具体来源 = 伪造
        if not verifiable and source != "UNKNOWN":
            raise ProvenanceError(
                f"资产 {sym} 来源伪造：source_verifiable=False 但 "
                f"source={source!r}（UNKNOWN 是唯一合法取值——不得把未知历史写成已知历史）")
        # 哈希重算比对（数据文件被替换 → 失败）
        fp = base / a["file"]
        if not fp.is_file():
            raise ProvenanceError(f"资产 {sym} 快照文件不存在: {fp}")
        actual = _sha256_file(fp)
        if actual != a["file_sha256"]:
            raise ProvenanceError(
                f"资产 {sym} 快照 SHA-256 不匹配（文件可能被替换）："
                f"记录={a['file_sha256'][:16]}… 实算={actual[:16]}…")
        checked += 1
        if source == "UNKNOWN":
            unverified.append(sym)

    # UNKNOWN 政策冗余校验
    up = prov.get("unknown_policy", {})
    if "unknown_count" in up and up["unknown_count"] != len(unverified):
        raise ProvenanceError(
            f"unknown_count 冗余字段不符: 声明={up['unknown_count']} "
            f"实际={len(unverified)}")

    return {"ok": True, "checked": checked, "unverified_source_assets": unverified,
            "schema": prov["schema"]}
