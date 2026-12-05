# -*- coding: utf-8 -*-
"""把蓝图 rev1 的 8 处修订铸成机器断言：计划不许冒充实现。

**一次升版一次重签**：rev1（v3 时点）、rev2（v0.2.0）、rev3（v0.3.0）、
rev4（v0.4.0）均为不可变快照，**四指纹写死在断言里**；rev5 承载当前状态
（1.0.0 / 01–04 + 06 + 07 完成 / 05 BLOCKED / F 门未开）。
版本与模块存在性断言随之重签，不静默沿用旧值。
"""
import re, zipfile
from pathlib import Path
from fin_audit._paths import repo_root

def _html():
    """rev1 = 历史快照，8 处收窄口径的断言域。"""
    return (repo_root() / "fin_audit_blueprint_rev1.html").read_text(encoding="utf-8")

def _rev2():
    return (repo_root() / "fin_audit_blueprint_rev2.html").read_text(encoding="utf-8")

def _rev3():
    return (repo_root() / "fin_audit_blueprint_rev3.html").read_text(encoding="utf-8")

def _rev4():
    return (repo_root() / "fin_audit_blueprint_rev4.html").read_text(encoding="utf-8")

def _rev5():
    return (repo_root() / "fin_audit_blueprint_rev5.html").read_text(encoding="utf-8")

def _body():
    """断言域只取正文；末尾「修订记录」表格引用并否定了旧表述，不算主张。

    这与整条线的「引用并否定」纪律一致：把历史记录算进主张域会造成假阳性。
    """
    h = _html()
    marker = '<h2>修订记录 rev1'
    return h.split(marker)[0] if marker in h else h

def test_version_is_100_and_all_modules_present():
    """升版重签：07 完成才升 1.0.0；模块白名单精确闭合，不许顺手加新文件冒充完成。"""
    s = (repo_root() / "pyproject.toml").read_text(encoding="utf-8")
    assert re.search(r'version\s*=\s*"([^"]+)"', s).group(1) == "1.0.0"
    assert "rliable>=1.2" in s and "[project.scripts]" in s
    assert 'fin-audit = "fin_audit.cli:main"' in s
    expected = {"__init__.py", "_paths.py", "splitter.py", "guards.py",
                "metrics.py", "prereg.py", "panel.py", "d_gate.py",
                "aggregate.py", "ebh.py", "cli.py", "report.py"}
    actual = {p.name for p in (repo_root() / "fin_audit").glob("*.py")}
    assert actual == expected, f"模块白名单不符: {actual ^ expected}"

def test_o_tlogt_lives_in_adapter_not_in_sealed():
    src = (repo_root() / "01_SEALED_PROTOCOL" / "seal" / "d4_crosscheck.py").read_text(encoding="utf-8")
    assert src.count("list(pred).index(") == 4, "封板件仍应有 4 处 .index(O(T^2))——加速只发生在适配层"
    assert "当前 0.1.0 未实现" in _body(), "rev1 历史快照须保留当时的状态标注"
    assert "v0.2.0 已落地" in _rev2() and "封板件仍 4 处" in _rev2()
    assert "0.3.0" in _rev3() and "05 真实行情 BLOCKED" in _rev3()
    assert "0.4.0" in _rev4() and "07（v1.0.0 CLI / 报告）未动" in _rev4()
    assert "1.0.0" in _rev5() and "四个工程里程碑到此走完" in _rev5()

def test_manifest_internal_consistency():
    """MANIFEST 自身等式；zip 等式由打包脚本终检承担，避免 pytest 自指失败。"""
    m = (repo_root() / "MANIFEST.md").read_text(encoding="utf-8")
    n = int(re.search(r"清单条目\s+(\d+)", m).group(1))
    rows = [l for l in m.splitlines() if l.startswith("| `") and "` |" in l]
    assert len(rows) == n, f"表格行 {len(rows)} != 声明 {n}"
    assert "109 / 109" not in _body() and "109 + 1" in _body()

def test_rev1_rev2_rev3_rev4_are_immutable_and_rev5_is_current():
    import hashlib
    h1, h2, h3, h4, h5 = _html(), _rev2(), _rev3(), _rev4(), _rev5()
    assert "pyproject</code> 仍为 <code>0.1.0" in h1 and "03 以后未动" in h1
    assert "已升 <code>0.2.0" in h2 and "04 以后未动" in h2
    assert "已升 <code>0.3.0" in h3 and "06 以后未动" in h3
    assert "已升 <code>0.4.0" in h4 and "07（v1.0.0 CLI / 报告）未动" in h4
    assert "已升 <code>1.0.0</code>" in h5 and "两扇门一扇都没开" in h5
    # 四快照指纹写死：任何回改当场红（不写恒真装饰性断言）
    assert hashlib.sha256(h1.encode("utf-8")).hexdigest()[:16] == "425c234571c773ac"
    assert hashlib.sha256(h2.encode("utf-8")).hexdigest()[:16] == "3a5c8e5e06ca5b02"
    assert hashlib.sha256(h3.encode("utf-8")).hexdigest()[:16] == "78bc210f184962fc"
    assert hashlib.sha256(h4.encode("utf-8")).hexdigest()[:16] == "02ecf083c1d63956"


def test_05_blocked_and_07_complete():
    """工程线走完，但真实 D 门不得被合成夹具冒充；07 已完成且不许被写成未完成。"""
    readme = (repo_root() / "03_EXPERIMENTS/panel_fixture/README.md").read_text(encoding="utf-8")
    assert "BLOCKED" in readme and "不冒充真实行情" in readme
    assert "05 真实行情 BLOCKED" in _rev3() and "05 真实 D 门 BLOCKED" in _rev4()
    assert "05 真实 D 门 BLOCKED" in _rev5()
    for f in ("cli.py", "report.py"):
        assert (repo_root() / "fin_audit" / f).is_file(), f"{f} 应在 1.0.0 出现"
    assert "✅ 已完成（行动清单 07）" in _rev5()


def test_two_gates_still_closed_after_v1():
    """四个里程碑走完 ≠ 验收完成；F 门与 D 门只有外部世界能开。"""
    h = _rev5()
    assert "F 门 F1–F6 逐符号对一手原文仍按排期" in h
    assert "05 真实 D 门 BLOCKED" in h
    assert "工具链完工只裁内部一致性" in h
    assert "不可篡改审计报告产出" not in h.split("<h2>修订记录 rev1")[0]


def test_untamperable_wording_retracted():
    """R5 撤回过度措辞：哈希只提供检测，非伪造性归第四站。"""
    h = _rev5()
    assert "带 SHA-256 账目、可独立复算" in h
    assert "哈希只提供篡改检测" in h and "第四站复跑" in h
    body = h.split("<h2>修订记录 rev1")[0]
    assert "不可篡改账目继续" not in body

def test_f_gate_not_prematurely_closed():
    h = _body()
    assert "F 门不提前开" in h
    assert "仍按排期独立触发" in h and "实现差异声明表" in h
    assert "逐符号销案</h3>" not in h
    assert "默认接入 effective_n_trials" not in h
    assert "三值并列" in h

def test_d1_fields_not_faked():
    h = _body()
    assert "UNKNOWN" in h and "不填假值" in h
    assert "git rev-parse HEAD</code> 哈希" not in h

def test_pytest_subprocess_exception_inherited():
    h = _body()
    assert "cwd=seal" in h and "子进程" in h and "不得原地 import" in h

def test_prereg_threshold_and_ebh_wording():
    h = _body()
    assert "预注册阈值" in h and "append-only" in h
    assert "e-BH 决策通道" in h and "confseq" not in h

def test_h1_status_not_upgraded():
    v = (repo_root() / "02_COVERAGE_AUDIT" / "coverage_v1_6.md").read_text(encoding="utf-8")
    assert "UNCERTAIN" in v
    status = (repo_root() / "STATUS.md").read_text(encoding="utf-8")
    assert "停止创新叙事" in status or "强证伪" in status
