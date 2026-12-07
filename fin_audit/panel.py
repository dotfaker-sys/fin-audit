# -*- coding: utf-8 -*-
"""panel.py — v0.3.0 行动清单 04：多资产不等长面板（只读适配层）。

把 v0.2.0 的单轴 (pred, evl) 升级为按 asset_id 分组的**不等长面板**：

  * 退市股提前终止、次新股中途上市 → 每资产独立轴，各自计算覆盖率；
  * `coverage_window`（声明活跃窗口为分母）与 `coverage_global`（全局日历为分母）**并列报出**；
  * 判定只按预注册的 `COVERAGE_BASIS='declared_window'`：用全局分母会把合法短生命周期
    误判为低覆盖（构造性夹具 A002 专门钉这一点）；
  * 低于 `PREREG.min_asset_coverage` 的资产进入废弃视图，由运行期程序 **append-only**
    写入 `kill_ledger`，不手抄（补齐 S1 废弃条目对应的真实物理形态）；
  * 末观测早于日历末端却未标注退市 → 只发 `notice`，**不自动改元数据**。

硬边界
------
1. `01_SEALED_PROTOCOL/` 全部只读；封板件一个字节不改。
2. 本层只用**合成夹具**跑通结构，不代表 D 门已开。真实含退市股行情属行动清单 05，
   本环境免费 API 403、无机构数据权限 → BLOCKED。
3. 切分仍走 `splitter.purge_split()`（v0.2.0 适配层），不重写公式；
   `compare_with_sealed()` 只在**严格对齐轴**上逐元素对拍，不把相等推广为普遍等价。
"""
from __future__ import annotations

import importlib.util
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import splitter
from ._paths import artifact
from .prereg import PREREG

__all__ = ["SEALED_COMPARE_FIELDS", "AssetAxis", "KillLedger", "Notice", "Panel"]

SEALED_COMPARE_FIELDS = ("T", "test", "naive", "pairs", "obs", "bo", "ao",
                         "kf0", "kfE", "emb", "last_idx", "kf0_set", "kfE_set")


def _ts(v: Any) -> pd.Timestamp:
    return pd.Timestamp(v)


def _blank(v: Any) -> bool:
    return v is None or (isinstance(v, float) and np.isnan(v)) or (isinstance(v, str) and not v.strip())


# ------------------------------------------------------------------ append-only 账本
class KillLedger:
    """运行期 append-only：只被程序写入、被程序读取，不手抄。

    双轨钉死的账本轨。外部拿到的 rows() 是只读快照（tuple of copies），
    改它不会污染账本；重复 asset_id 直接抛错（响亮，不静默覆盖）。
    """

    def __init__(self, *, source: str, fixture: bool):
        self._rows: list[dict] = []
        self._ids: set[str] = set()
        self.source = source
        self.fixture = fixture

    def append(self, *, asset_id: str, status: str, reason: str, **extra) -> None:
        if asset_id in self._ids:
            raise ValueError(f"kill_ledger 重复 asset_id={asset_id!r}（append-only 不许覆盖）")
        row = dict(asset_id=asset_id, status=status, reason=reason,
                   source=self.source, fixture=self.fixture, **extra)
        self._rows.append(row)
        self._ids.add(asset_id)

    def rows(self) -> tuple[dict, ...]:
        return tuple(dict(r) for r in self._rows)

    def ids(self) -> tuple[str, ...]:
        return tuple(r["asset_id"] for r in self._rows)

    def __len__(self) -> int:
        return len(self._rows)


@dataclass(frozen=True)
class Notice:
    kind: str
    asset_id: str
    detail: str
    fixture: bool
    note: str = ("结构性告警，不是四冻结字段冲突，故不塞进 exception schema v2；"
                 "不自动修改输入元数据。")


@dataclass(frozen=True)
class AssetAxis:
    asset_id: str
    pred: tuple
    evl: tuple
    returns: tuple[float, ...]
    bar_index: tuple[int, ...]
    listed_date: str
    delisted_date: str
    is_delisted: bool
    expected_bars: int
    observed_bars: int
    coverage_window: float
    coverage_global: float
    status: str
    reason: str
    first_bar: int
    last_bar: int
    fixture: bool


_SEALED_D4 = None


def _sealed_d4():
    global _SEALED_D4
    if _SEALED_D4 is None:
        p = artifact("seal/d4_crosscheck.py")
        spec = importlib.util.spec_from_file_location("d4_crosscheck_sealed_panel", p)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _SEALED_D4 = m
    return _SEALED_D4


class Panel:
    """不等长多资产面板。"""

    def __init__(self, calendar, meta, returns, *, source: str, fixture: bool = True,
                 strict: bool = False):
        self.calendar = pd.DatetimeIndex(pd.to_datetime(list(calendar))).sort_values()
        if not self.calendar.is_monotonic_increasing or self.calendar.has_duplicates:
            raise ValueError("trading_calendar 必须严格递增且无重复（business_day 轴）")
        self.source = str(source)
        self.fixture = bool(fixture)
        self.kill_ledger = KillLedger(source=self.source, fixture=self.fixture)
        self.notices: list[Notice] = []
        self._strict = bool(strict)
        self.axes: tuple[AssetAxis, ...] = self._build(meta, returns, strict=self._strict)

    # ---------------------------------------------------------------- 构造
    @classmethod
    def from_frames(cls, calendar, meta: pd.DataFrame, returns: pd.DataFrame, *,
                    source: str, fixture: bool = True, strict: bool = False) -> Panel:
        return cls(calendar, meta, returns, source=source, fixture=fixture, strict=strict)

    @classmethod
    def from_dir(cls, directory, *, fixture: bool = True,
                 strict: bool = False) -> Panel:
        """离线数据契约目录 → Panel。

        strict（v1.1.0 D2-01 模式边界）：
        * True  —— 正式审计路径：重复 bar_index/NaN 收益/重复 pred_time/
                   未声明资产一律阻断（fail-closed）；
        * False —— 历史兼容路径：记 Notice 继续（默认；旧测试集回归通过，
                   未发现已覆盖行为变化——不证明所有未测试输入与 v1.0
                   相同），但不得用于正式 D 门验收——CLI 正式路径必须
                   显式传 True。
        """
        d = Path(directory)
        missing = [f for f in PREREG.required_files if not (d / f).is_file()]
        if missing:
            raise FileNotFoundError(f"离线数据契约缺文件: {missing}（目录 {d}）")
        cal = pd.read_csv(d / "trading_calendar.csv")["date"]
        meta = pd.read_csv(d / "asset_meta.csv", keep_default_na=False,
                           dtype={"asset_id": str})
        ret = pd.read_csv(d / "returns.csv", keep_default_na=False,
                          dtype={"asset_id": str})
        return cls(cal, meta, ret, source=str(d), fixture=fixture, strict=strict)

    def _build(self, meta: pd.DataFrame, returns: pd.DataFrame,
               *, strict: bool = False) -> tuple[AssetAxis, ...]:
        for c in PREREG.required_meta_columns:
            if c not in meta.columns:
                raise ValueError(f"asset_meta 缺必需列 {c!r}")
        for c in PREREG.required_returns_columns:
            if c not in returns.columns:
                raise ValueError(f"returns 缺必需列 {c!r}")

        cal_keys = np.asarray(self.calendar.astype("int64"), dtype=np.int64)
        n_cal = len(cal_keys)
        cfg = splitter.SplitConfig(nonaligned=PREREG.nonaligned)
        out: list[AssetAxis] = []
        # v1.1.0 A2：returns 中未声明资产的资产 id——strict 阻断，非 strict 记 Notice
        _declared = set(meta["asset_id"].astype(str))
        _extra = sorted(set(returns["asset_id"].astype(str)) - _declared)
        if _extra:
            _msg = f"returns 含未声明资产 {_extra[:5]}"
            if strict:
                raise ValueError(_msg + "（strict 模式阻断）")
            self.notices.append(Notice(
                "UNDECLARED_ASSET", ",".join(_extra[:3]), _msg, self.fixture))

        for _, m in meta.iterrows():
            aid = str(m["asset_id"])
            sub = returns[returns["asset_id"].astype(str) == aid].copy()
            if sub.empty:
                raise ValueError(f"asset_meta 中的 {aid!r} 在 returns 中无任何观测")
            sub["_pred"] = pd.to_datetime(sub["pred_time"])
            # v1.1.0 A2（外部审查 P0 核实属实）：strict 模式数据完整性 fail-closed
            # ——重复 bar_index、NaN/Inf 收益、重复 (asset_id, pred_time) 一律阻断。
            # 非 strict 保持原行为（Notice + 上界读数），契约向后兼容。
            if not sub["bar_index"].is_unique:
                msg = f"{aid}: bar_index 重复 {int(sub['bar_index'].duplicated().sum())} 条"
                if strict:
                    raise ValueError(msg + "（strict 模式阻断）")
                self.notices.append(Notice("DUPLICATE_BARS", aid, msg, self.fixture))
            _rv = pd.to_numeric(sub["ret"], errors="coerce").to_numpy(dtype=float)
            _nf = int((~np.isfinite(_rv)).sum())
            if _nf:
                msg = f"{aid}: 收益含 NaN/Inf {_nf} 条"
                if strict:
                    raise ValueError(msg + "（strict 模式阻断）")
                self.notices.append(Notice("NONFINITE_RET", aid, msg, self.fixture))
            if not sub["_pred"].is_unique:
                msg = f"{aid}: pred_time 重复（同一交易日多条记录）"
                if strict:
                    raise ValueError(msg + "（strict 模式阻断）")
                self.notices.append(Notice("DUPLICATE_PRED", aid, msg, self.fixture))
            sub = sub.sort_values(["_pred", "bar_index"], kind="stable")
            pred = tuple(sub["_pred"].tolist())
            evl = tuple(pd.to_datetime(sub["eval_time"]).tolist())
            # 宽松路径：非法 ret（'' / 非数值）已在上方记 NONFINITE_RET Notice，
            # 这里用 coerce 后的数值列构造（'' → NaN），不再二次崩溃；
            # strict 路径已在检查处阻断，走不到这。
            rets = tuple(float(x) for x in pd.to_numeric(sub["ret"], errors="coerce"))
            bars = tuple(int(x) for x in sub["bar_index"])

            # 把资产自己的 pred_time 对齐到全局交易日历（复用 splitter 的显式策略，零重复实现）
            idx = splitter.index_of_eval_times(self.calendar, pred, cfg)
            first_bar, last_bar = int(min(idx)), int(max(idx))

            listed = _ts(m["listed_date"]) if not _blank(m["listed_date"]) else self.calendar[0]
            delisted_raw = m["delisted_date"]
            delisted = "" if _blank(delisted_raw) else str(_ts(delisted_raw).date())
            end = _ts(delisted_raw) if not _blank(delisted_raw) else self.calendar[-1]
            start = max(listed, self.calendar[0])
            expected = int(((self.calendar >= start) & (self.calendar <= end)).sum())
            if expected <= 0:
                raise ValueError(f"{aid}: 声明窗口在交易日历内为空（listed={listed}, end={end}）")

            observed = len(sub)
            cov_window = observed / expected
            cov_global = observed / n_cal
            is_del = str(m["is_delisted"]).strip().lower() in ("1", "true", "yes")

            if cov_window > 1.0 + 1e-12:
                self.notices.append(Notice(
                    "EXCESS_BARS", aid,
                    f"observed={observed} > expected={expected}（声明活跃窗口），疑似元数据或重复行错误",
                    self.fixture))
            if (not is_del) and _blank(delisted_raw):
                gap_days = (n_cal - 1) - last_bar
                # round-30（用户复核裁定）：判据从"末 bar < 日历末端"改为
                # "落后日历末端 > k 个交易日"——并集日历下，别的资产多交易
                # 一天不再是退市线索（旧判据把 gap=1 全部误报）。
                if gap_days > PREREG.delist_suspect_gap_days:
                    self.notices.append(Notice(
                        "SUSPECTED_UNLABELED_DELISTING", aid,
                        f"is_delisted=0 且 delisted_date 为空，末观测 bar 落后日历末端 "
                        f"{gap_days} 个交易日（> 预注册阈值 "
                        f"{PREREG.delist_suspect_gap_days}）",
                        self.fixture))
            if delisted and not is_del:
                self.notices.append(Notice(
                    "INCONSISTENT_DELISTING_FLAG", aid,
                    f"delisted_date={delisted} 但 is_delisted=0", self.fixture))

            discarded = cov_window < PREREG.min_asset_coverage
            reason = (f"coverage_window={cov_window:.3f} < 预注册阈值 {PREREG.min_asset_coverage}"
                      if discarded else "coverage_window 达标")
            ax = AssetAxis(
                asset_id=aid, pred=pred, evl=evl, returns=rets, bar_index=bars,
                listed_date=str(listed.date()), delisted_date=delisted, is_delisted=is_del,
                expected_bars=expected, observed_bars=observed,
                coverage_window=cov_window, coverage_global=cov_global,
                status="discarded" if discarded else "active", reason=reason,
                first_bar=first_bar, last_bar=last_bar, fixture=self.fixture)
            if discarded:
                self.kill_ledger.append(
                    asset_id=aid, status="discarded", reason=reason,
                    coverage_window=round(cov_window, 6), coverage_global=round(cov_global, 6),
                    expected_bars=expected, observed_bars=observed,
                    coverage_basis=PREREG.coverage_basis)
            out.append(ax)
        return tuple(out)

    # ---------------------------------------------------------------- 视图
    def axis(self, asset_id: str) -> AssetAxis:
        for a in self.axes:
            if a.asset_id == asset_id:
                return a
        raise KeyError(asset_id)

    def active(self) -> tuple[AssetAxis, ...]:
        return tuple(a for a in self.axes if a.status == "active")

    def discarded(self) -> tuple[AssetAxis, ...]:
        return tuple(a for a in self.axes if a.status == "discarded")

    def coverage_table(self) -> pd.DataFrame:
        return pd.DataFrame([dict(
            asset_id=a.asset_id, listed=a.listed_date, delisted=a.delisted_date,
            is_delisted=a.is_delisted, expected=a.expected_bars, observed=a.observed_bars,
            coverage_window=round(a.coverage_window, 6),
            coverage_global=round(a.coverage_global, 6),
            status=a.status, fixture=a.fixture) for a in self.axes])

    # ---------------------------------------------------------------- 切分 / 对拍
    def audit_asset(self, asset_id: str, t0: int, t1: int, e: int, **kw) -> dict:
        """单资产切分：走 v0.2.0 适配层，不重写公式。"""
        a = self.axis(asset_id)
        return splitter.purge_split(a.pred, a.evl, t0, t1, e, **kw)

    def compare_with_sealed(self, asset_id: str, t0: int, t1: int, e: int) -> dict:
        """只在**严格对齐轴**（evl 精确落在 pred）上与封板件逐元素对拍。

        相等是「该夹具上的逐元素相等」，不是「公式已验真」；F 门一手原文销案仍按排期。
        """
        a = self.axis(asset_id)
        d4 = _sealed_d4()
        sealed = d4.purge_audit(list(a.pred), list(a.evl), t0, t1, e)
        ours = splitter.purge_split(a.pred, a.evl, t0, t1, e, return_pairs=True)
        diffs = {}
        for k in SEALED_COMPARE_FIELDS:
            x, y = sealed.get(k), ours.get(k)
            if isinstance(x, set):
                ok = set(x) == set(y)
            else:
                ok = x == y
            diffs[k] = bool(ok)
        return dict(all_equal=all(diffs.values()), fields=diffs,
                    note="逐元素相等只在该夹具成立；F 门公式保真度未开，不推广为普遍等价")
