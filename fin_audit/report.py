# -*- coding: utf-8 -*-
"""report.py — v1.0.0 行动清单 07：确定性审计报告 + SHA-256 账目与自检。

## 证词纪律：为什么这里不写「不可篡改」

蓝图原文的目标栏写过「不可篡改审计报告」，本版**撤回该措辞**（记入 rev5 / R5）。
按 protocol.md 注5补2：存档**防改不防编**；非伪造性是协议属性，由**第四站复跑**承担，
不由 SHA-256 单独提供。哈希能做的是**篡改检测**：把输入与工件的指纹记进账目，
任何人重算即可发现字节漂移。因此本模块产出的是
「带 SHA-256 账目、可独立复算的审计报告」，**不宣称不可篡改、不宣称不可伪造**。

## 自指边界

报告**不记录自身的哈希**（与 MANIFEST 同族）：自指会导致改报告即改哈希的死循环。
`hashes` 只覆盖 (a) 输入契约文件与 config、(b) 只读封板工件；
`report.json` / `report.md` 自身的指纹由外部 MANIFEST / 打包脚本承担。

## 两个「环境」不许混

* `environment.runtime_versions`：Python / NumPy / Pandas / SciPy / purgedcv / arch /
  rliable 的**运行环境**版本指纹。跨机器必然不同，故报告字节确定性**只在同环境成立**
  （与注5补3「跨环境一律第四站行为对拍，不拿全文件哈希跨环境签」一致）。
* `environment.env_commit_hash`：D1 回传字段，**只从离线数据契约的 env_manifest 读**，
  读不到记 `UNKNOWN`。绝不取本机版本控制 HEAD —— 指纹必须来自交付本体（⑦ 号账同族）。
  合成夹具里的 `FIXTURE_ONLY_...` 明确标为夹具标识，不是真实提交哈希。

## 门状态是边界声明，不是验收结论

`GATE_STATES` 三扇门状态由**人工复核裁定**（round-32，2026-12-07）：

* **F 门 = PASS**（round-32 用户签字开启）：DSR/PBO/SPA 三项公式逐符号对一手原文
  销案完成（`formula_audit/P05_DSR/PBO/SPA_audit.md` 三文件）；e-BH 表面冲突已裁决
  （`f_gate_ebh_alignment_result.json`：对齐后 FDR=0.000 ≤ α，冲突源=盯盘式早停，
  非实现 bug——arXiv:2502.08539 Supp.5.5 自带反例机制）。
* **D 门 = BLOCKED**（不变）：真实行情含退市股取证 + 来源核实 + D1 六项 + 独立复跑，
  仍未完成。
* **D1 门 = PENDING**（不变）：环境提交哈希与六项回传，待回传。

**F 门 PASS ≠ 验收完成**：F 只代表公式保真度可信（统计公式与原文一致）；
不回答"策略会赚钱"、不回答"数据对现实"（那是 D 门）、不回答"环境可归因"（D1）。
"""
from __future__ import annotations

import hashlib
import importlib
import json
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ._paths import sealed_root
from . import d_gate as dg

__all__ = [
    "GATE_STATES",
    "REPORT_SCHEMA",
    "SELF_HASH_SCOPE_NOTE",
    "VERDICT",
    "HashCheck",
    "artifact_hashes",
    "build_report",
    "input_hashes",
    "render_json",
    "render_markdown",
    "runtime_fingerprint",
    "sha256_file",
    "verify_hashes",
]

REPORT_SCHEMA = "fin_audit_report/v1"
# round-32（用户签字 2026-12-07）：F 门 NOT_OPEN → PASS
# 依据：formula_audit 三文件（DSR 4 锚点 MATCH / PBO 逐字 + 方向实验 / SPA JBES 逐符号）
#       + e-BH 对齐实验（f_gate_ebh_alignment_result.json：对齐后 FDR=0.000 ≤ α）
# D 门 BLOCKED 与 D1 门 PENDING 不变。
# 注意：F=PASS ≠ "策略有效"——F 只代表公式保真度可信（统计公式与原文一致）。
GATE_STATES = {"F": "PASS", "D": "BLOCKED", "D1": "PENDING"}
VERDICT = ("内部一致性流水线跑通；符合性未裁。"
           "F 门（公式对一手原文）与 D 门（数据对现实）只有外部世界能回答。")

SELF_HASH_SCOPE_NOTE = (
    "报告不记录自身哈希（避免自指）；账目只覆盖输入契约文件、config 与只读封板工件。"
    "report.json / report.md 的指纹由外部 MANIFEST 或打包脚本终检承担。"
    "SHA-256 提供篡改检测，不提供不可伪造性；非伪造性由第四站复跑承担。"
)

_NOTE_ENV = ("运行环境版本指纹 ≠ D1 回传的 env_commit_hash；后者来自离线数据契约，"
             "读不到记 UNKNOWN，不取本机版本控制 HEAD。跨环境版本必然不同，"
             "故报告字节确定性只在同环境成立；跨环境一律走第四站行为对拍。")


# ---------------------------------------------------------------- 哈希
def sha256_file(p: str | Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def input_hashes(data_dir: str | Path, config_path: str | Path) -> dict[str, str]:
    """逻辑键 → 指纹。键不含绝对路径，保证报告跨 CWD 可复算。"""
    d = Path(data_dir)
    out: dict[str, str] = {}
    for f in dg.PREREG.required_files:
        p = d / f
        if not p.is_file():
            raise FileNotFoundError(f"输入契约缺文件: {p}")
        out[f"inputs/{f}"] = sha256_file(p)
    # round-30（用户复核）：出生证若随契约归档，必须进哈希账目——
    # "来源/接口/抓取时间/原始字节哈希"随契约进 ledger 才算兑现"随归档可复验"。
    # round-34：pandera 数据质量报告同理——随契约归档即进账目。
    for extra in ("fetch_provenance.json", "data_provenance.json",
                  "cross_source_report.json", "data_quality_report.json"):
        p = d / extra
        if p.is_file():
            out[f"inputs/{extra}"] = sha256_file(p)
    out["inputs/verify_config.json"] = sha256_file(config_path)
    return dict(sorted(out.items()))


def artifact_hashes() -> dict[str, str]:
    """只读封板工件的指纹（键相对 sealed_root）。"""
    root = sealed_root()
    out = {}
    for p in sorted(root.rglob("*.py")):
        rel = p.relative_to(root).as_posix()
        out[f"sealed/{rel}"] = sha256_file(p)
    return dict(sorted(out.items()))


def _resolve(logical_key: str, data_dir: Path, config_path: Path) -> Path:
    if logical_key == "inputs/verify_config.json":
        return Path(config_path)
    if logical_key.startswith("inputs/"):
        return data_dir / logical_key[len("inputs/"):]
    if logical_key.startswith("sealed/"):
        return sealed_root() / logical_key[len("sealed/"):]
    raise ValueError(f"未知哈希账目键: {logical_key!r}")


@dataclass(frozen=True)
class HashCheck:
    ok: bool
    checked: int
    mismatches: tuple[str, ...]
    note: str = SELF_HASH_SCOPE_NOTE

    def as_dict(self) -> dict:
        return dict(ok=self.ok, checked=self.checked,
                    mismatches=list(self.mismatches), note=self.note)


def verify_hashes(record: dict, *, data_dir: str | Path,
                  config_path: str | Path) -> HashCheck:
    """重算账目里的每个文件，返回 0 偏差自检结果。

    这是**可独立复算**的检测器：任何人拿到报告 + 输入目录都能重跑。
    **fail-closed**（v1.0.1 修复 ROADMAP v1.0.x #1 空账目漏洞）：
    账目为空（无任何可校验条目）时判 not-ok——空账目绿灯 = 自检形同虚设。
    """
    d = Path(data_dir)
    merged = {**record.get("inputs", {}), **record.get("artifacts", {})}
    if not merged:
        return HashCheck(ok=False, checked=0,
                         mismatches=("账目为空：无可校验条目，自检 fail-closed",))
    mism: list[str] = []
    for k, expected in sorted(merged.items()):
        p = _resolve(k, d, Path(config_path))
        if not p.is_file():
            mism.append(f"{k}: 文件缺失")
            continue
        got = sha256_file(p)
        if got != expected:
            mism.append(f"{k}: {got[:16]} != {expected[:16]}")
    return HashCheck(ok=not mism, checked=len(merged), mismatches=tuple(mism))


# ---------------------------------------------------------------- 环境指纹
def _ver(name: str) -> str:
    """先取模块 __version__，无则用已安装发行包元数据（rliable 无 __version__）。"""
    try:
        v = getattr(importlib.import_module(name), "__version__", None)
        if v:
            return str(v)
    except Exception:
        pass
    try:
        from importlib.metadata import version
        return str(version(name))
    except Exception:
        return "UNKNOWN"


def runtime_fingerprint(env_commit_hash: str = "UNKNOWN",
                        env_commit_hash_source: str = "env_manifest.json") -> dict:
    return dict(
        python=platform.python_version(),
        numpy=_ver("numpy"), pandas=_ver("pandas"), scipy=_ver("scipy"),
        purgedcv=_ver("purgedcv"), arch=_ver("arch"), rliable=_ver("rliable"),
        env_commit_hash=env_commit_hash,
        env_commit_hash_source=env_commit_hash_source,
        note=_NOTE_ENV,
    )


# ---------------------------------------------------------------- 报告装配
def _jsonable(x: Any) -> Any:
    if isinstance(x, (str, int, float, bool)) or x is None:
        return x
    if isinstance(x, Path):
        return x.as_posix()
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set)):
        return [_jsonable(v) for v in x]
    if hasattr(x, "as_dict"):
        return _jsonable(x.as_dict())
    from dataclasses import is_dataclass, asdict
    if is_dataclass(x):
        return _jsonable(asdict(x))
    return repr(x)


def build_report(*, data_dir: str | Path, config_path: str | Path,
                 config: dict, stages: list[dict],
                 hashes: dict, hash_check: HashCheck,
                 run_id: str, provenance: dict,
                 env_commit_hash: str = "UNKNOWN") -> dict:
    """装配报告。**不含 wall-clock** —— 确定性的唯一来源纪律。"""
    # round-32：F=PASS 合法集（用户签字）
    assert set(GATE_STATES.values()) == {"PASS", "BLOCKED", "PENDING"}
    # fail-closed（v1.0.1，ROADMAP v1.0.x #1）：空账目不许装配报告
    assert hashes.get("inputs"), "inputs 账目为空，拒绝装配报告（fail-closed）"
    assert hashes.get("artifacts"), "artifacts 账目为空，拒绝装配报告（fail-closed）"
    return dict(
        schema=REPORT_SCHEMA,
        run_id=run_id,
        verdict=VERDICT,
        determinism=dict(
            wall_clock_in_report=False,
            policy="不含运行时间戳；run_id 由 config 字节 + 输入指纹派生；"
                   "RNG 全部种子化；同环境同输入 → report.json 逐字节一致",
            scope="跨环境因 runtime_versions 必然不同，按注5补3 走第四站行为对拍",
        ),
        provenance=dict(provenance),
        gates=dict(**GATE_STATES, note=(
            "工具链完工 ≠ 验收完成。F 门需一手文献逐符号销案；D 门需含退市股真实行情；"
            "D1 六项待回传。三扇门状态由 report.py 常量硬钉，不许被流水线结果改成 OPEN。")),
        stages=list(stages),
        environment=runtime_fingerprint(env_commit_hash),
        hashes=dict(hashes, scope_note=SELF_HASH_SCOPE_NOTE),
        hash_check=hash_check.as_dict(),
        boundaries=[
            "不宣称防篡改保证、不宣称不可伪造：SHA-256 只提供可独立复算的篡改检测，"
            "非伪造性由第四站复跑承担",
            "CLI 跑通只裁内部一致性，不代表公式保真度或真实金融有效性",
            "数据分层（round-30 更新）：内置样例=synthetic_fixture；裸上传=unverified_upload"
            "（真实性由使用者自证）；在线抓取=vendor_snapshot（接口级可核验：来源/接口/"
            "抓取时间/原始字节哈希随契约归档并进本哈希账目；前/后复权口径为数据商绑定）。"
            "交易所级权威数据尚未取证——数据对现实仍归 D 门（BLOCKED）",
            "H1 全 H₀ 实验已强证伪，方法创新叙事已收口；e-BH 只是已发表规则的实现",
            "无模型训练、无交易/模型 API、无 GPU、无可投稿结论；"
            "在线抓取仅覆盖 A 股日线且行情端点为第三方接口（可用性随其浮动）",
        ],
    )


def render_json(report: dict) -> str:
    return json.dumps(_jsonable(report), sort_keys=True, ensure_ascii=False,
                      indent=2, separators=(",", ": ")) + "\n"


def _md_table(rows: list[tuple[str, str]]) -> str:
    return "\n".join(["| 项 | 值 |", "|---|---|"] +
                     [f"| {a} | {b} |" for a, b in rows])


def render_markdown(report: dict) -> str:
    """可读报告。**形状参照级**：哈希值由机器在运行时填入，本文档模板不预置任何指纹串。"""
    g = report["gates"]
    lines = [
        "# fin-audit verify — 审计报告",
        "",
        f"**schema**：`{report['schema']}`　**run_id**：`{report['run_id']}`",
        "",
        f"> **结论**：{report['verdict']}",
        "",
        "## 0. 数据来源与门状态（先读这一段）",
        "",
        _md_table([
            ("data_kind", str(report["provenance"].get("data_kind", "?"))),
            ("fixture", str(report["provenance"].get("fixture", "?"))),
            ("F 门 / 公式对一手原文", g["F"]),
            ("D 门 / 数据对现实", g["D"]),
            ("D1 六项回传", g["D1"]),
        ]),
        "",
        g["note"],
        "",
        "## 1. 流水线各站",
        "",
        "| 站 | 状态 | 摘要 |",
        "|---|---|---|",
    ]
    for s in report["stages"]:
        detail = s.get("summary", "")
        lines.append(f"| `{s['name']}` | {s['status']} | {detail} |")
    lines += ["", "## 2. 统计读数（描述性 / 决策双通道物理隔离）", ""]
    ch = next((s for s in report["stages"] if s["name"] == "statistics"), None)
    if ch and "channels" in ch:
        lines += ["**描述性通道**（DSR/PSR/PBO/SPA — 只陈述证据强度，不作拒绝）", "",
                  "```json",
                  json.dumps(_jsonable(ch["channels"]["descriptive"]),
                             ensure_ascii=False, indent=2, sort_keys=True),
                  "```", "",
                  "**决策通道**（e-BH 拒绝集 — 与描述性读数不可相加、不可互替）", "",
                  "```json",
                  json.dumps(_jsonable(ch["channels"]["decision"]),
                             ensure_ascii=False, indent=2, sort_keys=True),
                  "```", ""]
    lines += ["## 3. 环境指纹", "",
              _md_table([(k, str(v)) for k, v in report["environment"].items()
                         if k != "note"]),
              "", report["environment"]["note"], "",
              "## 4. SHA-256 账目与自检", ""]
    h = report["hashes"]
    hc = report["hash_check"]
    lines += [f"- 输入契约文件：**{len(h.get('inputs', {}))}** 个",
              f"- 只读封板工件：**{len(h.get('artifacts', {}))}** 个 `.py`",
              f"- 自检：**checked={hc['checked']}，mismatches={len(hc['mismatches'])}，"
              f"ok={hc['ok']}**",
              ""]
    if hc["mismatches"]:
        lines += ["**偏差明细**：", ""] + [f"- `{m}`" for m in hc["mismatches"]] + [""]
    lines += [h["scope_note"], "", "## 5. 边界声明", ""]
    lines += [f"- {b}" for b in report["boundaries"]]
    lines += ["", "---", "",
              "*本报告为机器产物；哈希账目可独立复算。打包不是盖章，工具链完工不是验收完成。*",
              ""]
    return "\n".join(lines)
