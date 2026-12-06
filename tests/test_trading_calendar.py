# -*- coding: utf-8 -*-
"""test_trading_calendar.py — D2-03.1 P0-2 日历资产销项测试（离线，无网络依赖）。

覆盖（对 03_EXPERIMENTS/d_gate/realdata_snapshot/ 已入库日历资产）：
1. 双源对拍证据自洽：crosscheck 611=611、only_in_* 为空、dual_match=true
2. provenance 状态与接口记录：DUAL_SOURCE_MATCH + akshare/exchange-calendars 接口名
3. 快照 ⊆ 日历窗口（对全部 16 资产 CSV 逐行重验，不信任 crosscheck 缓存）
4. 日历内在性质：无周末、单调递增、窗口边界正确
5. provenance 记录的 LF 哈希与入库文件实际重算值一致（重跑内容哈希稳定的离线代理）
"""
import csv
import hashlib
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent / "03_EXPERIMENTS" / "d_gate"
SNAP = HERE / "realdata_snapshot"
W0, W1 = "2018-07-02", "2020-12-31"


@pytest.fixture(scope="module")
def window():
    return [l.strip() for l in (SNAP / "trading_calendar_v2_window.txt")
            .read_text(encoding="utf-8").splitlines() if l.strip()]


@pytest.fixture(scope="module")
def crosscheck():
    return json.loads((SNAP / "calendar_crosscheck.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def prov():
    return json.loads((SNAP / "trading_calendar_provenance.json").read_text(encoding="utf-8"))


def test_dual_source_match_evidence(crosscheck):
    assert crosscheck["dual_match"] is True
    assert crosscheck["sina_window_days"] == 611
    assert crosscheck["xshg_window_days"] == 611
    assert crosscheck["only_in_sina"] == []
    assert crosscheck["only_in_xshg"] == []
    assert crosscheck["no_weekend"] is True
    assert crosscheck["monotonic"] is True


def test_provenance_status_and_interface(prov):
    assert prov["verification_status"] == "DUAL_SOURCE_MATCH"
    assert "calendar_trade_date_hist_sina" in prov["interface"]
    assert "exchange-calendars" in prov["interface"]
    assert prov["window"]["days"] == 611
    # 未做事项必须显式申报，不得静默
    assert "交易所官网逐日核对" in prov["unknown_fields"][0]


def test_window_intrinsic_properties(window):
    import datetime as dt
    assert len(window) == 611
    assert window[0] == W0 and window[-1] == W1
    assert all(window[i] < window[i + 1] for i in range(len(window) - 1))
    assert all(dt.date.fromisoformat(d).weekday() < 5 for d in window)


def test_snapshot_subset_of_calendar_reverified(window):
    """不信任 crosscheck 缓存：直接重扫 16 资产 CSV 的日期列。"""
    cal = set(window)
    n_assets = 0
    for f in sorted(SNAP.glob("*.csv")):
        if f.name.startswith("trading_calendar"):
            continue
        n_assets += 1
        with f.open(newline="", encoding="utf-8-sig") as fh:
            rdr = csv.DictReader(fh)
            col = "date" if "date" in (rdr.fieldnames or []) else rdr.fieldnames[0]
            for row in rdr:
                d = str(row[col])[:10]
                assert d in cal, f"{f.name} 日期 {d} 不在交易日历窗口内"
    assert n_assets == 16, f"快照资产数变化: {n_assets} != 16"


def test_provenance_lf_hash_matches_files(prov):
    """provenance 记录的 sha256_lf（16 位前缀）必须与入库文件重算一致。"""
    for fname, meta in prov["files"].items():
        text = (SNAP / fname).read_text(encoding="utf-8")
        # 统一按 LF 语义重算：文件以 LF 落盘，逐行重组（容忍读取层差异）
        norm = "\n".join(text.splitlines()) + ("\n" if text.endswith("\n") else "")
        h = hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]
        assert h == meta["sha256_lf"], f"{fname} 内容哈希与 provenance 不符"
        assert meta["lines"] == len(text.splitlines())
