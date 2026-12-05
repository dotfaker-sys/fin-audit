# -*- coding: utf-8 -*-
"""lifecycle.py — D2-00 冻结规则的最小实现：数据状态机 + 终止收益语义。

规则来源（逐字服从，实现不得引入规则）：
* D_GATE_V2_PREREG.md §2（状态判定优先级）/ §3（终止三分）/ §5（处理动作矩阵）
* delisting_semantics.md（停牌≠退市≠缺失；未知终止价值 → BLOCKED）
* D_GATE_V2_PREREG_SUPPLEMENT_v3_1.md（v3.1 增补：第四类终止语义
  `market_exit` —— 退市整理期市场价格可核验时按真实行情结算；
  前视禁令：窗口外转板价格禁入窗口内收益）

状态判定优先级（预注册 §2，先到先得）：
    PRE_LISTING > NORMAL > DELISTED_* > SUSPENDED > NO_QUOTE_LONGTERM
    > MISSING_UNRESOLVED

单调性纪律（横向性质测试 X2）：任何证据字段缺失只允许状态**不变或更保守**
（DELISTED_KNOWN → DELISTED_UNKNOWN；NORMAL → SUSPENDED/MISSING_*），
绝不允许反向升级——删证据不能让资产从 UNKNOWN 变 KNOWN。
"""
from __future__ import annotations

from typing import Any

# ---------------- 状态常量（预注册 §2，七个互斥状态） ----------------
PRE_LISTING = "PRE_LISTING"
NORMAL = "NORMAL"
SUSPENDED = "SUSPENDED"
DELISTED_KNOWN = "DELISTED_TERMINATION_KNOWN"
DELISTED_UNKNOWN = "DELISTED_TERMINATION_UNKNOWN"
MISSING_UNRESOLVED = "MISSING_UNRESOLVED"
NO_QUOTE_LONGTERM = "NO_QUOTE_LONGTERM"

STATES = (PRE_LISTING, NORMAL, DELISTED_KNOWN, DELISTED_UNKNOWN,
          SUSPENDED, NO_QUOTE_LONGTERM, MISSING_UNRESOLVED)

LONG_MISSING_STREAK = 20          # 预注册 §2：连续 ≥20 交易日无行情未退市

# ---------------- 处理动作（预注册 §5 矩阵，五种互斥动作） ----------------
ACT_NORMAL = "normal"                    # 正常收益
ACT_NOT_HELD = "not_held"                # 不持有/不可选入（PRE_LISTING）
ACT_FREEZE = "freeze_valuation"          # 估值冻结（收益 0 + 显式冻结记账）
ACT_SETTLE = "settle_termination"        # 终止收益一次性计入 + 份额清零
ACT_BLOCKED = "blocked"                  # 绩效读数阻断（UNKNOWN 终止价值）


def termination_semantics(termination: dict | None) -> dict:
    """终止证据 → 可识别性判定（预注册 §3 三分 + v3.1 增补 market_exit）。

    可识别的必要条件：kind ∈ {cash_recovery, forced_liquidation, market_exit}
    且 price 为可核验数值。任何字段缺失/为 None → unknown_termination。
    market_exit（v3.1 增补）：退市整理期市场价格可核验，按真实行情结算；
    kind 或 price 任一缺失 → 不可识别（信息缺失单调性，X2 继续覆盖）。
    """
    if not termination or not isinstance(termination, dict):
        return {"identifiable": False, "settlement_kind": "unknown_termination"}
    kind = termination.get("kind")
    price = termination.get("price")
    if kind not in ("cash_recovery", "forced_liquidation", "market_exit"):
        return {"identifiable": False, "settlement_kind": "unknown_termination"}
    if price is None or not isinstance(price, (int, float)) or price <= 0:
        return {"identifiable": False, "settlement_kind": "unknown_termination"}
    return {"identifiable": True, "settlement_kind": kind}


def classify_asset_day(date, *, listing_date=None, delist_date=None,
                       has_quote=False, quote_recovered_later=False,
                       missing_streak=0, termination=None) -> str:
    """单资产-单日状态判定（预注册 §2 优先级顺序，先到先得）。

    参数语义（只认事实字段，不猜）：
    * listing_date/delist_date：可核验的上市/退市日期（ISO 字符串或 None）
    * has_quote：当日是否有行情
    * quote_recovered_later：窗口内后续是否恢复报价（停牌的证据）
    * missing_streak：截至当日连续无行情天数
    * termination：终止结算证据 dict（见 termination_semantics）
    """
    d = pd_timestamp(date)
    lst = pd_timestamp(listing_date) if listing_date else None
    dl = pd_timestamp(delist_date) if delist_date else None

    # 1) 上市前（日期事实硬约束，最优先）
    if lst is not None and d < lst:
        return PRE_LISTING
    # 2) 当日有行情
    if has_quote:
        return NORMAL
    # 3) 退市（date >= delist_date；终止证据决定 KNOWN/UNKNOWN）
    if dl is not None and d >= dl:
        sem = termination_semantics(termination)
        return DELISTED_KNOWN if sem["identifiable"] else DELISTED_UNKNOWN
    # 4) 停牌（有恢复报价证据）
    if quote_recovered_later:
        return SUSPENDED
    # 5) 长期无报价未退市
    if missing_streak >= LONG_MISSING_STREAK:
        return NO_QUOTE_LONGTERM
    # 6) 其余缺失 → 状态待定，不猜
    return MISSING_UNRESOLVED


def treatment_action(state: str) -> str:
    """状态 → 处理动作（预注册 §5 矩阵，策略与基准共用同一映射）。"""
    if state == NORMAL:
        return ACT_NORMAL
    if state == PRE_LISTING:
        return ACT_NOT_HELD
    if state in (SUSPENDED, MISSING_UNRESOLVED, NO_QUOTE_LONGTERM):
        return ACT_FREEZE
    if state == DELISTED_KNOWN:
        return ACT_SETTLE
    if state == DELISTED_UNKNOWN:
        return ACT_BLOCKED
    raise ValueError(f"未知状态 {state!r}（状态机外值一律 fail-closed）")


def policy_signature(states) -> tuple[str, ...]:
    """状态序列 → 处理动作序列（策略与基准共用；口径一致 = 签名一致）。"""
    return tuple(treatment_action(s) for s in states)


def policies_consistent(sig_a, sig_b) -> bool:
    """策略/基准处理动作序列一致性检查（预注册 §4.4，T9 的判定函数）。"""
    return tuple(sig_a) == tuple(sig_b)


def survivorship_claim(*, point_in_time: bool, delisted_count: int,
                       delisting_evidence_verifiable: bool) -> dict:
    """幸存者偏差声明资格（预注册 §6.3，T8 的判定函数）。

    只有"点时成分构造 + 退市证据可核验"才允许声明消除幸存者偏差；
    手选池一律 HAND_PICKED_POOL_ONLY，禁止"已消除幸存者偏差"类措辞。
    """
    if not point_in_time:
        return {"allowed": False, "label": "HAND_PICKED_POOL_ONLY"}
    if not delisting_evidence_verifiable:
        return {"allowed": False, "label": "DELISING_EVIDENCE_UNVERIFIED"}
    if delisted_count < 1:
        return {"allowed": False, "label": "NO_DELISTED_ASSET_IN_UNIVERSE"}
    return {"allowed": True, "label": "CLAIMABLE_WITH_EVIDENCE"}


def pd_timestamp(v):
    import pandas as pd
    return pd.Timestamp(v)
