# -*- coding: utf-8 -*-
"""治理断言：计划不许冒充实现（原 rev1–rev5 快照断言的瘦身继承版）。

2026-12-05 瘦身：fin_audit_blueprint_rev1–rev5.html 已删除（原件见 git 历史
commit bbf310b）。原四快照指纹断言随 HTML 退役；「计划不冒充实现」「两扇门
只有外部证据能开」的机器断言改锚 ROADMAP.md 与保留文件，逐条对应：
  - 版本/模块白名单  → pyproject.toml + fin_audit/ 实体
  - 封板件 O(T^2) 计数 → 01_SEALED_PROTOCOL/seal/d4_crosscheck.py（字节不变）
  - 清单自洽        → MANIFEST.md（条目数 == 表格行数）
  - 05 不冒充真实   → 03_EXPERIMENTS/panel_fixture/README.md + fin_audit 实体
  - 两扇门不开      → ROADMAP.md 状态断言
  - D1 不填假值     → fin_audit/d_gate.py 源码常量
"""
import re
from fin_audit._paths import repo_root


def test_version_is_100_and_all_modules_present():
    """模块白名单精确闭合，不许顺手加新文件冒充完成。"""
    s = (repo_root() / "pyproject.toml").read_text(encoding="utf-8")
    assert re.search(r'version\s*=\s*"([^"]+)"', s).group(1) == "1.17.0"
    assert "rliable>=1.2" in s and "[project.scripts]" in s
    assert 'fin-audit = "fin_audit.cli:main"' in s
    # v1.1.0 D2-01 修订（用户裁定任务清单内）：lifecycle.py（D2-00 冻结规则
    # 的状态机实现）+ provenance.py（D2-01 溯源校验）——非"顺手加文件"，
    # 依据 D_GATE_V2_PREREG.md 与 D2-05 测试锚。
    expected = {"__init__.py", "_paths.py", "splitter.py", "guards.py",
                "metrics.py", "prereg.py", "panel.py", "d_gate.py",
                "aggregate.py", "ebh.py", "cli.py", "report.py",
                "lifecycle.py", "provenance.py", "ingest.py", "web.py",
                "fetch_tencent.py", "fetch_sina.py", "sources.py",
                "pools.py", "fetch_worker.py", "reconcile.py", "pipeline.py",
                "fetch_akshare.py", "trajectory.py", "grid.py",
                "probes.py", "stress.py", "experiment_report.py", "mlflow_export.py",
                "contracts.py", "render_quarto.py"}
    # round-34 修订（用户裁定选型单"先上三件"）：contracts.py —— pandera 形式化
    # 数据契约 + data_quality_report.json 工件进哈希账目（pandera 已过锁定环境
    # 兼容性证据：250 tests 全绿后采纳）；render_quarto.py —— Quarto CLI 可选
    # 渲染（检测→调用→诚实降级，零 Python 依赖，无 CLI 时内建导出不受影响）。
    # 非顺手加文件；验收 = tests/test_contracts.py。
    # round-13 修订（用户裁定采纳工程）：ingest.py —— 把用户收益 CSV 转成
    # 离线契约（fin-audit ingest），采纳层非"顺手加文件"；验收 = 契约被
    # Panel.from_dir 原样读回 + verify 端到端（tests/test_ingest.py）。
    # round-14 修订：web.py —— 最小 Web 工作台（总作战计划第六阶段 v0.2 预览；
    # 可选依赖 [web]，审计核心锁定不动）；验收 = tests/test_web.py 上传→五站→
    # 门状态硬钉展示；CLI serve 子命令懒加载 uvicorn。
    # round-19 修订：fetch_tencent.py —— Web 在线抓取层（腾讯 ifzq fqkline 直连 +
    # 出生证 provenance-at-birth，承 round-11 fetch_realdata_sources.py 血统）；
    # 数据层非统计层，验收 = tests/test_fetch_tencent.py（解析/校验/端点/归档）。
    # round-22 修订：fetch_sina.py（第二源：新浪 getKLineData，仅未复权，实测
    # datalen≤1900 行）+ sources.py（多源注册表 + 整单 fail-over 轮换——口径纪律：
    # 一份契约只能有一个来源，轮换是整单切换不做资产级混源）；验收 = tests/test_sources.py。
    actual = {p.name for p in (repo_root() / "fin_audit").glob("*.py")}
    assert actual == expected, f"模块白名单不符: {actual ^ expected}"


def test_sealed_adapter_o_logt_boundary():
    """封板件仍保留 4 处 .index(O(T^2))——加速只发生在适配层，字节未改。"""
    src = (repo_root() / "01_SEALED_PROTOCOL" / "seal" / "d4_crosscheck.py").read_text(encoding="utf-8")
    assert src.count("list(pred).index(") == 4


def test_manifest_internal_consistency():
    """MANIFEST 自身等式；zip 等式由打包脚本终检承担，避免 pytest 自指失败。"""
    m = (repo_root() / "MANIFEST.md").read_text(encoding="utf-8")
    n = int(re.search(r"清单条目\s+(\d+)", m).group(1))
    rows = [l for l in m.splitlines() if l.startswith("| `") and "` |" in l]
    assert len(rows) == n, f"表格行 {len(rows)} != 声明 {n}"


def test_05_blocked_and_07_complete():
    """工程线走完，但真实 D 门不得被合成夹具冒充；07 已完成且不许被写成未完成。"""
    readme = (repo_root() / "03_EXPERIMENTS/panel_fixture/README.md").read_text(encoding="utf-8")
    assert "BLOCKED" in readme and "不冒充真实行情" in readme
    for f in ("cli.py", "report.py"):
        assert (repo_root() / "fin_audit" / f).is_file(), f"{f} 应在 1.0.0 出现"


def test_two_gates_still_closed():
    """四个里程碑走完 ≠ 验收完成；F 门与 D 门只有外部世界能开（锚 ROADMAP）。"""
    r = (repo_root() / "ROADMAP.md").read_text(encoding="utf-8")
    assert "F 门" in r and "逐符号" in r
    assert "BLOCKED" in r or "真实数据" in r
    assert "工具链完工只裁内部一致性" in r or "只有外部证据能开" in r
    assert "不可篡改审计报告产出" not in r, "过度措辞不得回归"


def test_h1_status_not_upgraded():
    """H1 状态不得升级：当前代际与全部留档历史代际都必须维持 UNCERTAIN。"""
    for name in ("coverage_v1_8.md", "coverage_v1_7.md", "coverage_v1_6.md"):
        v = (repo_root() / "02_COVERAGE_AUDIT" / name).read_text(encoding="utf-8")
        assert "UNCERTAIN" in v, f"{name} 缺少 UNCERTAIN（H1 状态不得升级）"
        assert "暂不签字" in v or "不签字" in v, f"{name} 缺少不签字声明"
    status = (repo_root() / "STATUS.md").read_text(encoding="utf-8")
    assert "停止创新叙事" in status


def test_d1_fields_not_faked():
    """D1 真实字段留空常量在 d_gate.py 源码里，不填假值。"""
    src = (repo_root() / "fin_audit" / "d_gate.py").read_text(encoding="utf-8")
    assert "UNKNOWN" in src and "不填假值" in src


def test_prereg_threshold_wording():
    src = (repo_root() / "fin_audit" / "prereg.py").read_text(encoding="utf-8")
    assert "预注册" in src


def test_sealed_run_in_subprocess():
    """封板件以子进程门禁执行，绝不原地 import（锚 guards.py 纪律 docstring）。"""
    src = (repo_root() / "fin_audit" / "guards.py").read_text(encoding="utf-8")
    assert "子进程" in src and "原地 import" in src
