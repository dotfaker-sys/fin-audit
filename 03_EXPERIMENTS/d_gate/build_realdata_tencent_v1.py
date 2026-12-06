# -*- coding: utf-8 -*-
"""build_realdata_tencent_v1.py — B 案复算数据集（D2-03.2b，round-12）。

从 fetch_store/tencent 原始响应字节（出生证：provenance_fetch.json）确定性构建
`realdata_tencent_v1/` 数据集：
  <code>.csv：date,open,high,low,close,volume（仅实际有行情的交易日；LF）
  provenance.json：v2 schema，16 资产，source=tencent.ifzq.fqkline、
  source_verifiable=true（接口级），transform_steps 记录 raw→csv 全链。
纪律：
  - 本脚本确定性（无 wall-clock；provenance.created_at 取 FETCH_MANIFEST 的抓取日期）
  - 不解析口径：qfq 序列原样入库，口径定性归 caliber_crosscheck/复算实验
  - 不动现有 realdata_snapshot/（哈希锚定，D2-03 主口径）
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
STORE = HERE / "fetch_store" / "tencent"
OUT = HERE / "realdata_tencent_v1"
CODES = ["000002", "000333", "000858", "002415", "601012", "300750",
         "601398", "600030", "600036", "600276", "600519", "600900",
         "601318", "601888", "300104", "002450"]
assert len(CODES) == 16


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    OUT.mkdir(exist_ok=True)
    man = json.loads((STORE.parent / "FETCH_MANIFEST.json").read_text(encoding="utf-8"))
    fetch_date = man["fetched_at_utc"][:10]
    assets, prov_files = [], []
    for code in CODES:
        sym = ("sh" if code.startswith("6") else "sz") + code
        raw = (STORE / f"{sym}_qfq.json").read_bytes()
        rows = json.loads(raw)["data"][sym]["qfqday"]        # [date, open, close, high, low, vol]
        csv_lines = ["date,open,high,low,close,volume"]
        for r in rows:
            csv_lines.append(f"{r[0]},{r[1]},{r[3]},{r[4]},{r[2]},{r[5]}")
        data = ("\n".join(csv_lines) + "\n").encode("utf-8")
        fname = OUT / f"{code}.csv"
        fname.write_bytes(data)
        rel = f"03_EXPERIMENTS/d_gate/realdata_tencent_v1/{code}.csv"
        assets.append({
            "symbol": code, "market": "SSE" if sym.startswith("sh") else "SZSE",
            "source": "tencent.ifzq.fqkline", "source_verifiable": True,
            "interface_name": "web.ifzq.gtimg.cn/appstock/app/fqkline/get",
            "interface_version": "HTTP API（2026-12-06 实测）",
            "fetch_date": fetch_date, "file": rel, "file_sha256": sha(data),
            "rows": len(rows), "date_range": [rows[0][0], rows[-1][0]],
            "fields_mapping": {},
            "lifecycle_ref": "PENDING_D2_02",
            "notes": "出生证链：tencent 原始响应字节（fetch_store/tencent/"
                     f"{sym}_qfq.json，FETCH_MANIFEST 记 SHA-256）→ 本 CSV 确定性转换；"
                     "仅含实际有行情的交易日（停牌/退市日无行，缺失语义由 lifecycle 状态机承担）。"})
        prov_files.append(rel)
    STATEMENT = ("UNKNOWN 表示来源无法核实。UNKNOWN 条目不得事后猜测补全；"
                 "新建 provenance 文件不得把未知历史变成已知历史。"
                 "含 UNKNOWN 来源资产的结果必须整体标注'来源未核实'。")
    prov = {
        "schema": "fin_audit_data_provenance/v2",
        "created_at": fetch_date,
        "prereg_ref": "D_GATE_REPLICATION_PREREG_v1.md（D2-03.2b 复算数据集）",
        "dataset": {
            "window": list(man["window"]), "adjust_method": "qfq", "price_unit": "CNY",
            "return_calc": "close_to_close",
            "corporate_actions": "implicit_in_adjusted_prices",
            "transform_steps": [
                {"step": 1, "operation": "column_rename",
                 "input": "tencent qfqday 数组 [date, open, close, high, low, volume]",
                 "output": "CSV 列 date,open,high,low,close,volume（列序重排）",
                 "params": {"source_fields": ["date", "open", "close", "high", "low", "volume"]},
                 "script": "03_EXPERIMENTS/d_gate/build_realdata_tencent_v1.py"},
                {"step": 2, "operation": "hash_verify",
                 "input": "CSV 字节", "output": "provenance.json file_sha256 逐资产",
                 "params": {"algorithm": "sha256"}, "script": "03_EXPERIMENTS/d_gate/build_realdata_tencent_v1.py"}]},
        "assets": assets,
        "unknown_policy": {"statement": STATEMENT, "unknown_count": 0}}
    (OUT / "provenance.json").write_text(
        json.dumps(prov, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8", newline="\n")

    import sys
    sys.path.insert(0, str(REPO))
    from fin_audit.provenance import validate_provenance
    rep = validate_provenance(OUT / "provenance.json",
                              schema_path=HERE / "data_provenance.schema.json",
                              base_dir=REPO, strict=True)
    print(f"dataset built: 16 CSVs; provenance strict validation: {rep}")
    assert rep["ok"] and rep["checked"] == 16 and rep["unverified_source_assets"] == []
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
