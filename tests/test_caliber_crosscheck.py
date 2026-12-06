# -*- coding: utf-8 -*-
"""test_caliber_crosscheck.py — D2-03.2a 口径实证与出生证的机器钉子。

钉住的事实（2026-12-06 腾讯源实测）：
  1. 快照 provenance 维持 16/16 UNKNOWN（纪律不软化）；
  2. 新抓文件出生证 provenance_fetch.json 通过同一 fail-closed 校验器，
     source=tencent.ifzq.fqkline、source_verifiable=true；
  3. 300104（乐视网）：快照 ≡ 腾讯 qfq ≡ 不复权（225/225），settle 0.18 绑定成立；
  4. 000002（万科A）：快照 ≠ 腾讯三口径（max_rel>5e-2）但 ≡ 新浪 qfq（pilot 归档）
     —— "前复权"是数据商绑定的，跨源 qfq 不可互换（发散 13% 量级）。
"""
import subprocess
import sys
from pathlib import Path

from fin_audit._paths import repo_root
from fin_audit.provenance import validate_provenance

DG = "03_EXPERIMENTS/d_gate"
ARCHIVE_TXT = f"{DG}/caliber_crosscheck_result.txt"
ARCHIVE_JSON = f"{DG}/caliber_crosscheck_result.json"


def _validate(prov_path):
    return validate_provenance(repo_root() / prov_path,
                               schema_path=repo_root() / f"{DG}/data_provenance.schema.json",
                               base_dir=repo_root(), strict=True)


def test_snapshot_provenance_stays_unknown_discipline():
    """红线：快照 provenance 16/16 UNKNOWN 不回填——内容交叉一致不升级来源。"""
    rep = _validate(f"{DG}/data_provenance.json")
    assert rep["ok"] is True and rep["checked"] == 16
    assert len(rep["unverified_source_assets"]) == 16, "快照来源纪律被软化（16/16 UNKNOWN 必须维持）"


def test_fetch_provenance_birth_certificate_validates_strict():
    """出生证：新抓文件从抓取时刻起接口级可核验，同一 v2 schema + 同一校验器。
    round-12 起全 16 股（2→16）。"""
    rep = _validate(f"{DG}/fetch_store/provenance_fetch.json")
    assert rep["ok"] is True and rep["checked"] == 16
    assert rep["unverified_source_assets"] == []
    import json
    prov = json.loads((repo_root() / f"{DG}/fetch_store/provenance_fetch.json").read_text(encoding="utf-8"))
    for a in prov["assets"]:
        assert a["source"] == "tencent.ifzq.fqkline" and a["source_verifiable"] is True
        assert a["fetch_date"] is not None and len(a["file_sha256"]) == 64


def test_crosscheck_replay_deterministic():
    """确定性回放：重跑 stdout == 已提交存档（逐字节）；数据/脚本变更即失败，强制重归档。"""
    r = subprocess.run([sys.executable, str(repo_root() / f"{DG}/caliber_crosscheck.py")],
                       capture_output=True, text=True, encoding="utf-8", cwd=str(repo_root()))
    assert r.returncode == 0, r.stdout[-2000:]
    committed = (repo_root() / ARCHIVE_TXT).read_bytes()
    assert r.stdout.encode("utf-8").replace(b"\r\n", b"\n") == committed


def test_letv_caliber_and_settle_binding_pinned():
    """300104：qfq≡不复权（无窗口内公司行为），settle 0.18 绑定在匹配口径下成立。"""
    rep = _json_archive()
    letv = rep["300104"]
    assert set(letv["matched_calibers"]) == {"qfq", "raw"}, letv["matched_calibers"]
    assert letv["calibers"]["qfq"]["exact_lt_1e9"] == letv["calibers"]["qfq"]["common"] == 225
    assert letv["calibers"]["hfq"]["rel_gt_1e4"] == 225, "hfq 应与快照不同（口径实验对照）"
    sb = letv["settle_binding"]
    assert sb["bound"] is True and abs(sb["snapshot_close"] - 0.18) <= 0.005


def test_vanke_caliber_source_binding_pinned():
    """000002：快照 ≠ 腾讯三口径但 ≡ 新浪 qfq（pilot）⇒ 前复权是数据商绑定的。"""
    rep = _json_archive()
    wk = rep["000002"]
    assert wk["matched_calibers"] == [], "若腾讯口径与快照一致则本发现失效，须重写钉子"
    assert wk["calibers"]["qfq"]["rel_gt_1e4"] == 611
    assert wk["calibers"]["qfq"]["max_rel"] > 0.05, "口径发散量级（13% 量级）不得缩水记录"
    # 发散随时间变化 ⇒ 非锚定平移（比值 min/max 跨 1.0 两侧）
    assert wk["calibers"]["qfq"]["exact_lt_1e9"] == 0


def _json_archive():
    import json
    return json.loads((repo_root() / ARCHIVE_JSON).read_text(encoding="utf-8"))
