# -*- coding: utf-8 -*-
"""mlflow_export.py — MLflow 实验追踪导出（round-26，可选依赖，MIT）。

定位：把执行记录（exec_dir 的 report/meta/config）导出为 MLflow run——
params = 预注册配置参数；metrics = 已出读数（DSR/PBO/SPA/哈希数）；
tags = 门状态/池/来源（字符串硬钉值）。**不发明新指标**；门状态只作标签记录，
不可被 MLflow 层改写。mlflow 未安装 → 如实报错（可选依赖，同 akshare 纪律）。
"""
from __future__ import annotations

import json
from pathlib import Path

from .fetch_tencent import FetchError

__all__ = ["export_run_to_mlflow"]


def export_run_to_mlflow(exec_dir: str | Path, *, tracking_uri: str | None = None,
                         experiment_name: str = "fin-audit") -> str:
    """导出单个执行记录 → MLflow run_id。mlflow 未安装 → FetchError（如实）。"""
    import os
    # mlflow 3.x 把文件后端改成 opt-in：我们的证据模型就是可移植目录
    # （runs 目录 + 哈希账目），file store 是诚实选择，显式声明而非静默。
    os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")
    os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
    try:
        import mlflow                                          # 可选依赖，懒加载
    except ImportError as ex:
        raise FetchError(
            "mlflow 未安装（可选依赖）——pip install mlflow 或使用内置执行记录页") from ex
    d = Path(exec_dir)
    rep_path = d / "report.json"
    if not rep_path.is_file():
        raise FetchError(f"执行记录缺 report.json: {d}")
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    meta = {}
    if (d / "meta.json").is_file():
        meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    cfg = {}
    if (d / "config.json").is_file():
        cfg = json.loads((d / "config.json").read_text(encoding="utf-8"))

    if tracking_uri:
        mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment_name)
    stats = next((s for s in rep["stages"] if s["name"] == "statistics"), {})
    desc = (stats.get("channels") or {}).get("descriptive", {})
    with mlflow.start_run(run_name=rep["run_id"]):
        for k in ("alpha", "reps", "seed", "t0", "t1", "e", "pbo_s", "n_naive", "cscv_rows"):
            if k in cfg:
                mlflow.log_param(k, cfg[k])
        for k in ("dsr_p_value", "pbo", "spa_consistent"):
            v = desc.get(k)
            if isinstance(v, (int, float)):
                mlflow.log_metric(k, float(v))
        mlflow.log_metric("hash_checked", float(rep["hash_check"]["checked"]))
        mlflow.log_metric("stages_pass",
                          float(sum(1 for s in rep["stages"] if s["status"] == "PASS")))
        gates = rep["gates"]
        mlflow.set_tags({
            "fin_audit.run_id": rep["run_id"],
            "gate_F": str(gates["F"]), "gate_D": str(gates["D"]), "gate_D1": str(gates["D1"]),
            "strict": str(meta.get("strict", "")),
            "note": "门状态为硬钉常量记录；MLflow 层不可改写",
        })
        mlflow.log_artifact(str(rep_path))
        if (d / "report.md").is_file():
            mlflow.log_artifact(str(d / "report.md"))
        run_id = mlflow.active_run().info.run_id
    return run_id
