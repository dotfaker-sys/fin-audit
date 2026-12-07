# -*- coding: utf-8 -*-
"""门禁 01：封板件主入口 / 电池 / 冒烟 / 哈希梯子 / 字节只读 / 跨 CWD 复跑。"""
import subprocess
import sys
import zipfile
import io
from pathlib import Path
from fin_audit import guards
from fin_audit._paths import artifact, repo_root

def test_gate_main_7of7_6of6():
    r = guards.run_sealed("seal/d4_crosscheck.py")
    assert r.returncode == 0, r.stderr
    assert "门禁 main 7/7 + tie 6/6" in r.stdout
    assert r.stdout.count("[PASS]") == 13 and "[FAIL]" not in r.stdout

def test_batteries_all_killed_as_subprocess():
    for name, r in guards.run_batteries():
        assert r.returncode == 0, f"{name}: {r.stderr}"
    v3 = guards.run_sealed("seal/mutation_battery.py").stdout
    v31 = guards.run_sealed("seal/mutation_battery_v31.py").stdout
    assert "3 运行时变异全灭" in v3 and "3 运行时变异全灭" in v31
    assert "('assassin', '+', '运行时零捕手(隔离)', ['main'])" in v31

def test_eval_smoke_v11_21of21():
    r = guards.run_sealed("smoke/eval_smoke_v11.py")
    assert r.returncode == 0, r.stderr
    assert "ALL GREEN (21/21)" in r.stdout

def test_hash_ladder_r4():
    r = guards.run_sealed("src_axis/hash_ladder.py", args=[str(artifact("smoke/eval_smoke_v11.py"))])
    assert r.returncode == 0, r.stderr
    assert "R4 df3805dc2ad18177" in r.stdout

def test_sealed_py_bytes_unchanged():
    ok, bad = guards.sealed_hashes_unchanged()
    assert ok, "封板件被改动: " + "; ".join(bad)

def test_history_zip_openable():
    """rl_finance_audit_archive.zip 是封板件 0 改动对拍基准（guards.sealed_hashes_unchanged）。

    2026-12-05 瘦身：coverage_audit_bundle / step2_evidence_bundle 两个纯打包冗余 zip
    已删除（原件见 git 历史 commit bbf310b），对拍基准单独保留。
    """
    d = repo_root() / "04_DELIVERY_HISTORY"
    z = zipfile.ZipFile(io.BytesIO((d / "rl_finance_audit_archive.zip").read_bytes()))
    assert z.testzip() is None and len(z.namelist()) == 22

def test_third_party_deps_present():
    """F 门对拍依赖显式预检：缺了就报清楚，不静默 skip、不吞 ImportError。"""
    import importlib.util
    missing = [m for m in ("purgedcv", "arch", "numpy", "pandas", "scipy")
               if importlib.util.find_spec(m) is None]
    assert not missing, ("缺少运行期依赖 " + ", ".join(missing)
                         + "；请执行 pip install -e . 或 pip install -r REQUIREMENTS_LOCKED.txt")


def test_cross_cwd_repro_is_cwd_independent(tmp_path):
    """三种 CWD × 5 实验脚本：rc=0 且 stdout == 脚本自写存档（逐字节）。

    跨平台：存档为 CRLF、subprocess(text=True) 为 LF，比较前统一换行；
    第二 CWD 用 pytest 临时目录，不依赖任何 Linux 绝对路径。
    """
    E = repo_root() / "03_EXPERIMENTS"
    scripts = {
        "h1/h1_samplesize.py": "h1/h1_samplesize_result.txt",
        "h1/h1_montecarlo.py": "h1/h1_results.txt",
        "f_gate/f_gate_compare.py": "f_gate/f_gate_results.txt",
        "f_gate/f_gate_attribution.py": "f_gate/f_gate_attribution.txt",
        "d_gate/d_gate_adaptation.py": "d_gate/d_gate_adaptation.txt",
    }
    roots = [repo_root(), tmp_path, None]
    for s, res in scripts.items():
        outs = []
        for cwd in roots:
            if cwd is None:
                c = E / Path(s).parent; cmd = [sys.executable, Path(s).name]
            else:
                c = cwd; cmd = [sys.executable, str(E / s)]
            r = subprocess.run(cmd, cwd=str(c), capture_output=True, text=True,
                               encoding="utf-8", timeout=300)
            assert r.returncode == 0, f"{s} @ {c}: {r.stderr[-400:]}"
            outs.append(r.stdout.encode("utf-8"))
        assert outs[0] == outs[1] == outs[2], f"{s}: 跨 CWD stdout 不一致"
        nl = lambda b: b.replace(bytes([13, 10]), bytes([10]))
        assert nl(outs[0]) == nl((E / res).read_bytes()), f"{s}: stdout != 存档"
