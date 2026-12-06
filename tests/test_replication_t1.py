# -*- coding: utf-8 -*-
"""test_replication_t1.py — 跨数据商复算实验 T1 的机器钉子（预注册 D_GATE_REPLICATION_PREREG_v1）。

钉住的主读数（2026-12-06 运行）：
  1. 复算数据集 provenance：16/16 接口级可核验；快照库 16/16 UNKNOWN 维持；
  2. 快照侧确定性自检：重跑 SR ≡ d_gate_realdata_v3_result.json（<1e-12）；
  3. 冠军身份两数据集一致（mom60_top1）；settle_day 同为 2020-07-21；
     frozen_days(bench) 同为 460；状态分布逐项相同（覆盖一致性）；
  4. ΔSR 全表入档（replication-caliber；不裁决数据商对错）。
"""
import json
import subprocess
import sys

from fin_audit._paths import repo_root

DG = "03_EXPERIMENTS/d_gate"
ARCHIVE_TXT = f"{DG}/d_gate_replication_t1_result.txt"
ARCHIVE_JSON = f"{DG}/d_gate_replication_t1_result.json"


def _json_archive():
    return json.loads((repo_root() / ARCHIVE_JSON).read_text(encoding="utf-8"))


def test_dataset_provenance_and_snapshot_discipline():
    """复算数据集 16/16 接口级可核验；快照库 UNKNOWN 纪律不软化。"""
    from fin_audit.provenance import validate_provenance
    rep_new = validate_provenance(repo_root() / f"{DG}/realdata_tencent_v1/provenance.json",
                                  schema_path=repo_root() / f"{DG}/data_provenance.schema.json",
                                  base_dir=repo_root(), strict=True)
    assert rep_new["ok"] and rep_new["checked"] == 16
    assert rep_new["unverified_source_assets"] == []
    rep_snap = validate_provenance(repo_root() / f"{DG}/data_provenance.json",
                                   schema_path=repo_root() / f"{DG}/data_provenance.schema.json",
                                   base_dir=repo_root(), strict=True)
    assert rep_snap["ok"] and len(rep_snap["unverified_source_assets"]) == 16


def test_snapshot_side_determinism_recheck():
    """快照侧重跑自检钉进档：max diff < 1e-12（引擎确定性的再次机器实证）。"""
    rep = _json_archive()
    assert rep["snapshot_determinism_max_diff"] < 1e-12


def test_champion_and_event_stability_pinned():
    """主读数：冠军不变、settle_day 一致、frozen_days 一致、覆盖（状态分布）逐项相同。"""
    rep = _json_archive()
    assert rep["champion_snapshot"] == rep["champion_tencent"] == "mom60_top1"
    assert rep["settle_day_snapshot"] == rep["settle_day_tencent"] == "2020-07-21"
    assert rep["frozen_days_snapshot_bench"] == rep["frozen_days_tencent_bench"] == 460
    assert rep["state_counts_snapshot"] == rep["state_counts_tencent"]
    assert rep["coverage_diff"] == {}, "两数据商行情覆盖出现差异须重新裁定钉子"
    sb = rep["settle_binding"]
    assert sb["snapshot"]["bound"] and sb["tencent"]["bound"]


def test_deltas_archived_not_rescoped():
    """ΔSR 全表必须在档且量级如实（不裁决数据商对错；replication-caliber）。"""
    rep = _json_archive()
    d = rep["deltas"]
    assert len(d) == 12, "STRAT_NAMES = 11 topk + bench_holdall = 12（round-12 计数更正）"
    assert max(abs(v) for v in d.values()) > 0.01, "口径发散若消失，须查两数据集是否被误同化"
    assert abs(d["mom60_top1"]) < 0.01, "冠军自身 ΔSR 量级变化须重写钉子"
    for name in ("rev5_top1", "mom40_top1"):
        assert abs(d[name]) > 0.02, f"{name} 的口径敏感性读数缩水"


def test_replication_replay_deterministic():
    """确定性回放：重跑 stdout == 已提交存档；数据/引擎变更即失败，强制重归档。"""
    r = subprocess.run([sys.executable, str(repo_root() / f"{DG}/d_gate_replication_t1.py")],
                       capture_output=True, text=True, encoding="utf-8", cwd=str(repo_root()))
    assert r.returncode == 0, r.stdout[-2000:]
    committed = (repo_root() / ARCHIVE_TXT).read_bytes()
    assert r.stdout.encode("utf-8").replace(b"\r\n", b"\n") == committed
