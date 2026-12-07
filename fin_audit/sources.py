# -*- coding: utf-8 -*-
"""sources.py — 数据源注册表 + 整单 fail-over 轮换（round-22）。

**轮换语义（口径纪律的边界，round-11 实证）**：
- 一份契约**只能有一个来源**——"前复权"是数据商绑定的（腾讯 qfq ≠ 新浪 qfq，发散 13%），
  资产级混源会让资产间不可比；
- 轮换 = **整单切换**：优先源拥堵/失败时，整份契约换下一个源重抓，provenance 如实
  记录实际使用的源与口径——这就是"多 API 减拥堵"与口径纪律的兼容解；
- 失败清单全部入账（每个候选源的失败原因都要留痕，不静默）。
"""
from __future__ import annotations

from pathlib import Path

from . import fetch_sina, fetch_tencent
from .fetch_tencent import FetchError, _norm_code, _validate_window

__all__ = ["SOURCES", "resolve_source", "source_candidates"]

MAX_CODES = 8

SOURCES: dict[str, dict] = {
    "tencent": {"module": fetch_tencent, "calibers": ("qfq", "hfq", "raw"),
                "label": "腾讯 ifzq fqkline（三口径，qfq/hfq 建议主源）"},
    "sina": {"module": fetch_sina, "calibers": ("raw",),
             "label": "新浪 getKLineData（仅未复权；datalen≤1900 行，实测约 7.7 年）"},
}
# 第三源（round-23，可选依赖）：fetch_akshare 模块本身可导入（akshare 懒加载），
# 未安装 akshare 时该源会在 fetch_daily 处响亮报错——注册表如实保留条目。
from . import fetch_akshare as _fa                                        # noqa: E402
SOURCES["akshare"] = {"module": _fa, "calibers": ("qfq", "hfq", "raw"),
                      "label": "akshare 东财日线（可选依赖；行为随版本浮动，锁版本）"}


def source_candidates(source: str, adj: str) -> list[str]:
    """按用户指定与口径支持度给出候选源顺序。auto = 注册表顺序过滤口径。"""
    if source != "auto":
        if source not in SOURCES:
            raise FetchError(f"未知数据源 {source!r}；可选：auto / {sorted(SOURCES)}")
        if adj not in SOURCES[source]["calibers"]:
            raise FetchError(
                f"源 {source} 不支持口径 {adj}（支持的口径：{SOURCES[source]['calibers']}）"
                "——qfq/hfq 是数据商绑定的，请改用支持该口径的源")
        return [source]
    cands = [sid for sid, meta in SOURCES.items() if adj in meta["calibers"]]
    if not cands:
        raise FetchError(f"复权口径必须是 {sorted({c for m in SOURCES.values() for c in m['calibers']})} 之一，收到 {adj!r}")
    return cands


def resolve_source(codes: list[str], beg: str, end: str, adj: str,
                   out_dir: str | Path, *, source: str = "auto", eval_lag: int = 1,
                   fixture_note: str = "fetch 生成：生命周期信息未提供") -> dict:
    """整单 fail-over：按候选顺序尝试，全部失败则汇总错误（失败清单入账）。

    **用户输入错误在轮换前前置校验**（代码格式/重复/数量/窗口/口径）——输入错误不是
    源的错，fail-over 不该替它换源重试（round-22 CI 教训：dup 码竟 fail-over 到第三源
    还触发了真实网络请求）。
    """
    code6s = [_norm_code(c) for c in codes]
    if len(set(code6s)) != len(code6s):
        raise FetchError("存在重复代码")
    if not 1 <= len(code6s) <= MAX_CODES:
        raise FetchError(f"代码数量必须在 1..{MAX_CODES}")
    beg, end = _validate_window(beg, end)
    candidates = source_candidates(source, adj)
    errors: dict[str, str] = {}
    for sid in candidates:
        try:
            got = SOURCES[sid]["module"].build_fetch_contract(
                code6s, beg, end, adj, out_dir, eval_lag=eval_lag, fixture_note=fixture_note)
        except Exception as ex:
            errors[sid] = f"{type(ex).__name__}: {ex}"
            continue
        got["source_id"] = sid
        got["failover_errors"] = errors
        return got
    raise FetchError(f"所有候选源失败（整单切换，未做资产级混源）: {errors}")
