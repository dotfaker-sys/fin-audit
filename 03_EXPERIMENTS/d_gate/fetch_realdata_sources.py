# -*- coding: utf-8 -*-
"""fetch_realdata_sources.py — D2-03.2a：真实数据抓取 + 溯源出生证（fetch-time provenance）。

设计纪律（round-11 用户指令：连真实 API；数据可信从抓取时刻建立）：
1. 抓取层**零新增依赖**（stdlib urllib；审计核心 REQUIREMENTS_LOCKED.txt 不动）。
2. **出生证**：每个抓取动作同步记录 来源/接口 URL+参数/抓取时间(UTC)/原始字节
   SHA-256 → provenance 从抓取时刻起接口级可核验（provenance_fetch.json，
   与 data_provenance.json 同一 v2 schema、同一 fail-closed 校验器）。
3. 本脚本含 wall-clock，**非确定性**：运行一次、产物入库（fetch_store/）；
   下游分析 caliber_crosscheck.py 从已存原始字节**确定性回放**，不重抓、不联网。
4. 措辞红线：内容交叉一致 ≠ 快照来源已核实——快照 provenance 的 source 维持
   UNKNOWN 不回填；新抓文件的 provenance source=tencent.ifzq.fqkline、
   source_verifiable=true（接口级）。
5. 端点行为（2026-12-06 本环境实测，记档不猜测）：web.ifzq.gtimg.cn fqkline
   全窗口 611 行、qfq/hfq/不复权三口径可用；**不复权必须尾随逗号**
   param=...,count,（无逗号返回 0 行）；东财 push2his 本环境 ECONNRESET。
"""
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
STORE = HERE / "fetch_store"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) fin-audit-fetch/1.0"}
WINDOW = ("2018-07-02", "2020-12-31")
COUNT = 700                      # 窗口 611 交易日，请求 700 行上限
# round-12：全 16 股（B 案裁定——腾讯重抓建复算数据集，来源接口级可核验、
# 口径统一；现快照库保持哈希锚定不动，两数据集读数并行报告）
CODES = ["000002", "000333", "000858", "002415", "601012", "300750",
         "601398", "600030", "600036", "600276", "600519", "600900",
         "601318", "601888", "300104", "002450"]
assert len(CODES) == 16
def pfx(code: str) -> str:
    return "sh" if code.startswith("6") else "sz"
CALIBERS = {"qfq": "qfq", "hfq": "hfq", "raw": ""}   # raw=不复权（尾随逗号由 url 组装处理）
URL_TPL = ("https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
           "?param={sym},day,{beg},{end},{count},{adj}")


def fetch_one(sym: str, cal: str):
    url = URL_TPL.format(sym=sym, beg=WINDOW[0], end=WINDOW[1],
                         count=COUNT, adj=CALIBERS[cal])
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
    j = json.loads(raw)
    data = j.get("data", {}).get(sym, {})
    key = next((k for k in ("qfqday", "hfqday", "day") if k in data), None)
    rows = data.get(key, []) if key else []
    return url, raw, key, len(rows)


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    t_dir = STORE / "tencent"
    t_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    fetch_date = now.date().isoformat()
    manifest = {"schema": "fa.fetch-manifest/1.0",
                "fetched_at_utc": now.isoformat(timespec="seconds"),
                "window": list(WINDOW), "count_request": COUNT,
                "source": "tencent.ifzq.fqkline",
                "endpoint_template": URL_TPL.strip(),
                "files": []}
    entries = []
    for code in CODES:
        sym = pfx(code) + code
        for cal in ("qfq", "hfq", "raw"):
            url, raw, key, nrows = fetch_one(sym, cal)
            fname = f"{sym}_{cal}.json"
            (t_dir / fname).write_bytes(raw)
            manifest["files"].append({
                "file": f"03_EXPERIMENTS/d_gate/fetch_store/tencent/{fname}",
                "symbol": sym, "caliber": cal, "response_key": key,
                "rows": nrows, "bytes": len(raw),
                "sha256": sha256(raw), "url": url})
            entries.append((sym, cal, fname, nrows))
            print(f"fetch {sym} {cal}: key={key} rows={nrows} bytes={len(raw)}")
    (STORE / "FETCH_MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8", newline="\n")

    # ---- 出生证：v2 provenance（qfq 为工作口径；hfq/raw 为口径实验探针，见交叉件） ----
    cal_last = {}
    for code in CODES:
        sym = pfx(code) + code
        raw_bytes = (t_dir / f"{sym}_qfq.json").read_bytes()
        j = json.loads(raw_bytes)
        data = j["data"][sym]["qfqday"]
        cal_last[sym] = (data[0][0], data[-1][0], len(data))
    def sha_of(fname):
        return sha256((t_dir / fname).read_bytes())
    STATEMENT = ("UNKNOWN 表示来源无法核实。UNKNOWN 条目不得事后猜测补全；"
                 "新建 provenance 文件不得把未知历史变成已知历史。"
                 "含 UNKNOWN 来源资产的结果必须整体标注'来源未核实'。")
    assets = []
    for code in CODES:
        sym = pfx(code) + code
        fname = f"{sym}_qfq.json"
        first, last, nrows = cal_last[sym]
        assets.append({
            "symbol": code, "market": "SSE" if sym.startswith("sh") else "SZSE",
            "source": "tencent.ifzq.fqkline", "source_verifiable": True,
            "interface_name": "web.ifzq.gtimg.cn/appstock/app/fqkline/get",
            "interface_version": "HTTP API（2026-12-06 实测）",
            "fetch_date": fetch_date,
            "file": f"03_EXPERIMENTS/d_gate/fetch_store/tencent/{fname}",
            "file_sha256": sha_of(fname), "rows": nrows,
            "date_range": [first, last],
            "fields_mapping": {"[0]": "date", "[1]": "open", "[2]": "close",
                               "[3]": "high", "[4]": "low", "[5]": "volume"},
            "lifecycle_ref": "PENDING_D2_02",
            "notes": "出生证：抓取时即记录来源/接口/原始字节哈希。数组字段序 "
                     "[date, open, close, high, low, volume] 2026-12-06 实测确认；"
                     "qfq 锚定于抓取日（前复权口径）。"})
    prov = {
        "schema": "fin_audit_data_provenance/v2",
        "created_at": fetch_date,
        "prereg_ref": "D_GATE_V2_PREREG_SUPPLEMENT_v3_2.md@f05de6b（D2-03.2a 抓取层溯源）",
        "dataset": {
            "window": list(WINDOW), "adjust_method": "qfq", "price_unit": "CNY",
            "return_calc": "close_to_close",
            "corporate_actions": "implicit_in_adjusted_prices",
            "transform_steps": [
                {"step": 1, "operation": "other",
                 "input": "tencent fqkline HTTP JSON 响应字节",
                 "output": "fetch_store/tencent/<sym>_qfq.json（原始字节原样入库）",
                 "params": {"endpoint_template": URL_TPL.strip(),
                            "window": list(WINDOW), "count": COUNT},
                 "script": "03_EXPERIMENTS/d_gate/fetch_realdata_sources.py"},
                {"step": 2, "operation": "hash_verify",
                 "input": "原始响应字节", "output": "FETCH_MANIFEST.json sha256 逐文件",
                 "params": {"algorithm": "sha256"}, "script": "03_EXPERIMENTS/d_gate/fetch_realdata_sources.py"}]},
        "assets": assets,
        "unknown_policy": {"statement": STATEMENT, "unknown_count": 0}}
    (STORE / "provenance_fetch.json").write_text(
        json.dumps(prov, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8", newline="\n")
    print(f"provenance_fetch.json written: assets={len(assets)} (source_verifiable=true, "
          f"同一 v2 schema + 同一 fail-closed 校验器)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
