# -*- coding: utf-8 -*-
"""grid.py — 策略候选网格（round-24，QuantAudit 生成层）：预注册全枚举 + Optuna 可选采样。

纪律：
1. **候选生成器只产候选**——生成层不评估、不排序、不挑选（评估 = 五站 + PBO 在
   全部候选上诚实计算；别人只算幸存者，我们算整批）。
2. **预算预注册**：网格规模在 spec 里钉死（n_candidates 上限），改预算 = 改 spec
   = 新哈希——防"跑到好看为止"。
3. Optuna（MIT，可选依赖）只做**采样器**：确定性全枚举是默认（PBO 金标准）；
   大空间才用 TPE 采样，采样种子也进 spec（可复现）。
4. 生成层零统计：本模块产 candidate 文件，统计全在审计层。
"""
from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path

__all__ = ["GRID_SCHEMA", "GridError", "load_spec", "enumerate_grid", "sample_grid_optuna",
           "spec_sha256"]

GRID_SCHEMA = "fin_audit_grid/1"
MAX_CANDIDATES = 2000                    # 预算上限（防无界搜索；改上限 = 改 spec）


class GridError(ValueError):
    """候选网格 spec 错误（fail-closed）。"""


def spec_sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_spec(path: str | Path) -> dict:
    """加载候选 spec：
    {"schema": GRID_SCHEMA, "name": ..., "params": {name: {"values": [...]}},
     "budget": {"n_candidates": N}, "seed": int?, "sampler": "enumerate"|"optuna"}
    params 值必须可 JSON 序列化；全枚举规模 = 笛卡尔积，不得超过 budget。
    """
    p = Path(path)
    if not p.is_file():
        raise GridError(f"spec 文件不存在: {p}")
    spec = json.loads(p.read_text(encoding="utf-8"))
    if spec.get("schema") != GRID_SCHEMA:
        raise GridError(f"spec schema 必须是 {GRID_SCHEMA}，收到 {spec.get('schema')!r}")
    params = spec.get("params") or {}
    if not params:
        raise GridError("spec.params 为空——没有搜索空间的候选生成无意义")
    for k, v in params.items():
        if not isinstance(v, dict) or "values" not in v or not v["values"]:
            raise GridError(f"params[{k!r}] 需要 {'values': [...]} 非空列表")
    budget = int((spec.get("budget") or {}).get("n_candidates", MAX_CANDIDATES))
    if not 1 <= budget <= MAX_CANDIDATES:
        raise GridError(f"budget.n_candidates 必须 1..{MAX_CANDIDATES}（改上限=改 spec=新哈希）")
    spec["budget"] = {"n_candidates": budget}
    spec["sampler"] = str(spec.get("sampler", "enumerate"))
    if spec["sampler"] not in ("enumerate", "optuna"):
        raise GridError("sampler 必须 enumerate 或 optuna")
    return spec


def enumerate_grid(spec: dict) -> list[dict]:
    """确定性全枚举（PBO 金标准：完整 trials 宇宙）。"""
    names = sorted(spec["params"])
    vals = [spec["params"][n]["values"] for n in names]
    combos = list(itertools.product(*vals))
    if len(combos) > spec["budget"]["n_candidates"]:
        raise GridError(
            f"全枚举规模 {len(combos)} 超过预算 {spec['budget']['n_candidates']}——"
            "收窄搜索空间或提高 budget（改 spec = 新哈希）")
    return [dict(zip(names, c)) for c in combos]


def sample_grid_optuna(spec: dict) -> list[dict]:
    """Optuna TPE 采样（可选依赖；种子入 spec 可复现；预算同 enumerate）。"""
    try:
        import optuna
    except ImportError as ex:
        raise GridError("optuna 未安装（可选依赖）——pip install optuna 或改用 enumerate") from ex
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    sampler = optuna.samplers.TPESampler(seed=int(spec.get("seed", 0)))
    study = optuna.create_study(direction="maximize", sampler=sampler)
    names = sorted(spec["params"])
    choices = {n: spec["params"][n]["values"] for n in names}

    def objective(trial):
        return 0.0                                  # 生成器不做目标优化——只均匀探索候选

    study.optimize(objective, n_trials=spec["budget"]["n_candidates"], catch=())
    out = []
    for t in study.trials:
        cand = {}
        for n in names:
            v = t.params.get(n, choices[n][0])
            cand[n] = v
        out.append(cand)
    return out


def generate_candidates(spec_path: str | Path) -> tuple[list[dict], dict]:
    """spec → 候选列表（+ 网格自描述 meta，含 spec 哈希）。"""
    spec = load_spec(spec_path)
    if spec["sampler"] == "optuna":
        cands = sample_grid_optuna(spec)
    else:
        cands = enumerate_grid(spec)
    meta = {"schema": GRID_SCHEMA, "name": spec.get("name", ""),
            "sampler": spec["sampler"], "budget": spec["budget"],
            "spec_sha256": spec_sha256(spec_path), "n_candidates": len(cands),
            "generator_note": ("生成层只产候选；评估 = 五站 + PBO 在全部候选上计算"
                               "（trials 宇宙 = 本文件全部条目）")}
    return cands, meta
