# -*- coding: utf-8 -*-
"""build_provenance_v2.py — D2-03：生成 data_provenance.json（v2，诚实 UNKNOWN）。

纪律（data_provenance.schema.json + D2-01/D2-02 裁定）：
* v1 快照经缓存复用后原始获取历史不可恢复 → 全部 16 资产 source=UNKNOWN、
  source_verifiable=false、fetch_date=null——**不得**写成 eastmoney/sina
  （v1 的 'cache' 覆盖是缺陷记档 #4；cache 不是来源，是缓存状态）。
* 每资产 SHA-256 按真实文件字节实测（不是手抄）；fields_mapping 按
  快照实际列名生成（快照混源：东财中文名 / 新浪英文名）。
* adjust_method 记 UNKNOWN：快照文件本身不记录复权方式，v1 脚本虽声明
  qfq 但缓存复用断开了文件↔获取调用的证据链——按"不把未知历史写成
  已知历史"纪律降级为 UNKNOWN，只把 v1 脚本声明作为事实写入 notes。
* 生成后立即用 fin_audit.provenance.validate_provenance(strict=True) 校验
  ——生成与验证同轮闭环，不交付未经校验的 provenance。

本脚本确定性：同一快照目录重跑 → 输出逐字节一致（哈希/行数/日期范围均实测）。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO))

import pandas as pd

HERE = Path(__file__).resolve().parent
SNAP = HERE / "realdata_snapshot"
OUT = HERE / "data_provenance.json"
SCHEMA = HERE / "data_provenance.schema.json"

# v1 脚本（d_gate_realdata_v1.py L38-45）的股票池事实：代码 → 名称、市场
STOCKS = {
    "600519": ("贵州茅台", "SSE"), "600036": ("招商银行", "SSE"),
    "000858": ("五粮液", "SZSE"), "601318": ("中国平安", "SSE"),
    "000333": ("美的集团", "SZSE"), "600276": ("恒瑞医药", "SSE"),
    "601888": ("中国中免", "SSE"), "000002": ("万科A", "SZSE"),
    "600900": ("长江电力", "SSE"), "002415": ("海康威视", "SZSE"),
    "601012": ("隆基绿能", "SSE"), "300750": ("宁德时代", "SZSE"),
    "601398": ("工商银行", "SSE"), "600030": ("中信证券", "SSE"),
    "300104": ("乐视网(退)", "SZSE"), "002450": ("康得新(退)", "SZSE"),
}
DELISTED = {"300104", "002450"}

# 快照列名 → 标准字段名（实测两套列名体系：东财中文 / 新浪英文）
COLUMN_MAP = {
    "日期": "date", "开盘": "open", "收盘": "close", "最高": "high",
    "最低": "low", "成交量": "volume", "成交额": "amount",
    "股票代码": "symbol", "outstanding_share": "outstanding_share",
}


def _sha256(fp: Path) -> str:
    h = hashlib.sha256()
    with fp.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_asset_entry(sym: str) -> dict:
    name, market = STOCKS[sym]
    fp = SNAP / f"{sym}.csv"
    df = pd.read_csv(fp)
    d = pd.to_datetime(df["日期"])
    mapping = {c: COLUMN_MAP.get(c, c) for c in df.columns}

    notes = "v1 快照缓存复用，原始获取时间与接口响应记录不可恢复（诚实 UNKNOWN）"
    if sym == "300104":
        notes += ("；快照含退市整理期行情至最后交易日 2020-07-20（收 0.18 元，"
                  "与 D2_DELISTING_EVIDENCE_v1.md §1 四源交叉一致）；"
                  "窗口外转板（三板）价格禁入 v2 窗口内收益（前视禁令，"
                  "增补 v3.1 §1）")
    elif sym == "002450":
        notes += ("；快照首日 2018-11-06 为复牌日（2018-06-04 起停牌筹划重组，"
                  "公司公告一级来源，增补 v3.1 §2）；末日 2019-07-05 为停牌前最后"
                  "交易日（2019-07-08 起停牌至窗口外退市 2021-05-31）——"
                  "快照边界均有真实事件对应，无抓取异常嫌疑")
    elif sym == "600519":
        notes += "；东财源中文列名体系（fields_mapping 见下）"

    return dict(
        symbol=sym,
        name=name,
        market=market,
        source="UNKNOWN",
        source_verifiable=False,
        interface_name="UNKNOWN",
        interface_version="UNKNOWN",
        fetch_date=None,
        file=f"03_EXPERIMENTS/d_gate/realdata_snapshot/{sym}.csv",
        file_sha256=_sha256(fp),
        rows=int(len(df)),
        date_range=[str(d.min().date()), str(d.max().date())],
        fields_mapping=mapping,
        lifecycle_ref=("D2_DELISTING_EVIDENCE_v1.md#" + sym
                       if sym in DELISTED else "PENDING_D2_02"),
        notes=notes,
    )


def main() -> int:
    assets = [build_asset_entry(s) for s in sorted(STOCKS)]
    prov = dict(
        schema="fin_audit_data_provenance/v2",
        created_at="2026-12-05",
        prereg_ref=("D_GATE_V2_PREREG.md@2026-12-05 + "
                    "D_GATE_V2_PREREG_SUPPLEMENT_v3_1.md@v3.1@2026-12-05"),
        dataset=dict(
            window=["2018-07-02", "2020-12-31"],
            adjust_method="UNKNOWN",
            price_unit="CNY",
            return_calc="close_to_close",
            corporate_actions="implicit_in_adjusted_prices（口径冻结：预注册 §1——"
                              "复权价隐式处理公司行为，不手工叠加分红；"
                              "复权方式本身不可核实故记 UNKNOWN）",
            transform_steps=[
                dict(step=1, operation="column_rename",
                     input="realdata_snapshot/*.csv（混源列名：东财中文 / 新浪英文）",
                     output="标准列名 date/open/high/low/close/volume/amount",
                     params={"mapping": COLUMN_MAP},
                     script="03_EXPERIMENTS/d_gate/build_contract_v2.py"),
                dict(step=2, operation="date_parse",
                     input="date 列（ISO 日期字符串）", output="交易日对齐键",
                     params={"errors": "raise"},
                     script="03_EXPERIMENTS/d_gate/build_contract_v2.py"),
                dict(step=3, operation="return_compute",
                     input="close（标准列，前复权口径记 UNKNOWN）",
                     output="returns.csv：ret = close_t/close_prev_quote − 1；"
                            "pred_time = 前一有行情日，eval_time = 当日（停牌跨日"
                            "重定价收益归复牌日，持仓者真实收益体验）；asset_id = "
                            "代码+交易所后缀（000002.SZ/600519.SH，防 CSV 解析"
                            "丢失前导零）",
                     params={"fill_method": "None（禁止隐式填充，预注册 §1）",
                             "asset_id_suffix": "0/3→SZ, 6→SH"},
                     script="03_EXPERIMENTS/d_gate/build_contract_v2.py"),
                dict(step=4, operation="missing_state_assign",
                     input="逐资产-日行情存在性 + asset_meta 生命周期字段",
                     output="状态机判定（预注册 §2 优先级）：SUSPENDED/NO_QUOTE_"
                            "LONGTERM 等；不产生任何'缺失→0 收益'行",
                     params={"state_machine": "fin_audit.lifecycle.classify_asset_day"},
                     script="03_EXPERIMENTS/d_gate/d_gate_realdata_v2.py"),
                dict(step=5, operation="termination_settlement",
                     input="300104/002450 终止证据（D2_DELISTING_EVIDENCE_v1.md）",
                     output="300104 = market_exit @ 2020-07-20 收盘 0.18（增补 v3.1 "
                            "§3）；002450 窗口内无终止事件（退市 2021-05-31 窗口外）"
                            "→ 冻结估值至窗口末，不 BLOCKED、不填 0",
                     params={"kind": "market_exit", "ruling": "SUPPLEMENT_v3_1"},
                     script="03_EXPERIMENTS/d_gate/d_gate_realdata_v2.py"),
                dict(step=6, operation="hash_verify",
                     input="realdata_snapshot/*.csv（16 文件）",
                     output="逐文件 SHA-256 实测并与本 provenance 声明比对",
                     params={"algorithm": "sha256", "trust_declared_hash": False},
                     script="fin_audit/provenance.py:validate_provenance"),
            ],
        ),
        assets=assets,
        unknown_policy=dict(
            statement=("UNKNOWN 表示来源无法核实。UNKNOWN 条目不得事后猜测补全；"
                       "新建 provenance 文件不得把未知历史变成已知历史。"
                       "含 UNKNOWN 来源资产的结果必须整体标注'来源未核实'。"),
            unknown_count=len(assets),
        ),
    )
    OUT.write_text(json.dumps(prov, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8", newline="\n")

    # 生成即校验（同轮闭环）：不交付未经校验的 provenance
    from fin_audit.provenance import validate_provenance
    rep = validate_provenance(OUT, schema_path=SCHEMA, base_dir=_REPO,
                              strict=True)
    print(f"provenance 写入 {OUT.name}: {rep['checked']} 资产哈希实测一致, "
          f"unverified={len(rep['unverified_source_assets'])}/16（全部 UNKNOWN，诚实记档）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
