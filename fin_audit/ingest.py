# -*- coding: utf-8 -*-
"""ingest.py — 采纳工程（round-13）：把用户自己的收益 CSV 转成离线审计契约。

目标：让"手里只有一份回测收益 CSV"的人在 10 分钟内得到第一份审计报告。

用法（CLI 已接线）::

    fin-audit ingest --returns your.csv --out my_contract [--eval-lag 1]
                     [--calendar cal.csv] [--asset-meta meta.csv]
    fin-audit verify --config my_contract/verify_config.json --out my_report

输入形态（自动识别，列名容忍常见别名）：
  * wide : ``date`` 列 + 每资产一列（``date,A,B,C``）——最常见回测导出；
  * long : ``asset_id, date, ret`` 三列（asset/symbol/ticker；date/日期/日期；
    ret/return/return/收益）。

语义（**显式声明，审计只裁内部一致性；数据语义由数据主人负责**）：
  * ``ret`` 视为 close-to-close 日收益；
  * ``pred_time`` = 行情日；``eval_time`` = 日历轴上滞后 ``eval_lag`` 个交易日的
    执行日（默认 next-bar=1；超出日历末端的尾部 bar 丢弃并在摘要中提示）；
  * 交易日历：优先 ``--calendar``（单 ``date`` 列，与契约一致）；否则用**行情日期
    并集**并在摘要里响亮提示推荐提供真实交易日历（非交易日对齐=error，不静默）；
  * 生命周期：优先 ``--asset-meta``；否则每资产 listed_date=首日、无退市、note
    标注"ingest 生成：生命周期信息未提供"（幸存者偏差声明自动降级
    HAND_PICKED_POOL_ONLY——不冒充点时成分）；
  * env_manifest：fixture=false、env_commit_hash=UNKNOWN（诚实——ingest 无法
    伪造环境指纹；strict 验收相应被阻塞，属预期行为）。

可行动报错（都带行级定位）：重复 (asset, date)、非数值 ret、NaN ret、
日期不在日历、空文件、缺列。
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

DATE_ALIASES = ("date", "日期", "trade_date", "bar_date")
ASSET_ALIASES = ("asset_id", "asset", "symbol", "ticker", "asset", "code")
RET_ALIASES = ("ret", "return", "returns", "收益", "ret")
DECLARED_FIELDS = {"eval_time.unit": "business_day", "interval": "closed",
                   "leak.count": "obs", "embargo.unit": "bar_index"}


class IngestError(ValueError):
    """ingest 输入不合法（带定位的可行动报错）。"""


def _pick(colnames, aliases, what: str, required: bool = True):
    for c in colnames:
        if str(c).strip().lower() in aliases:
            return c
    if required:
        raise IngestError(f"未找到 {what} 列（接受别名: {aliases}）；实际列: {list(colnames)}")
    return None


def load_returns(path: str | Path) -> pd.DataFrame:
    """读入并归一为长表 [asset_id, date(str), ret(float)]，附可行动校验。"""
    p = Path(path)
    if not p.is_file():
        raise IngestError(f"文件不存在: {p}")
    try:
        # asset_id 钉死字符串：A 股代码前导零（000002）被 pandas 吃成 2 是
        # round-30 用户复核实锤 bug——同一契约里 000002 与 000001 会撞车成 2/1。
        df = pd.read_csv(p, dtype={"asset_id": str})
    except UnicodeDecodeError as e:
        raise IngestError(f"CSV 编码无法读取（请存为 UTF-8）: {e}") from e
    except pd.errors.EmptyDataError as e:
        raise IngestError("CSV 为空") from e
    if df.empty:
        raise IngestError("CSV 为空")
    cols = list(df.columns)
    date_c = _pick(cols, DATE_ALIASES, "日期")
    asset_c = _pick(cols, ASSET_ALIASES, "资产 asset_id", required=False)
    if asset_c is not None:
        ret_c = _pick(cols, RET_ALIASES, "收益 ret")
        long_df = df[[asset_c, date_c, ret_c]].copy()
        long_df.columns = ["asset_id", "date", "ret"]
    else:                                   # wide：date + 每资产一列（每列即收益）
        val_cols = [c for c in cols if c != date_c]
        if not val_cols:
            raise IngestError("wide 形态需要至少一列资产收益")
        long_df = df.melt(id_vars=[date_c], value_vars=val_cols,
                          var_name="asset_id", value_name="ret")
        long_df = long_df.rename(columns={date_c: "date"})
    long_df["date"] = pd.to_datetime(long_df["date"], errors="coerce")
    bad_dates = long_df["date"].isna()
    if bad_dates.any():
        # round-30 用户复核：报错里不得漏出 numpy 类型名（np.int64(27) → 27）
        rows = [int(v) for v in (bad_dates.to_numpy().nonzero()[0] + 2)[:5]]
        raise IngestError(f"date 列存在无法解析的值（示例行 {rows}）")
    long_df["ret"] = pd.to_numeric(long_df["ret"], errors="coerce")
    nan_rows = long_df["ret"].isna().to_numpy().nonzero()[0] + 2
    if len(nan_rows):
        rows = [int(v) for v in nan_rows[:5]]
        raise IngestError(f"ret 存在 NaN/非数值共 {len(nan_rows)} 行（示例行 "
                          f"{rows}）——缺失请自行决定填法后重试，ingest 不代填")
    long_df["asset_id"] = long_df["asset_id"].astype(str).str.strip()
    long_df["date"] = long_df["date"].dt.strftime("%Y-%m-%d")
    dup = long_df[long_df.duplicated(["asset_id", "date"], keep=False)]
    if len(dup):
        # round-30 用户复核：计数改为"重复组数 + 涉及行数"（keep=False 会把
        # 每组的正常行也数进去，"共 4 行"吓人又不准确）
        n_groups = int(dup.groupby(["asset_id", "date"]).ngroups)
        ex = dup.head(3)[["asset_id", "date"]].to_dict(orient="records")
        raise IngestError(f"存在重复 (asset_id, date) 共 {n_groups} 组、涉及 {len(dup)} 行"
                          f"（示例 {ex}）——同一资产同一交易日只允许一条观测")
    if (long_df["asset_id"] == "").any():
        raise IngestError("asset_id 存在空值")
    out = long_df.sort_values(["asset_id", "date"]).reset_index(drop=True)
    # round-34：pandera 形式化第二道校验（手写可行动报错已在前；这里补形式化
    # 契约 + ±inf 拦截。行为零改动：校验不变换数据）。
    from .contracts import validate_returns_long
    validate_returns_long(out)
    return out


def build_contract(returns: pd.DataFrame, out_dir: str | Path, *,
                   eval_lag: int = 1, calendar_csv: str | Path | None = None,
                   asset_meta_csv: str | Path | None = None,
                   fixture_note: str = "ingest 生成：生命周期信息未提供",
                   prereg: dict | None = None) -> dict:
    """从长表收益构建契约四件套 + verify_config.json；返回摘要。

    prereg（round-33 预注册卡）：可选 dict，键：
      strategy_name: str     策略名称（进 env_manifest 与 report）
      n_naive: int           试验数（覆盖默认 4；进 verify_config → DSR 计算）
      benchmark: str         基准描述（进 env_manifest）
    """
    if eval_lag < 1:
        raise IngestError("--eval-lag 必须 >= 1（eval_time 必须晚于 pred_time）")
    prereg = prereg or {}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    # ---- 交易日历 ----
    calendar_source = "provided"
    if calendar_csv is not None:
        cal = [str(d)[:10] for d in pd.read_csv(calendar_csv)["date"]]
        cal = sorted(set(cal))
    else:
        cal = sorted(returns["date"].unique())
        calendar_source = "union_of_observed_dates"

    # ---- 日期必须落在日历上（行情 union 本身一定在内；提供日历时校验） ----
    if calendar_csv is not None:
        off = sorted(set(returns["date"]) - set(cal))
        if off:
            raise IngestError(f"{len(off)} 个行情日期不在交易日历中（示例 {off[:5]}）——"
                              "请核对日历文件或改用行情并集（不传 --calendar）")

    # ---- 最小规模（默认审计配置 t0=20,t1=30,e=2 可运行）：不够就响亮拒绝，不静默缩参数 ----
    # round-31（用户复核 bug1）：单资产会跑死在第 5 站（聚合 IQM/分层 CI 需要
    # ≥2 模型 × ≥3 期）——在预览阶段挡掉，把 AssertionError 翻译成人话。
    n_assets = int(returns["asset_id"].nunique())
    if n_assets < 2:
        raise IngestError(
            f"只有 {n_assets} 只资产——聚合站需要 ≥2 个模型 × ≥3 期才能算 "
            "IQM/分层 CI。请至少提供 2 只资产（或 2 个策略收益序列）")
    t_min = 30 + 2 + 1                    # t1 + e + 1（默认配置下的安全下界）
    if len(cal) < t_min:
        raise IngestError(
            f"数据不足以支撑默认审计配置：日历 {len(cal)} 日 < 需要 {t_min} 日"
            f"（t0=20, t1=30, e=2）——请提供更长时间窗的数据，或手工调整 "
            f"verify_config 的 t0/t1/e 与数据规模匹配（ingest 不静默缩审计参数）")
    sizes = returns.groupby("asset_id").size()
    short_assets = {a: int(n) for a, n in sizes.items() if n < t_min}
    if short_assets:
        raise IngestError(f"以下资产观测数不足（每资产需 ≥{t_min} 行）：{short_assets}"
                          "——请提供更长时间窗的数据（晚上市资产的缺失日不计入本计数）")

    # ---- 收益表（长契约形态）----
    pos = {d: i for i, d in enumerate(cal)}
    rows, dropped_tail = [], 0
    for aid, g in returns.groupby("asset_id", sort=True):
        for _, r in g.iterrows():
            i = pos.get(r["date"])
            if i is None:
                raise IngestError(f"内部错误: {r['date']} 不在日历")
            j = i + eval_lag
            if j >= len(cal):
                dropped_tail += 1
                continue                     # 尾部 bar 无执行日可评
            rows.append((aid, i, r["date"], cal[j], float(r["ret"])))
    ret_df = pd.DataFrame(rows, columns=["asset_id", "bar_index",
                                         "pred_time", "eval_time", "ret"])
    ret_df.to_csv(out / "returns.csv", index=False, lineterminator="\n")

    # ---- asset_meta ----
    if asset_meta_csv is not None:
        meta = pd.read_csv(asset_meta_csv, keep_default_na=False)
        meta.to_csv(out / "asset_meta.csv", index=False, lineterminator="\n")
        meta_source = "provided"
    else:
        first = returns.groupby("asset_id")["date"].min()
        meta = pd.DataFrame({
            "asset_id": sorted(returns["asset_id"].unique()),
            "listed_date": [first[a] for a in sorted(returns["asset_id"].unique())],
            "delisted_date": ["" for _ in sorted(returns["asset_id"].unique())],
            "is_delisted": [0] * len(first),
            "note": [fixture_note] * len(first)})
        meta.to_csv(out / "asset_meta.csv", index=False, lineterminator="\n")
        meta_source = "generated_no_lifecycle"

    # ---- calendar / manifest / config ----
    pd.DataFrame({"date": cal}).to_csv(out / "trading_calendar.csv",
                                       index=False, lineterminator="\n")
    manifest = {"fixture": False, "env_commit_hash": "UNKNOWN",
                "data_kind": "unverified_upload",
                "declared_fields": dict(DECLARED_FIELDS),
                "source_note": ("fin-audit ingest 生成：ret 视为 close-to-close 日收益；"
                                "pred_time=行情日，eval_time=滞后 eval_lag 个交易日；"
                                "env_commit_hash=UNKNOWN（ingest 无法伪造环境指纹）。"
                                f"日历来源={calendar_source}；生命周期来源={meta_source}。"
                                "data_kind=unverified_upload：裸上传数据未经来源核实，"
                                "真实性由使用者自证。")}
    (out / "env_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    cfg = {"data_dir": str(out.resolve()), "alpha": 0.05, "reps": 500, "seed": 20261204,
           "t0": 20, "t1": 30, "e": 2, "evalues": [100.0, 1.0, 1.0, 1.0],
           "pbo_s": 4, "n_naive": 4, "cscv_rows": 20}
    # round-33 预注册卡：用户填写的 n_naive 覆盖默认值；strategy_name/benchmark 进 manifest
    if prereg.get("n_naive"):
        try:
            cfg["n_naive"] = max(2, int(prereg["n_naive"]))
        except (TypeError, ValueError):
            pass
    manifest["prereg"] = {k: prereg[k] for k in ("strategy_name", "benchmark") if prereg.get(k)}
    if manifest["prereg"].get("strategy_name"):
        manifest["source_note"] += f" 策略={manifest['prereg']['strategy_name']}。"
    (out / "verify_config.json").write_text(
        json.dumps(cfg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    # round-34：pandera 数据质量报告工件（schema 级，进哈希账目，随复核包可复验）
    # 帧形态=存档契约长表（contract_long/1）：bar_index/pred_time/eval_time/ret
    from .contracts import write_quality_report
    write_quality_report(ret_df, out, source_frame="contract_long/1")

    # ---- 落地即校验：契约必须能被 Panel.from_dir 原样读回 ----
    from .panel import Panel
    panel = Panel.from_dir(out, fixture=False)
    summary = dict(
        assets=int(ret_df["asset_id"].nunique()), rows=len(ret_df),
        calendar_days=len(cal), eval_lag=eval_lag,
        dropped_tail_bars=dropped_tail, calendar_source=calendar_source,
        meta_source=meta_source, out_dir=str(out),
        coverage_note="覆盖率两口径见 verify 报告站 3；幸存者偏差声明资格="
                      f"{meta_source == 'provided' and bool((meta['is_delisted'] == 1).any())}",
        next_command=(f"fin-audit verify --config {out / 'verify_config.json'} "
                      f"--out <报告目录>"))
    _ = panel  # 读回成功即通过
    return summary


def data_health(returns: pd.DataFrame) -> dict:
    """数据健康体检（round-33）：涨跌停截断/停牌零收益/极值日/缺口。探针读数，非审计结论。

    列兼容：契约长表用 pred_time（web_runs 存档即此形态）；裸上传早期形态兼容 date。
    """
    date_col = "pred_time" if "pred_time" in returns.columns else (
        "date" if "date" in returns.columns else None)
    out = {"schema": "fin_audit_data_health/1", "per_asset": {}, "overall": {}}
    all_rets: list[float] = []
    for aid, g in returns.groupby("asset_id", sort=True):
        vals = g["ret"].astype(float).to_numpy()
        n = len(vals)
        zero_ct = int((vals == 0).sum())
        ext_pos = [i for i, v in enumerate(vals) if abs(v) > 0.10]
        gaps = 0
        if date_col is not None and n > 1:
            dates = pd.to_datetime(g[date_col].reset_index(drop=True))
            ddiff = dates.diff().dt.days.dropna()
            gaps = int((ddiff > 5).sum())          # >5 自然日（含周末+长假）
        same_run = int(sum(1 for a, b in zip(vals[:-1], vals[1:]) if a == b))
        out["per_asset"][str(aid)] = {
            "n_obs": n,
            "zero_return_ratio": round(zero_ct / n, 4) if n else 0,
            "extreme_gt_10pct": len(ext_pos),
            "extreme_dates": ([str(g[date_col].reset_index(drop=True).iloc[i])
                               for i in ext_pos[:5]] if date_col is not None else []),
            "calendar_gaps_gt_5d": gaps,
            "identical_consecutive": same_run,
            "min_ret": round(float(vals.min()), 6) if n else 0,
            "max_ret": round(float(vals.max()), 6) if n else 0,
        }
        all_rets.extend(float(v) for v in vals)
    n_all = len(all_rets)
    zero_all = sum(1 for x in all_rets if x == 0)
    extreme_all = sum(1 for x in all_rets if abs(x) > 0.10)
    out["overall"] = {
        "total_obs": n_all,
        "zero_return_pct": round(100 * zero_all / n_all, 2) if n_all else 0,
        "extreme_gt_10pct_count": extreme_all,
        "verdict": ("存在极值日或高比例零收益——DSR/PBO 读数可能被系统性压低，需在报告中声明"
                    if extreme_all > 0 or (n_all and zero_all / n_all > 0.05)
                    else "数据形态正常"),
    }
    return out
