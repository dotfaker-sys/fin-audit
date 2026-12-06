# -*- coding: utf-8 -*-
"""行动清单 07 门禁：一键验收 CLI + 确定性审计报告 + SHA-256 自检。

纪律继承
--------
* **一致性覆盖必须构造，不能观察**：`test_tamper_detection_is_constructive`
  真的改一个输入文件字节，验证 `verify_hashes` 从 0 偏差变成有名有姓的 mismatch，
  而不是「读几个夹具恰好一致」就宣布账目有效。
* **自指边界**：报告不记录自身哈希（与 MANIFEST 同族），改报告不会改账目。
* **不越权**：CLI 跑通 ≠ D 门已开；gates 三状态由常量硬钉，产物零「不可篡改」。
* **确定性**：不含 wall-clock、RNG 全种子化；同环境同输入逐字节一致。
* **不填假值**：`env_commit_hash` 来自 env_manifest，夹具标识明确标注，不取本机 HEAD。
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from fin_audit import cli
from fin_audit import d_gate as dg
from fin_audit import report as RP
from fin_audit._paths import repo_root, sealed_root
from fin_audit.guards import sealed_hashes_unchanged

CFG = repo_root() / "03_EXPERIMENTS" / "cli_fixture" / "verify_config.json"
DATA = repo_root() / "03_EXPERIMENTS" / "panel_fixture"


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    out = tmp_path_factory.mktemp("fa_verify")
    rc = cli.main(["verify", "--config", str(CFG), "--out", str(out)])
    rep = json.loads((out / "report.json").read_text(encoding="utf-8"))
    return dict(rc=rc, out=out, rep=rep,
                json_bytes=(out / "report.json").read_bytes(),
                md_bytes=(out / "report.md").read_bytes())


# ---------------------------------------------------------------- 入口与结构
def test_entry_point_registered():
    s = (repo_root() / "pyproject.toml").read_text(encoding="utf-8")
    assert "[project.scripts]" in s
    assert 'fin-audit = "fin_audit.cli:main"' in s
    # v1.1.0：版本断言与 fin_audit.__version__ 动态一致，避免升级时测试漂移
    import fin_audit
    assert f'version = "{fin_audit.__version__}"' in s


def test_cli_module_invocation_and_help_boundaries():
    h = subprocess.run([sys.executable, "-m", "fin_audit.cli", "--help"],
                       capture_output=True, text=True, encoding="utf-8", cwd=repo_root())
    assert h.returncode == 0
    for s in ("只裁内部一致性", "防篡改保证", "F 门", "D 门", "verify"):
        assert s in h.stdout + h.stderr
    miss = subprocess.run([sys.executable, "-m", "fin_audit.cli", "verify"],
                          capture_output=True, text=True, encoding="utf-8", cwd=repo_root())
    assert miss.returncode != 0 and "--config" in (miss.stdout + miss.stderr)


def test_missing_config_is_loud():
    assert cli.main(["verify", "--config", str(repo_root() / "_nope_.json"),
                     "--out", "/tmp/fa_should_not_exist"]) == 2


def test_five_stages_all_pass_in_order(run):
    assert run["rc"] == 0
    assert [s["name"] for s in run["rep"]["stages"]] == list(cli.STAGE_ORDER)
    assert all(s["status"] == "PASS" for s in run["rep"]["stages"])
    assert run["rep"]["schema"] == RP.REPORT_SCHEMA


# ---------------------------------------------------------------- 门状态 / 措辞
def test_gates_are_hard_pinned_and_never_open(run):
    g = run["rep"]["gates"]
    assert g["F"] == "NOT_OPEN" and g["D"] == "BLOCKED" and g["D1"] == "PENDING"
    assert "OPEN" not in [g["F"], g["D"], g["D1"]]
    assert RP.GATE_STATES == {"F": "NOT_OPEN", "D": "BLOCKED", "D1": "PENDING"}
    assert "工具链完工" in g["note"] and "不许" in g["note"]
    assert "符合性未裁" in run["rep"]["verdict"]


def test_report_never_claims_untamperable(run):
    txt = run["json_bytes"].decode("utf-8") + run["md_bytes"].decode("utf-8")
    assert "不可篡改" not in txt, "产物里出现旧措辞（引用并否定也算越权）"
    assert "篡改检测" in txt and "不可伪造" in txt
    assert any("第四站" in b for b in run["rep"]["boundaries"])
    assert "不宣称防篡改保证" in " ".join(run["rep"]["boundaries"])


def test_synthetic_fixture_not_dressed_as_real(run):
    p = run["rep"]["provenance"]
    assert p["data_kind"] == "synthetic_fixture" and p["fixture"] is True
    assert p["env_commit_hash_is_fixture_marker"] is True
    assert "BLOCKED" in p["note"]
    readme = (repo_root() / "03_EXPERIMENTS/cli_fixture/README.md").read_text(encoding="utf-8")
    assert "合成夹具" in readme and "BLOCKED" in readme


# ---------------------------------------------------------------- 双通道 / 环境
def test_dual_channels_survive_into_report(run):
    ch = next(s for s in run["rep"]["stages"] if s["name"] == "statistics")["channels"]
    assert set(ch) == {"descriptive", "decision"}     # 无第三列
    assert set(ch["descriptive"]) & set(ch["decision"]) == set()
    assert ch["decision"]["channel"] == "decision" and ch["decision"]["k_star"] == 1
    assert "psr" in ch["descriptive"] and "dsr_p_value" in ch["descriptive"]
    for k in ("combined", "weighted", "total", "fused"):
        assert k not in ch["descriptive"] and k not in ch["decision"]


def test_environment_fingerprint_is_not_faked(run):
    e = run["rep"]["environment"]
    assert e["python"] and e["numpy"] != "UNKNOWN" and e["rliable"] != "UNKNOWN"
    assert e["env_commit_hash"] == "FIXTURE_ONLY_20261204"
    assert e["env_commit_hash_source"] == "env_manifest.json"
    assert "运行环境版本指纹 ≠ D1" in e["note"]
    src = (repo_root() / "fin_audit/report.py").read_text(encoding="utf-8")
    assert "rev-parse" not in src and "subprocess" not in src
    cli_src = (repo_root() / "fin_audit/cli.py").read_text(encoding="utf-8")
    assert "rev-parse" not in cli_src


# ---------------------------------------------------------------- 哈希账目 / 自检
def test_hash_check_zero_drift_and_no_self_reference(run):
    h, hc = run["rep"]["hashes"], run["rep"]["hash_check"]
    assert hc["ok"] is True and hc["mismatches"] == []
    assert len(h["inputs"]) == 5 and len(h["artifacts"]) == 17
    assert hc["checked"] == 22
    assert not any("report.json" in k or "report.md" in k
                   for k in list(h["inputs"]) + list(h["artifacts"]))
    assert "避免自指" in h["scope_note"]
    recheck = RP.verify_hashes(h, data_dir=DATA, config_path=CFG)
    assert recheck.ok and recheck.checked == 22


def test_empty_ledger_fails_closed():
    """构造性哨兵（ROADMAP v1.0.x #1，v1.0.1 修复）：空账目必须 fail-closed，不许绿灯。"""
    chk = RP.verify_hashes({"inputs": {}, "artifacts": {}},
                           data_dir=DATA, config_path=CFG)
    assert chk.ok is False and chk.checked == 0
    assert chk.mismatches and "账目为空" in chk.mismatches[0]


def test_tamper_detection_is_constructive(run, tmp_path):
    """真的改一个输入文件字节 → 账目必须报出有名有姓的 mismatch。"""
    d = tmp_path / "data"
    shutil.copytree(DATA, d)
    (d / "returns.csv").write_bytes((d / "returns.csv").read_bytes() + b"\n# tamper\n")
    chk = RP.verify_hashes(run["rep"]["hashes"], data_dir=d, config_path=CFG)
    assert chk.ok is False and len(chk.mismatches) == 1
    assert chk.mismatches[0].startswith("inputs/returns.csv:")
    assert "!=" in chk.mismatches[0]


def test_config_tamper_changes_run_id(run, tmp_path):
    cfg = json.loads(CFG.read_text(encoding="utf-8"))
    cfg["alpha"] = 0.10
    p = tmp_path / "alt_config.json"
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    h2 = RP.input_hashes(DATA, p)          # 精确模拟 CLI：input_hashes 也含 config 自身指纹
    material = p.read_bytes() + b"".join(h.encode() for h in sorted(h2.values()))
    assert hashlib.sha256(material).hexdigest()[:16] != run["rep"]["run_id"]


def test_report_is_byte_deterministic(run, tmp_path_factory):
    out2 = tmp_path_factory.mktemp("fa_verify_again")
    assert cli.main(["verify", "--config", str(CFG), "--out", str(out2)]) == 0
    assert (out2 / "report.json").read_bytes() == run["json_bytes"]
    assert (out2 / "report.md").read_bytes() == run["md_bytes"]
    d = run["rep"]["determinism"]
    assert d["wall_clock_in_report"] is False
    assert "run_id" in d["policy"] and "逐字节一致" in d["policy"]


# ---------------------------------------------------------------- 契约冲突不冒充通过
def test_contract_conflict_is_recorded_not_swallowed(tmp_path):
    d = tmp_path / "data_conflict"
    shutil.copytree(DATA, d)
    shutil.copy(DATA / "env_manifest_conflict.json", d / "env_manifest.json")
    cfg = json.loads(CFG.read_text(encoding="utf-8"))
    cfg["data_dir"] = str(d)
    cp = tmp_path / "conflict_config.json"
    cp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out = tmp_path / "out"
    assert cli.main(["verify", "--config", str(cp), "--out", str(out)]) == 0
    rep = json.loads((out / "report.json").read_text(encoding="utf-8"))
    s0 = rep["stages"][0]
    assert s0["name"] == "d_gate" and s0["status"] == "EXCEPTION"
    assert len(s0["exceptions"]) == 1
    assert set(s0["exceptions"][0]) == set(dg.SCHEMA_V2_FIELDS)
    assert s0["exceptions"][0]["field"] in s0["frozen_fields"]
    assert rep["gates"]["F"] == "NOT_OPEN" and rep["gates"]["D"] == "BLOCKED"
    assert "符合性未裁" in rep["verdict"]


# ---------------------------------------------------------------- 冻结底座
def test_sealed_files_unchanged():
    ok, bad = sealed_hashes_unchanged()
    assert ok, bad
