# -*- coding: utf-8 -*-
"""test_h1_ledger.py — H1 状态账本三条钉子（第九轮指定交付物的机器断言）。

R1 作废引用禁令：v2 的 0.5775 / "7 倍失真" headline 已作废，不得作为有效证据
    出现在任何下游材料。
R2 判据错位记录不可改写：2153 次实验检验的是财富阈值，不是停止规则对 FDR 的影响。
R3 三层读数分离模板生效：erratum 的经验 FDP / FDR 估计 / 理论保证三层不得混写。

本文件只锁账本与下游材料的引用纪律；不重跑任何实验、不改判据。
"""
from pathlib import Path

import hashlib

from fin_audit._paths import repo_root

LEDGER = "03_EXPERIMENTS/h1/H1_STATUS_LEDGER.md"

# 证据锚点（文件 → LF 归一 sha256[:16]；账本登记行与此必须一致）
EVIDENCE = {
    "h1_results.txt": "521c3dc58ccba68e",
    "h1_findings.md": "155effb93720c61e",
    "h1_results_v2.txt": "aafc1630cd72979d",
    "h1_results_v4.txt": "79f91c5fcbabd61d",
    "h1_results_v5.txt": "ad61ce20bb1b4388",
    "h1_erratum_E2_E3_v1.md": "83cb09be603880ab",
}

VOIDED_MARKS = ("0.5775", "失真至名义 7 倍", "失真至名义7倍")


def _read(rel: str) -> str:
    return (repo_root() / rel).read_text(encoding="utf-8")


def _sha16(rel: str) -> str:
    b = (repo_root() / rel).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(b).hexdigest()[:16]


def test_r1_voided_claims_not_cited_downstream():
    """R1：作废读数不得出现在 README / ROADMAP / fin_audit 源码。"""
    ledger = _read(LEDGER)
    assert "0.5775" in ledger and "作废" in ledger, "账本必须登记 v2 作废记录"
    for rel in ("README.md", "ROADMAP.md"):
        text = _read(rel)
        for mark in VOIDED_MARKS:
            assert mark not in text, f"{rel} 引用了已作废读数 {mark!r}（违反 R1）"
    for src in sorted((repo_root() / "fin_audit").glob("*.py")):
        text = src.read_text(encoding="utf-8")
        for mark in VOIDED_MARKS:
            assert mark not in text, f"{src.name} 引用了已作废读数 {mark!r}（违反 R1）"


def test_r2_criterion_misplacement_recorded_not_rewritten():
    """R2：2153 次实验 = 财富阈值判据错位，有效主检验未完成；账本与 STATUS 均须如此记。"""
    ledger = _read(LEDGER)
    assert "判据错位" in ledger
    assert "财富能否达到 e-BH 阈值" in ledger or "财富能否达 e-BH 阈值" in ledger
    assert "k=0/2153" in ledger
    status = _read("STATUS.md")
    assert "判据错位" in status, "STATUS 的 V2 行须按判据错位口径记档"
    assert "H1_STATUS_LEDGER.md" in status, "STATUS 须指向统一账本"
    # 不得把 2153 次实验写成已检验停止规则 FDR 的结论
    for rel in ("README.md", "ROADMAP.md"):
        assert "已检验停止规则" not in _read(rel), f"{rel} 把判据错位实验改写为停止规则检验（违反 R2）"


def test_r3_three_layer_separation_referenced():
    """R3：账本钉三层读数分离模板，erratum 原件在库且含模板锚文本。"""
    ledger = _read(LEDGER)
    assert "三层读数分离" in ledger and "h1_erratum_E2_E3_v1.md" in ledger
    err = _read("03_EXPERIMENTS/h1/h1_erratum_E2_E3_v1.md")
    assert "三层读数分离" in err
    assert "不构成对所有数据生成机制下 FDR 受控的证明" in err


def test_final_verdict_stays_failed():
    """最终裁决：H1 研究价值不通过，不因 D 节数学修补升级。"""
    ledger = _read(LEDGER)
    assert "**不通过（维持" in ledger
    assert "不因 v1.7/v1.8 的数学修补升级" in ledger
    coverage = _read("02_COVERAGE_AUDIT/coverage_v1_8.md")
    assert "H1 最终研究价值仍不通过" in coverage


def test_ledger_evidence_hashes_match_files():
    """账本登记的证据锚点哈希必须与 03_EXPERIMENTS/h1/ 本体一致。"""
    for name, expect in EVIDENCE.items():
        got = _sha16(f"03_EXPERIMENTS/h1/{name}")
        assert got == expect, f"{name} 哈希漂移：账本 {expect} vs 本体 {got}（须回填账本或查漂移）"


def test_roadmap_demotes_h1_candidate():
    """第九轮裁定：ROADMAP v1.2 封存（H1 与主叙事解耦）+ 账本指针；主方法候选移交 v1.3。"""
    r = _read("ROADMAP.md")
    assert "封存（2026-12-06，第九轮审查裁定" in r, "v1.2 缺少封存声明"
    assert "H1_STATUS_LEDGER.md" in r, "封存声明须指向统一账本"
    assert "主方法候选移交" in r, "封存声明须写明主方法候选移交"
    assert "当前主方法候选" in r and "v1.3" in r, "版本序列须标明 v1.3 为当前主方法候选"
    # 封存不得反向升级：不得宣称 H1 翻案已完成或已证实
    assert "H1 翻案完成" not in r and "H1 已证实" not in r
