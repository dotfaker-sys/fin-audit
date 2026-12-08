# -*- coding: utf-8 -*-
"""cli.py — v1.0.0 行动清单 07：`fin-audit verify` 一键验收流水线。

串行五站（全部只裁**内部一致性**）：

    D 门数据契约校验 → D4 封板件/变异自检 → 面板与切分对拍
      → 统计读数（描述性 / 决策双通道隔离） → rliable 多种子聚合
      → 带 SHA-256 账目的确定性审计报告

## 先于运行声明的边界

* **一键跑通 ≠ 验收完成**。报告 `gates` 段把 F / D / D1 硬钉在
  NOT_OPEN / BLOCKED / PENDING；CLI 不因工具链完工就把它们改成 OPEN。
* 端到端样例只用**合成夹具**（`03_EXPERIMENTS/panel_fixture`），
  provenance 明确标 `fixture=True`，不作真实金融结论。
* 不宣称不可篡改。SHA-256 账目只提供**可独立复算的篡改检测**；
  非伪造性由第四站复跑承担（protocol.md 注5补2）。
* 报告不含 wall-clock，RNG 全种子化；同环境同输入 → `report.json` 逐字节一致。

退出码：0 = 内部一致性流水线跑通；2 = config/契约结构错误；3 = 哈希自检有偏差。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import warnings
from pathlib import Path

import numpy as np

from . import aggregate as ag
from . import d_gate as dg
from . import ebh
from . import metrics as mt
from . import panel as pn
from . import report as rp
from ._paths import repo_root
from .guards import run_batteries, run_sealed, sealed_hashes_unchanged

__all__ = ["main", "run_verify"]

STAGE_ORDER = ("d_gate", "d4_sealed", "panel_split", "statistics", "aggregation")


def _resolve_data_dir(raw: str, config_path: str | Path | None = None) -> Path:
    """解析 data_dir；round-18 新增 **config-dir 相对优先**：
    归档配置（web_runs/<exec>/config.json，data_dir="data"）以**配置文件所在目录**
    为基准解析——同一份归档配置可离线复跑。历史解析顺序（绝对 → 包根 → cwd）
    全部保留，既有配置行为不变。"""
    p = Path(raw)
    if p.is_absolute():
        cands = [p]
    else:
        cands = []
        if config_path is not None:
            cands.append(Path(config_path).resolve().parent / p)
        cands += [repo_root() / p, Path.cwd() / p]
    for c in cands:
        if c.is_dir():
            return c.resolve()
    raise FileNotFoundError(
        f"data_dir 未找到: {raw!r}（试过 {[str(c) for c in cands]}）；"
        "可写绝对路径，或写相对包根的路径")


def _load_config(path: str | Path) -> tuple[dict, bytes]:
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"config 不存在: {p}")
    raw = p.read_bytes()
    cfg = json.loads(raw.decode("utf-8"))
    if not isinstance(cfg, dict):
        raise ValueError("config 顶层必须是 JSON 对象")
    for k in ("data_dir",):
        if k not in cfg:
            raise ValueError(f"config 缺必需字段 {k!r}")
    return cfg, raw


def _matrix_from_contract(data_dir: Path, *, strict: bool = False) -> tuple[np.ndarray, list[str], dict]:
    """从离线契约构造贯通夹具矩阵；截断口径显式写进报告，不静默。"""
    # round-30（用户复核）：fixture 旗标从 env_manifest 读取（此前硬编码 True，
    # 导致真实抓取的 coverage[].fixture 恒 true 与顶层 provenance 打架）。
    man_path = data_dir / "env_manifest.json"
    manifest_fixture = True
    if man_path.is_file():
        manifest_fixture = bool(json.loads(
            man_path.read_text(encoding="utf-8")).get("fixture", False))
    p = pn.Panel.from_dir(data_dir, fixture=manifest_fixture, strict=strict)
    active = list(p.active())
    cols, ids = [], []
    for a in active:
        cols.append(np.asarray(a.returns, dtype=float))
        ids.append(a.asset_id)
    m = min(len(c) for c in cols)
    R = np.stack([c[:m] for c in cols])       # (n_active, m)
    info = dict(
        n_active=len(active), common_bars=m,
        policy="每个 active 资产按自身起点取前 m 根，截到共同最短长度；"
               "仅用于贯通统计接口，不等长部分不补零、不插值、不外推",
        asset_ids=ids,
        discarded=list(p.kill_ledger.ids()),
    )
    return R, ids, info


def _stage(name: str, status: str, summary: str, **extra) -> dict:
    return dict(name=name, status=status, summary=summary, **extra)


def run_verify(config_path: str | Path, out_dir: str | Path,
               *, strict: bool = False, progress=None) -> dict:
    """执行完整流水线，返回报告 dict 并落盘 report.json / report.md。

    progress（round-18 Job Center）：可选回调 ``progress(stage_name, status)``，
    每站落账前调用一次（含 SKIP 站）——Web 任务中心据此展示实时进度；
    默认 None 时行为与历史版本一致（不改变报告内容）。

    strict（v1.1.0 D2-01 模式边界，用户裁定）：
    * True  —— 正式审计路径：契约冲突不静默吞（ProtocolContractError 的
               完整例外清单仍进报告）；Panel 构造走 strict=True，
               数据完整性违规直接阻断（ValueError → main 返回 rc=2）；
               strict_mode 写入站 1 note，可观察、可测试。
    * False —— 历史兼容路径：旧测试集回归通过，未发现已覆盖行为变化
               （封板契约兼容）。注意：这证明的是"旧测试覆盖到的行为无回归"，
               不证明所有未测试输入/边界行为与 v1.0 逐字节相同；
               且此路径不得用于正式 D 门验收。
    """
    cfg, cfg_raw = _load_config(config_path)
    data_dir = _resolve_data_dir(str(cfg["data_dir"]), config_path=config_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    _emit = (lambda name, status: progress(name, status)) if progress else (lambda *a: None)

    alpha = float(cfg.get("alpha", 0.05))
    reps = int(cfg.get("reps", 500))
    seed = int(cfg.get("seed", 20261204))
    S = int(cfg.get("pbo_s", 4))
    n_naive = int(cfg.get("n_naive", 4))
    cscv_rows = int(cfg.get("cscv_rows", 20))
    t0, t1, e = (int(cfg.get("t0", 20)), int(cfg.get("t1", 30)), int(cfg.get("e", 2)))
    evalues = list(cfg.get("evalues", [100.0, 1.0, 1.0, 1.0]))

    stages: list[dict] = []

    # ---------------- 站 1：D 门数据契约 ----------------
    contract_blocked = False
    if strict:
        try:
            cr = dg.validate_protocol_contract(data_dir, strict=True)
        except dg.ProtocolContractError as ex:
            cr = ex.report          # 完整例外清单仍进报告，不静默吞
            contract_blocked = True
    else:
        cr = dg.validate_protocol_contract(data_dir, strict=False)
    _emit("d_gate", "RUNNING")
    stages.append(_stage(
        "d_gate", "PASS" if cr.ok else "EXCEPTION",
        f"冻结字段机器解析 {len(cr.frozen_fields)} 项；例外 {len(cr.exceptions)}；"
        f"结构性 notice {len(cr.notices)}；fixture={cr.fixture}"
        f"；strict_mode={strict}" + ("；正式审计路径契约阻断" if contract_blocked else ""),
        strict_mode=strict,
        frozen_fields=cr.frozen_fields,
        exceptions=[x.as_schema() for x in cr.exceptions],
        notices=[dict(kind=n.kind, blocking=n.blocking, detail=n.detail)
                 for n in cr.notices],
        note=cr.note))

    # ---------------- 站 2：D4 封板件 / 变异自检 ----------------
    procs = run_batteries()
    smoke = run_sealed("smoke/eval_smoke_v11.py")
    ok_seal, seal_bad = sealed_hashes_unchanged()
    battery_ok = all(x.returncode == 0 for _, x in procs)
    smoke_ok = smoke.returncode == 0 and "ALL GREEN" in smoke.stdout
    _emit("d4_sealed", "RUNNING")
    stages.append(_stage(
        "d4_sealed", "PASS" if (battery_ok and smoke_ok and ok_seal) else "EXCEPTION",
        f"门禁/两代电池 rc={[x.returncode for _, x in procs]}；"
        f"冒烟 ALL GREEN={smoke_ok}；封板件 17 个 .py 字节不变={ok_seal}",
        details=dict(batteries={n: x.returncode for n, x in procs},
                     smoke_rc=smoke.returncode,
                     sealed_unchanged=ok_seal, sealed_diffs=seal_bad),
        note="封板件一律 cwd=其目录的独立子进程调用，绝不原地 import"))

    # ---------------- 站 3：面板与切分 ----------------
    # strict 模式下数据完整性违规（重复 bar_index/NaN 收益/重复 pred_time/
    # 未声明资产）→ 阻断进报告：站 3 EXCEPTION（失败原因可观察）+ 后续
    # 统计/聚合站 SKIP + verdict 覆盖为阻断声明 + --strict 下 rc=4（A7）。
    # 不产出任何统计读数、不静默降级（用户裁定 D2-01 补充审查）。
    # round-31（用户复核 bug2）：panel fixture 旗标改从 env_manifest 读取——
    # 站 3/站 4 的 from_dir 此前硬编码 True，coverage[].fixture 与顶层打架。
    _panel_fixture = True
    _man3 = data_dir / "env_manifest.json"
    if _man3.is_file():
        _panel_fixture = bool(json.loads(_man3.read_text(encoding="utf-8")).get("fixture", False))
    pan, strict_blocked = None, None
    if strict:
        try:
            pan = pn.Panel.from_dir(data_dir, fixture=_panel_fixture, strict=True)
        except (ValueError, FileNotFoundError) as ex:
            strict_blocked = dict(error=str(ex), kind=type(ex).__name__)
    else:
        pan = pn.Panel.from_dir(data_dir, fixture=_panel_fixture, strict=False)
    if strict_blocked is not None:
        _emit("panel_split", "RUNNING")
        stages.append(_stage(
            "panel_split", "EXCEPTION",
            f"strict 正式审计路径数据完整性阻断: {strict_blocked['error']}",
            strict_mode=True, error=strict_blocked["error"],
            error_kind=strict_blocked["kind"],
            note="strict fail-closed：数据完整性违规阻断，后续站不产出任何读数；"
                 "本报告不是成功验收"))
        _emit("statistics", "RUNNING")
        stages.append(_stage("statistics", "SKIP", "前置站阻断，未执行"))
        _emit("aggregation", "RUNNING")
        stages.append(_stage("aggregation", "SKIP", "前置站阻断，未执行"))
    else:
        cov = pan.coverage_table()
        cmp_id = str(cov.iloc[0]["asset_id"]) if len(cov) else ""
        cmp = pan.compare_with_sealed(cmp_id, t0, t1, e) if cmp_id else {}
        split = pan.audit_asset(cmp_id, t0, t1, e) if cmp_id else {}
        _emit("panel_split", "RUNNING")
        stages.append(_stage(
            "panel_split", "PASS" if cmp.get("all_equal") else "EXCEPTION",
            f"资产 {len(cov)} 个；废弃 {len(pan.discarded())}；"
            f"{cmp_id} 与封板件 13 字段逐元素相等={cmp.get('all_equal')}",
            coverage=cov.to_dict(orient="records"),
            discarded=list(pan.kill_ledger.ids()),
            ledger_rows=list(pan.kill_ledger.rows()),
            sealed_comparison=cmp,
            split=dict(T=split.get("T"), kf0=len(split.get("kf0", [])),
                       kfE=len(split.get("kfE", [])), emb=split.get("emb"),
                       interval=split.get("interval"),
                       embargo_anchor=split.get("embargo_anchor")),
            note="相等只在该严格对齐夹具成立，不推广为公式验真"))

    if strict_blocked is None:
        # ---------------- 站 4：统计读数（双通道物理隔离） ----------------
        R, ids, minfo = _matrix_from_contract(data_dir, strict=strict)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            dsr = mt.dsr_report(R, n_naive=n_naive, cscv_rows=cscv_rows)
            spa = mt.spa_report(R, reps=200, seed=np.random.default_rng([seed, 200]))
            pbo = mt.pbo_report(R, S=S)
        third_party_warnings = sorted({f"{w.category.__name__}: {w.message}" for w in caught})

        eb = ebh.ebh_reject(evalues, alpha=alpha)
        channels = ebh.separate_channels(
            dict(psr=dsr.psr, dsr_p_value=dsr.dsr_p_value,
                 n_naive=dsr.n_naive, n_effective=dsr.n_effective,
                 cscv_rows=dsr.cscv_rows,
                 spa_lower=spa.lower, spa_consistent=spa.consistent, spa_upper=spa.upper,
                 pbo=pbo.pbo, pbo_sealed=pbo.sealed_pbo,
                 pbo_remainder=pbo.remainder,
                 ddof_consistent=mt.ddof_declaration().consistent),
            eb)
        _emit("statistics", "RUNNING")
        stages.append(_stage(
            "statistics", "PASS",
            f"描述性通道 {len(channels.descriptive)} 字段；决策通道 k*={eb.k_star} "
            f"（阈值 {eb.threshold}）；两通道物理隔离",
            channels=dict(descriptive=channels.descriptive, decision=channels.decision),
            matrix_info=minfo,
            third_party_warnings=third_party_warnings,
            note="全部读数来自合成夹具；F1–F6 逐符号销案仍按排期，不作公式保真度证据"))

        # ---------------- 站 5：rliable 多种子聚合 ----------------
        score_dict = {"contract_assets": R.T}     # (num_runs=T, num_tasks=n_assets)
        agg = ag.aggregate_scores(score_dict, reps=reps, seed=seed)
        _emit("aggregation", "RUNNING")
        stages.append(_stage(
            "aggregation", "PASS",
            f"IQM={ {k: round(v, 6) for k, v in agg.point.items()} }；"
            f"分层 CI + Performance Profile（tau {len(agg.profile_tau)} 点）",
            report=agg.as_dict(),
            note=agg.note + " 聚合输入为离线契约收益矩阵转置，仅用于贯通 rliable 接口，"
                            "不解读为策略表现。"))

    # ---------------- 哈希账目与自检 ----------------
    hashes = dict(inputs=rp.input_hashes(data_dir, config_path),
                  artifacts=rp.artifact_hashes())
    check = rp.verify_hashes(hashes, data_dir=data_dir, config_path=config_path)

    man = json.loads((data_dir / "env_manifest.json").read_text(encoding="utf-8"))
    env_hash = man.get("env_commit_hash") or dg.PREREG.unknown_token
    if not isinstance(env_hash, str) or not env_hash.strip():
        env_hash = dg.PREREG.unknown_token

    # v1.1.0 D2-03：数据种类标注从 env_manifest 的 fixture 标志分流，不再硬编码
    # ——真实数据契约跑本流水线时不得被标成 synthetic_fixture（误导性标注即
    # 静默降级）。fixture=True 路径保持 v1.0 原文不变（回归纪律）。
    _is_fixture = bool(man.get("fixture", False))
    # round-30（用户复核）：data_kind 优先取 env_manifest 的显式标注
    # （synthetic_fixture / unverified_upload / vendor_snapshot）——由数据来源决定，
    # 不再由"fixture=False → 一律 real_data_snapshot"错标；缺省回退 v1.0 分流。
    _dk = man.get("data_kind")
    if _dk not in ("synthetic_fixture", "unverified_upload", "vendor_snapshot"):
        _dk = "synthetic_fixture" if _is_fixture else "real_data_snapshot"
    provenance = dict(
        data_kind=_dk, fixture=bool(_is_fixture),
        data_dir_logical=str(cfg["data_dir"]),
        source=str(man.get("source_note") or cfg["data_dir"]),
        provenance_ref=man.get("provenance_ref") or "UNKNOWN",
        env_commit_hash_is_fixture_marker=bool(
            man.get("env_commit_hash", "").startswith("FIXTURE_ONLY")),
        note=("数据分层标注（round-30）：synthetic_fixture=内置样例；unverified_upload="
              "裸上传（真实性由使用者自证）；vendor_snapshot=在线抓取（出生证随契约归档，"
              "若已进哈希账目则 keys=inputs/fetch_provenance.json）。数据来源状态以 "
              "provenance_ref 指向文件为准（D2-01 台账）。本流水线只裁内部一致性："
              "符合性（数据对现实）归 D 门行动清单 05/D1，仍 BLOCKED，"
              "不因真实数据跑通而销案。"),
    )
    material = cfg_raw + b"".join(h.encode() for h in sorted(hashes["inputs"].values()))
    run_id = hashlib.sha256(material).hexdigest()[:16]
    rep = rp.build_report(
        data_dir=data_dir, config_path=config_path, config=cfg, stages=stages,
        hashes=hashes, hash_check=check, run_id=run_id, provenance=provenance,
        env_commit_hash=env_hash)
    if strict_blocked is not None:
        # verdict 覆盖：阻断报告不得使用常量 VERDICT（"流水线跑通"）——
        # 失败报告必须自证不是成功验收（用户裁定 D2-01 补充审查）。
        rep["verdict"] = ("strict 正式审计路径阻断（数据完整性违规）——"
                          "本报告不是成功验收；失败原因见 panel_split 阶段")

    (out / "report.json").write_text(rp.render_json(rep), encoding="utf-8")
    (out / "report.md").write_text(rp.render_markdown(rep), encoding="utf-8")
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="fin-audit",
        description="金融回测统计有效性评估工具 — 一键验收（只裁内部一致性）",
        epilog=("边界：CLI 跑通 ≠ 公式保真度或真实金融有效性；"
                "F 门需一手文献、D 门需含退市股真实行情、D1 六项待回传。"
                "不宣称防篡改保证 / 不可伪造，SHA-256 只提供可独立复算的篡改检测。"))
    sub = ap.add_subparsers(dest="command", required=True)
    v = sub.add_parser("verify", help="串行跑完五站并产出审计报告")
    v.add_argument("--config", required=True, help="预注册配置 JSON（必填）")
    v.add_argument("--out", default=str(Path.cwd() / "fin_audit_report"),
                   help="报告输出目录（默认 ./fin_audit_report）")
    v.add_argument("--strict", action="store_true",
                   help="v1.1.0: 正式审计模式——A7 EXCEPTION 阶段返回退出码 4；"
                        "D2-01 起 Panel/契约走 strict=True（数据完整性违规阻断，"
                        "strict_mode 可观察）。默认行为不变（历史兼容，"
                        "但不得用于正式 D 门验收）")
    g = sub.add_parser("ingest", help="把你的收益 CSV 转成离线审计契约（四件套+配置）")
    g.add_argument("--returns", required=True,
                   help="收益 CSV（wide: date+资产列 / long: asset,date,ret）")
    g.add_argument("--out", required=True, help="契约输出目录")
    g.add_argument("--eval-lag", type=int, default=1,
                   help="eval_time 滞后的交易日数（默认 1=next-bar）")
    g.add_argument("--calendar", default=None,
                   help="交易日历 CSV（单 date 列；缺省用行情并集并提示）")
    g.add_argument("--asset-meta", default=None,
                   help="asset_meta CSV（缺省生成无生命周期占位）")
    s = sub.add_parser("serve", help="启动本地 Web 工作台（可选依赖 [web]）")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8300)
    pl = sub.add_parser("pipeline", help="S1→S5 大规模管线：池→限速抓取→回放清洗→分桶契约→批量审计→聚合读数")
    pl.add_argument("--pool", required=True, help="池文件 JSON（schema=fin_audit_pool/1，含 rules_note）")
    pl.add_argument("--out", required=True, help="管线输出目录")
    pl.add_argument("--source", default="auto", help="数据源 auto/tencent/sina/akshare（整单 fail-over，不混池）")
    pl.add_argument("--qps", type=float, default=2.0, help="每源请求速率上限（礼貌抓取，默认 2）")
    pl.add_argument("--bucket-size", type=int, default=8, help="每桶资产数上限（默认 8）")
    pl.add_argument("--eval-lag", type=int, default=1, help="eval_time 滞后交易日数（默认 1）")
    pl.add_argument("--strict", action="store_true", help="正式审计模式（数据完整性违规 rc=4）")
    tj = sub.add_parser("traj2ret", help="轨迹契约 → 策略日收益 CSV（生成层→审计层的入口）")
    tj.add_argument("--trajectory", required=True, help="轨迹契约 CSV（D2-03.1 13 列 schema）")
    tj.add_argument("--out", required=True, help="收益 CSV 输出路径（long: asset,date,ret）")
    gd = sub.add_parser("grid", help="策略候选网格：spec → 全枚举候选（预注册预算；PBO 的 trials 宇宙）")
    gd.add_argument("--spec", required=True, help="候选 spec JSON（schema=fin_audit_grid/1）")
    gd.add_argument("--out", required=True, help="候选 JSON 输出路径")
    pb = sub.add_parser("probes", help="探针套件：执行滞后（未来函数）/成本敏感性/区间切片（探针读数，非审计结论）")
    pb.add_argument("--trajectory", required=True, help="轨迹契约 CSV（round-24 schema）")
    pb.add_argument("--bps", type=float, default=10.0, help="成本敏感性费率（每边 bps，默认 10）")
    st = sub.add_parser("stress", help="压力场景矩阵：场景变体 → 分契约 → 批量五站（展示层读数）")
    st.add_argument("--returns", required=True, help="收益 CSV（long: asset,date,ret）")
    st.add_argument("--out", required=True, help="压力输出目录")
    st.add_argument("--strict", action="store_true", help="正式审计模式")
    er = sub.add_parser("experiment-report", help="实验级报告：汇编 pipeline/probes/stress 已有产物")
    er.add_argument("--dir", required=True, help="实验目录（含各产物 JSON）")
    er.add_argument("--title", default="QuantAudit 实验")
    # round-34：MLflow 实验追踪（可选依赖，懒加载；导出与 UI 默认都指 ./mlruns）
    me = sub.add_parser("mlflow-export", help="执行记录 → MLflow run（可选依赖 mlflow）")
    me.add_argument("--run", required=True, help="执行记录目录（含 report.json/meta.json/config.json）")
    me.add_argument("--tracking-uri", default=None, help="MLflow tracking URI（默认 ./mlruns）")
    me.add_argument("--experiment", default="fin-audit", help="实验名（默认 fin-audit）")
    mu = sub.add_parser("mlflow-ui", help="启动 MLflow 实验 UI（可选依赖 mlflow）")
    mu.add_argument("--backend-store-uri", default=None,
                    help="后端存储目录（默认 ./mlruns——与 mlflow-export 默认一致）")
    mu.add_argument("--host", default="127.0.0.1")
    mu.add_argument("--port", type=int, default=8500)
    args = ap.parse_args(argv)

    if args.command == "serve":
        try:
            import uvicorn
        except ImportError:
            print("fin-audit serve: 需要 web 可选依赖 —— pip install -e '.[web]'",
                  file=sys.stderr)
            return 2
        import socket
        from .web import create_app
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sk:
            sk.bind((args.host, args.port))
        uvicorn.run(create_app(), host=args.host, port=args.port, log_level="info")
        return 0

    if args.command == "mlflow-export":
        # round-34：执行记录 → MLflow run。mlflow 为可选依赖（懒加载，如实报错）。
        try:
            from .mlflow_export import export_run_to_mlflow
        except ImportError:
            pass
        try:
            run_id = export_run_to_mlflow(args.run, tracking_uri=args.tracking_uri,
                                          experiment_name=args.experiment)
        except Exception as ex:
            print(f"fin-audit mlflow-export: {ex}", file=sys.stderr)
            return 2
        print(f"fin-audit mlflow-export: run_id={run_id} "
              f"(tracking={args.tracking_uri or './mlruns'}，experiment={args.experiment})")
        print("  门状态只作标签记录（gate_F/D/D1），MLflow 层不可改写审计结论")
        print(f"  查看: fin-audit mlflow-ui 或 mlflow ui --backend-store-uri "
              f"{args.tracking_uri or './mlruns'}")
        return 0

    if args.command == "mlflow-ui":
        try:
            import os
            # 同 mlflow_export：文件后端显式 opt-in（可移植目录证据模型）+ 静音提示
            os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")
            os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
            import mlflow                                    # 可选依赖，懒加载
        except ImportError:
            print("fin-audit mlflow-ui: 需要 mlflow —— pip install mlflow "
                  "（可选依赖，不进锁定环境核心）", file=sys.stderr)
            return 2
        uri = args.backend_store_uri or "./mlruns"
        print(f"fin-audit mlflow-ui: http://{args.host}:{args.port} （后端 {uri}）")
        print("  该 UI 只读已导出的参数/读数/标签；审计权威仍在 fin-audit 报告与哈希账目")
        try:
            import subprocess
            rc = subprocess.call([sys.executable, "-m", "mlflow", "ui",
                                  "--backend-store-uri", uri,
                                  "--host", args.host, "--port", str(args.port)])
        except FileNotFoundError as ex:
            print(f"fin-audit mlflow-ui: 启动失败 {ex}", file=sys.stderr)
            return 2
        return rc

    if args.command == "traj2ret":
        from .trajectory import TrajectoryError, load_trajectory, save_trajectory, trajectory_to_returns
        try:
            traj = load_trajectory(args.trajectory)
            rets = trajectory_to_returns(traj)
        except TrajectoryError as ex:
            print(f"fin-audit traj2ret: {ex}", file=sys.stderr)
            return 2
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        rets.to_csv(out, index=False, lineterminator="\n")
        print(f"fin-audit traj2ret: 资产 {rets['asset_id'].nunique()}，收益 {len(rets)} 行 → {out}")
        print("  注意: 收益=策略层日资金收益口径（daily_pnl/前一日持仓市值）；审计由 verify 五站完成")
        return 0

    if args.command == "grid":
        from .grid import GridError, generate_candidates
        try:
            cands, meta = generate_candidates(args.spec)
        except GridError as ex:
            print(f"fin-audit grid: {ex}", file=sys.stderr)
            return 2
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"candidates": cands, **meta}, ensure_ascii=False,
                                  indent=1) + "\n", encoding="utf-8")
        print(f"fin-audit grid: {meta['n_candidates']} 个候选（sampler={meta['sampler']}，"
              f"spec 哈希 {meta['spec_sha256'][:12]}…）→ {out}")
        print("  生成层只产候选；评估 = 五站 + PBO 在全部候选上计算")
        return 0

    if args.command == "probes":
        from .probes import run_probes
        try:
            rep = run_probes(args.trajectory, bps=args.bps)
        except Exception as ex:                             # noqa: BLE001 - CLI 入口如实转述
            print(f"fin-audit probes: {type(ex).__name__}: {ex}", file=sys.stderr)
            return 2
        for p_ in rep["probes"]:
            print(f"  探针[{p_['probe']}]: {p_['verdict']}")
        print(f"  探针报告: {Path(args.trajectory).with_name(Path(args.trajectory).stem + '_probes.json')}")
        return 0

    if args.command == "stress":
        from .stress import run_stress
        try:
            rep = run_stress(args.returns, args.out, strict=args.strict)
        except Exception as ex:                             # noqa: BLE001 - CLI 入口如实转述
            print(f"fin-audit stress: {type(ex).__name__}: {ex}", file=sys.stderr)
            return 2
        ok = sum(1 for r in rep["results"] if r.get("rc") == 0)
        print(f"fin-audit stress: 场景 {ok}/{len(rep['results'])} 完成五站；"
              f"展示 SR: {rep['sr_display']}")
        print(f"  压力报告: {Path(args.out) / 'stress_report.json'}")
        return 0

    if args.command == "experiment-report":
        from .experiment_report import build_experiment_report
        try:
            build_experiment_report(args.dir, title=args.title)
        except Exception as ex:                             # noqa: BLE001 - CLI 入口如实转述
            print(f"fin-audit experiment-report: {type(ex).__name__}: {ex}", file=sys.stderr)
            return 2
        print(f"  实验报告: {Path(args.dir) / 'experiment_report.md'}")
        return 0

    if args.command == "pipeline":
        from .pipeline import run_pipeline
        from .pools import load_pool
        try:
            load_pool(args.pool)                    # 先校验池（fail-closed 提前到入口）
            report = run_pipeline(args.pool, args.out, source=args.source, qps=args.qps,
                                  bucket_size=args.bucket_size, eval_lag=args.eval_lag,
                                  strict=args.strict)
        except Exception as ex:                     # noqa: BLE001 - CLI 入口如实转述
            print(f"fin-audit pipeline: {type(ex).__name__}: {ex}", file=sys.stderr)
            return 2
        agg = report["aggregate"]
        print(f"fin-audit pipeline: 池={report['pool_name']}（sha256 {report['pool_sha256'][:12]}…） "
              f"源={report['source_id']} 口径={report['adjust_method']}")
        print(f"  桶 {agg['buckets_ok']}/{agg['buckets_total']} 成功"
              f"（失败 {agg['buckets_failed']}，失败详情见 pipeline_report.json）")
        print(f"  门状态（硬钉）: {agg['gates_pinned']}")
        print(f"  完整报告: {Path(args.out) / 'pipeline_report.json'}")
        return 0 if agg["buckets_failed"] == 0 else 1

    if args.command == "ingest":
        from .ingest import IngestError, build_contract, load_returns
        try:
            rets = load_returns(args.returns)
            summary = build_contract(rets, args.out, eval_lag=args.eval_lag,
                                     calendar_csv=args.calendar,
                                     asset_meta_csv=args.asset_meta)
        except IngestError as ex:
            print(f"fin-audit ingest: 输入不合法: {ex}", file=sys.stderr)
            return 2
        print(f"fin-audit ingest: 资产 {summary['assets']}，观测 {summary['rows']} 行，"
              f"日历 {summary['calendar_days']} 日（来源={summary['calendar_source']}），"
              f"eval_lag={summary['eval_lag']}，尾部丢弃 {summary['dropped_tail_bars']} bar")
        if summary["calendar_source"] != "provided":
            print("  注意: 日历=行情日期并集——建议提供真实交易日历（非交易日对齐=error）",
                  file=sys.stderr)
        if summary["meta_source"] != "provided":
            print("  注意: 未提供生命周期——幸存者偏差声明资格降级 HAND_PICKED_POOL_ONLY",
                  file=sys.stderr)
        print(f"  下一步: {summary['next_command']}")
        return 0

    try:
        rep = run_verify(args.config, args.out, strict=args.strict)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as ex:
        print(f"fin-audit: 结构错误: {ex}", file=sys.stderr)
        return 2

    hc, gc = rep["hash_check"], rep["gates"]
    print(f"fin-audit verify: run_id={rep['run_id']}")
    print(f"  stages   = {len(rep['stages'])} / {len(STAGE_ORDER)}")
    print(f"  hash     = checked {hc['checked']}, mismatches {len(hc['mismatches'])}, "
          f"ok={hc['ok']}")
    print(f"  gates    = F:{gc['F']} D:{gc['D']} D1:{gc['D1']}")
    print(f"  verdict  = {rep['verdict']}")
    print(f"  output   = {args.out}/report.json , report.md")
    if not hc["ok"]:
        for m in hc["mismatches"]:
            print(f"  MISMATCH {m}", file=sys.stderr)
        return 3
    # v1.1.0 A7（外部审查 P0 核实属实）：阻断性异常不应以 0 退出——
    # 仅在 --strict 下生效（默认行为不变，test_contract_conflict_is_recorded_
    # not_swallowed 的封板契约不受影响）。
    if args.strict:
        _blocked = [s["name"] for s in rep["stages"] if s.get("status") == "EXCEPTION"]
        if _blocked:
            print(f"  strict: EXCEPTION 阶段 {_blocked} → 退出码 4", file=sys.stderr)
            return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
