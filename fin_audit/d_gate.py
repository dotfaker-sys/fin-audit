# -*- coding: utf-8 -*-
"""d_gate.py — v0.3.0 行动清单 04：离线数据契约 + 自动 exception schema v2。

**本文件不含任何四冻结字段的取值常量。** 冻结口径由 `load_frozen_fields()` 从
`01_SEALED_PROTOCOL/protocol.md` 的「## 0. splitter 冻结段」代码块机器解析；
校验器逐项比对「解析出的冻结值」与「输入契约声明值」。

这是整条线最硬的一条教训在 v0.3.0 的落地：**哨兵自己必须是结构，不是字面量**。
若把冻结值抄成常量，守卫就退化成「必须与工件保持字面量同步」的定义性弱点 ——
即注4b 字面量红线的活体反例。解析不到结构时**响亮抛错**，不 fallback 到常量。

三个不可越界的纪律
------------------
1. `env_commit_hash` 只从输入契约的 env manifest 读取；读不到记 `UNKNOWN` 并产生
   **阻塞性 notice**。绝不调用本机版本控制命令取 HEAD、绝不拿本机仓库哈希冒充环境指纹
   （指纹必须来自交付本体，⑦ 号账同族风险）。
2. D1 回传字段不填假值。合成夹具产出的每条记录都带 `fixture=True` 且 `source`
   指向夹具文件本身；真实环境字段仍留待 D1 回传。
3. `field` 只能是四冻结字段之一（protocol.md schema v2 明文约束）。因此
   env hash 缺失 / 日历含周末 / 疑似退市未标注等**不塞进 exception**，
   另立 `ContractNotice`，避免扩展 schema 造成「字段越权」。

行动清单 05（真实含退市股离线样本 + D1 六项）**不在本版**：本环境免费 API 403、
无机构数据权限。本层只用合成夹具证明契约结构可跑，不宣称 D 门已开。
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field as dc_field
from pathlib import Path
from typing import Any

import pandas as pd

from . import panel
from ._paths import artifact
from .prereg import PREREG

__all__ = ["load_frozen_fields", "ExceptionRecord", "ContractNotice", "ContractReport",
           "ProtocolContractError", "validate_protocol_contract", "SCHEMA_V2_FIELDS"]

SCHEMA_V2_FIELDS = ("field", "frozen", "observed", "source",
                    "env_commit_hash", "disposition")

_SECTION_RE = re.compile(
    r"##\s*0\.\s*splitter\s*冻结段.*?```[^\n]*\n(.*?)```", re.S)
_ASSIGN_RE = re.compile(r"^\s*([A-Za-z0-9_.]+)\s*=\s*([^\s#]+)", re.M)


def load_frozen_fields(*, text: str | None = None, path: str | Path | None = None) -> dict[str, str]:
    """从冻结工件解析四冻结字段 —— 唯一真源，零字面量守卫。

    `text` 仅供测试注入（例如把解析源里的某个值改掉，验证判定确实来自工件）。
    结构缺失 / 字段数异常一律抛错，不静默降级。
    """
    if text is None:
        p = Path(path) if path is not None else artifact("protocol.md")
        text = p.read_text(encoding="utf-8")
    m = _SECTION_RE.search(text)
    if m is None:
        raise ValueError("protocol.md 未找到『## 0. splitter 冻结段』代码块 —— 结构已变，停止校验")
    fields = {k: v for k, v in _ASSIGN_RE.findall(m.group(1))}
    if len(fields) != 4:
        raise ValueError(f"冻结字段解析数 {len(fields)} != 4（{sorted(fields)}）—— 不静默沿用旧口径")
    return fields


@dataclass(frozen=True)
class ExceptionRecord:
    """protocol.md 的 exception schema v2，六个必填字段 + 两个夹具来源字段。"""
    field: str
    frozen: str
    observed: str
    source: str
    env_commit_hash: str
    disposition: str
    fixture: bool
    reason: str

    def as_schema(self) -> dict[str, str]:
        """只返回 schema v2 的六字段，供外部审计直接对表。"""
        return {k: str(getattr(self, k)) for k in SCHEMA_V2_FIELDS}


@dataclass(frozen=True)
class ContractNotice:
    kind: str
    detail: str
    fixture: bool
    blocking: bool = False
    note: str = ("结构性告警：field 不是四冻结字段之一，故不进 exception schema v2；"
                 "不自动修改输入元数据。")


@dataclass(frozen=True)
class ContractReport:
    ok: bool
    exceptions: tuple[ExceptionRecord, ...]
    notices: tuple[ContractNotice, ...]
    frozen_fields: dict[str, str]
    fixture: bool
    source: str
    declared_count: int
    note: str = ("契约校验只裁内部一致性；符合性（数据对现实）归 D 门行动清单 05，本版未开。")


class ProtocolContractError(Exception):
    def __init__(self, report: "ContractReport"):
        super().__init__(f"离线数据契约与冻结口径冲突: {[e.field for e in report.exceptions]}")
        self.report = report


def _read_manifest(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as ex:
        raise ValueError(f"env_manifest.json 非合法 JSON: {path} ({ex})") from ex


def validate_protocol_contract(directory, *, strict: bool = True,
                               frozen_text: str | None = None,
                               fixture: bool | None = None) -> ContractReport:
    """自动比对离线输入契约与冻结口径，冲突即产出 schema v2 结构化记录。

    `strict=True`（默认）时发生冲突或阻塞性 notice 会抛 `ProtocolContractError`，
    异常对象携带完整 report —— 「自动拦截」与「自动生成记录」两者同时成立。
    """
    d = Path(directory)
    missing = [f for f in PREREG.required_files if not (d / f).is_file()]
    if missing:
        raise FileNotFoundError(f"离线数据契约缺文件: {missing}（目录 {d}）—— 响亮失败，不静默补默认值")

    frozen = load_frozen_fields(text=frozen_text)
    man_path = d / "env_manifest.json"
    man = _read_manifest(man_path)
    is_fixture = bool(man.get("fixture", False)) if fixture is None else bool(fixture)

    declared = man.get("declared_fields", {})
    if not isinstance(declared, dict):
        raise ValueError("env_manifest.declared_fields 必须是对象")

    hash_val = man.get("env_commit_hash")
    if not isinstance(hash_val, str) or not hash_val.strip():
        hash_val = PREREG.unknown_token
        notices_extra = [ContractNotice(
            "ENV_HASH_UNAVAILABLE",
            "env_manifest 未提供 env_commit_hash；记 UNKNOWN 并阻塞验收。"
            "不拿本机 git 哈希冒充环境指纹，不填假值。",
            is_fixture, blocking=True)]
    else:
        notices_extra = []

    exceptions: list[ExceptionRecord] = []
    notices: list[ContractNotice] = list(notices_extra)

    for f_name, frozen_val in frozen.items():
        observed = declared.get(f_name)
        if observed is None:
            observed = PREREG.unknown_token
            notices.append(ContractNotice(
                "DECLARATION_MISSING",
                f"env_manifest.declared_fields 缺少 {f_name!r}，observed 记 UNKNOWN",
                is_fixture, blocking=True))
        if str(observed) != str(frozen_val):
            exceptions.append(ExceptionRecord(
                field=f_name, frozen=str(frozen_val), observed=str(observed),
                source=f"{man_path}#declared_fields.{f_name}",
                env_commit_hash=hash_val,
                disposition=PREREG.disposition_default,
                fixture=is_fixture,
                reason="输入契约声明值与冻结工件解析值不一致（逐项机器比对，无硬编码常量）"))

    # ---- 结构性检查（不进 schema v2） ----
    cal = pd.read_csv(d / "trading_calendar.csv")
    if "date" not in cal.columns:
        raise ValueError("trading_calendar.csv 缺 'date' 列")
    cal_dates = pd.DatetimeIndex(pd.to_datetime(cal["date"]))
    weekend = int((cal_dates.dayofweek >= 5).sum())
    if weekend:
        notices.append(ContractNotice(
            "WEEKEND_IN_TRADING_CALENDAR",
            f"trading_calendar 含 {weekend} 个周末日期；本契约要求完整交易日日历",
            is_fixture, blocking=True))

    # 复用 panel 的列契约（单一真源），不重写一遍必需列清单
    p = panel.Panel.from_dir(d, fixture=is_fixture)
    for n in p.notices:
        notices.append(ContractNotice(n.kind, f"{n.asset_id}: {n.detail}", is_fixture))

    ok = (not exceptions) and (not any(n.blocking for n in notices))
    report = ContractReport(
        ok=ok, exceptions=tuple(exceptions), notices=tuple(notices),
        frozen_fields=frozen, fixture=is_fixture, source=str(d),
        declared_count=len(declared))
    if strict and not ok:
        raise ProtocolContractError(report)
    return report
