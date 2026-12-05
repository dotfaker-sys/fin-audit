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

import hashlib
import json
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


def _check_schema_subset(data, schema, *, path: str) -> None:
    """JSON Schema 最小子集校验：required + properties 递归 + type。

    只实现 D2 验收所需结构检查；未实现的约束（enum/pattern/const 等）
    不静默声称已校验——调用方须知本函数弱于 jsonschema 全量校验。
    """
    if not isinstance(schema, dict):
        return
    t = schema.get("type")
    if t is not None:
        ts = t if isinstance(t, list) else [t]   # JSON Schema 联合类型
        if ts and not any(
                (py_t := _TYPE_MAP.get(x)) is not None and isinstance(data, py_t)
                for x in ts):
            raise ProvenanceError(
                f"{path}: 类型不符（期望 {t}，实得 {type(data).__name__}）")
    # 顶层 $ref/id 引用本文件内定义的场景（D2 schema 未用 $defs，跳过）
    if isinstance(data, dict):
        for k in schema.get("required", []):
            if k not in data:
                raise ProvenanceError(f"{path}: 缺必需字段 {k!r}")
        props = schema.get("properties", {})
        for k, v in data.items():
            if k in props:
                _check_schema_subset(v, props[k], path=f"{path}.{k}")
    if isinstance(data, list) and "items" in schema:
        for i, item in enumerate(data):
            _check_schema_subset(item, schema["items"], path=f"{path}[{i}]")


def validate_provenance(path, *, schema_path=None, base_dir=None,
                        strict: bool = True) -> dict:
    """校验 data_provenance.json。

    * 结构：required 字段 + （可选）JSON Schema 全量校验
    * 哈希：逐资产重算 file_sha256 比对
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
