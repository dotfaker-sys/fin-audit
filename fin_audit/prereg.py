# -*- coding: utf-8 -*-
"""prereg.py — 工件内预注册期望（v0.3.0）。

双轨钉死（protocol.md §3）在这里落地：
  * **期望轨**：本文件内的阈值 / 判定基准 / 字段名，改动走对拍协议（版本号递增）。
  * **账本轨**：`KillLedger` 是运行期 append-only 记录，只被程序写入、被程序读取，不手抄。
  两者只在 `panel.audit()` 的断言处相遇，各自单一写者。

措辞纪律：「期望库」一词已收回 —— 工件内预注册期望 ≠ 运行账本，两个对象两种变更协议。

**本文件不复制 protocol.md 的四冻结字段值**。冻结口径由 `d_gate.load_frozen_fields()`
从 `01_SEALED_PROTOCOL/protocol.md` 机器解析，理由是整条线最硬的一条教训：
「哨兵自己必须是结构，不是字面量」。若把 `closed` / `business_day` 抄成常量，
守卫就退化成「必须与工件保持字面量同步」的定义性弱点。
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["PREREG", "Prereg"]

# 覆盖率初值来自蓝图修订 06（行动清单 04）：写死在冻结配置内，改动走对拍协议。
MIN_ASSET_COVERAGE = 0.5
COVERAGE_BASIS = "declared_window"     # 判定基准：资产声明活跃窗口，不用全局日历
REQUIRED_META_COLUMNS = ("asset_id", "listed_date", "delisted_date", "is_delisted")
REQUIRED_RETURNS_COLUMNS = ("asset_id", "bar_index", "pred_time", "eval_time", "ret")
REQUIRED_FILES = ("trading_calendar.csv", "asset_meta.csv",
                  "returns.csv", "env_manifest.json")
NONALIGNED = "error"                    # 非交易日对齐：默认响亮，不静默吞
DISPOSITION_DEFAULT = "记例外不改协议"   # 规则本身（非数据），不属 D1 回传字段
UNKNOWN = "UNKNOWN"                     # env_commit_hash 读不到时的唯一合法取值
# round-30（用户复核裁定）：退市嫌疑判据改为"相对日历末端的间隔 > k 个交易日"——
# 旧判据"末 bar = N-1 即嫌疑"把"并集日历里别的资产多交易日"误报成退市线索。
DELIST_SUSPECT_GAP_DAYS = 5


@dataclass(frozen=True)
class Prereg:
    min_asset_coverage: float = MIN_ASSET_COVERAGE
    coverage_basis: str = COVERAGE_BASIS
    nonaligned: str = NONALIGNED
    unknown_token: str = UNKNOWN
    required_meta_columns: tuple[str, ...] = REQUIRED_META_COLUMNS
    required_returns_columns: tuple[str, ...] = REQUIRED_RETURNS_COLUMNS
    required_files: tuple[str, ...] = REQUIRED_FILES
    disposition_default: str = DISPOSITION_DEFAULT
    delist_suspect_gap_days: int = DELIST_SUSPECT_GAP_DAYS
    note: str = (
        "预注册阈值 COVERAGE_BASIS='declared_window'：退市股提前终止、次新股中途上市"
        "都是合法短生命周期，用全局日历做分母会把它们误判为低覆盖；"
        "coverage_global 仍并列报出作诊断，不参与废弃判定。"
    )


PREREG = Prereg()
