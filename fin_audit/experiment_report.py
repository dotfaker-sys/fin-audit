# -*- coding: utf-8 -*-
"""experiment_report.py — 实验级报告（round-26）：管线 + 探针 + 压力 → 一份 Markdown/JSON。

定位：实验报告**只汇编已有产物**（pipeline_report / probes / stress 各自的 JSON），
不新增判断、不改写读数——报告权威形态仍是可复算的底层 JSON/MD。
"""
from __future__ import annotations

import json
from pathlib import Path

__all__ = ["build_experiment_report"]


def _load(path: Path) -> dict | None:
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def build_experiment_report(out_dir: str | Path, title: str = "QuantAudit 实验") -> dict:
    out = Path(out_dir)
    pipe = _load(out / "pipeline_report.json")
    probes = _load(out / "probes.json") or _load(out / "trajectory_probes.json")
    stress = _load(out / "stress_report.json")
    if pipe is None and probes is None and stress is None:
        from .fetch_tencent import FetchError
        raise FetchError("实验目录下没有任何可汇编产物（pipeline_report/probes/stress）")

    lines = [f"# {title}", "",
             "> 本报告由已有产物汇编（不新增判断）；审计裁决以五站 + 哈希账目为准。", ""]

    if pipe:
        agg = pipe["aggregate"]
        lines += [f"## 池（预注册）",
                  f"- 池名：{pipe['pool_name']}（sha256 `{pipe['pool_sha256'][:16]}…`）",
                  f"- 选取规则：{pipe['rules_note']}",
                  f"- 数据源：{pipe['source_id']} · 口径：{pipe['adjust_method']} · 窗口：{pipe['window']}",
                  f"- 桶：{agg['buckets_ok']}/{agg['buckets_total']} 成功，失败 {agg['buckets_failed']}",
                  f"- 门状态（硬钉）：{agg['gates_pinned']}", ""]
        lines += ["| 桶 | 资产 | rc | 门 | DSR p | PBO | SPA |", "|---|---|---|---|---|---|---|"]
        for r in pipe["results"]:
            d = r.get("descriptive") or {}
            gates = r.get("gates") or {}
            lines.append(f"| {r['bucket']} | {len(r.get('codes', []))} | {r.get('rc')} | "
                         f"{gates.get('F')}/{gates.get('D')}/{gates.get('D1')} | "
                         f"{d.get('dsr_p_value', '—')} | {d.get('pbo', '—')} | {d.get('spa_consistent', '—')} |")
        lines.append("")

    if probes:
        lines += ["## 探针读数（非审计结论）", ""]
        for p_ in probes.get("probes", []):
            lines.append(f"- **{p_['probe']}**：{p_['verdict']}"
                         + (f"（baseline {p_.get('baseline_sr')} → lagged {p_.get('lagged_sr')}）"
                            if "baseline_sr" in p_ else ""))
        lines.append("")

    if stress:
        lines += ["## 压力场景（展示层读数）", "",
                  "| 场景 | 说明 | 展示 SR | rc |", "|---|---|---|---|"]
        for r in stress["results"]:
            lines.append(f"| {r['bucket']} | {stress['scenarios'][r['bucket']]} | "
                         f"{stress['sr_display'].get(r['bucket'], '—')} | {r.get('rc')} |")
        lines.append("")
        lines.append(f"> {stress['disclaimer']}")
        lines.append("")

    lines += ["## 边界（不变）", "",
              "- 绿灯只裁内部一致性，不代表公式验真或真实金融有效性。",
              "- 本报告为汇编视图；逐条读数的权威形态 = 各产物 JSON（可复算）。", ""]

    md = "\n".join(lines)
    (out / "experiment_report.md").write_text(md, encoding="utf-8", newline="\n")
    report = {"schema": "fin_audit_experiment/1", "title": title,
              "artifacts": {"pipeline": pipe is not None, "probes": probes is not None,
                            "stress": stress is not None}}
    (out / "experiment_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return report
