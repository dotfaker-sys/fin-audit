# -*- coding: utf-8 -*-
"""test_dind_audit.py — D-IND 实现级 checker 的机器断言（第九轮交付物 3/3）。

checker 本体：03_EXPERIMENTS/h1/dind_ledger_audit.py（对 h1_montecarlo_v5 的
实现层五项检查：账目清单钉死 / 记账纯度 / D-0′ 合规 / 随机化停时清点 / 毒丸哨兵）。

纪律：checker 默认**只打印不写文件**；本测试以 stdout 对拍已提交的
dind_ledger_audit_result.txt（确定性 + 源码变更强制重新审计），绝不改写存档。
"""
import subprocess
import sys
from pathlib import Path

from fin_audit._paths import repo_root

CHECKER = "03_EXPERIMENTS/h1/dind_ledger_audit.py"
ARCHIVE = "03_EXPERIMENTS/h1/dind_ledger_audit_result.txt"


def _run_checker():
    return subprocess.run(
        [sys.executable, str(repo_root() / CHECKER)],
        capture_output=True, text=True, encoding="utf-8",
        cwd=str(repo_root() / "03_EXPERIMENTS" / "h1"))


def test_checker_passes_all_five_checks():
    r = _run_checker()
    assert r.returncode == 0, f"checker 失败：\n{r.stdout[-2000:]}"
    assert "DIND-AUDIT PASS" in r.stdout
    # 五项检查各一条 PASS 锚线
    for anchor in ("[INV1]", "[INV2]", "[D0-1]", "[D0-2]", "[SENT]"):
        assert anchor in r.stdout


def test_result_archive_is_deterministic_rerun():
    """已提交存档 == 重跑 stdout（逐字节）；v5 源码或结果变更即失败，强制重新审计。"""
    r = _run_checker()
    committed = (repo_root() / ARCHIVE).read_bytes()
    assert r.stdout.encode("utf-8").replace(b"\r\n", b"\n") == committed, (
        "checker 输出与已提交存档不一致：源码/结果变更后必须 --write 重新落盘并随源码同提交")


def test_s2_randomized_stop_is_classified_not_silenced():
    """S2 随机化停时必须如实分类（D-0′ 方案 A 覆盖之外 + 方案 B 指针），不得静默。"""
    r = _run_checker()
    assert "随机化停时" in r.stdout and "S2" in r.stdout
    assert "方案 B" in r.stdout
    assert "主检验规则 S3 ∈ 确定性停时集合: PASS" in r.stdout


def test_poisoned_sentinel_detects_both_faces():
    """毒丸哨兵：记账期 RNG 调用与未来索引读必须双命中，干净字段不得误报。"""
    r = _run_checker()
    assert "bad_rng_field" in r.stdout and "bad_future_field" in r.stdout
    assert "ok_field 未误报" in r.stdout
