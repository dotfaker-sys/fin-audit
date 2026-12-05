# cli_fixture — v1.0.0 一键验收的预注册配置（**合成夹具**）

`verify_config.json` 是 `fin-audit verify --config ...` 的**预注册输入**：所有判定参数
（alpha / reps / seed / t0 / t1 / e / evalues / pbo_s / n_naive / cscv_rows）在跑之前写死，
不散落在调用点、不从数据反推。

数据指向 `../panel_fixture/`（由 `build_fixture.py` 确定性生成的合成面板）。
**不是真实行情，不代表 D 门已开**；行动清单 05 仍 BLOCKED。

## 复跑

```bash
cd <包根>
python -m fin_audit.cli verify --config 03_EXPERIMENTS/cli_fixture/verify_config.json --out /tmp/fa_out
# 或 pip install -e . 后：
fin-audit verify --config 03_EXPERIMENTS/cli_fixture/verify_config.json --out /tmp/fa_out
```

产出 `report.json` + `report.md`。报告不含 wall-clock，同环境同输入逐字节一致。

## 报告形状（**形状参照，不是机器读数**）

| 段 | 内容 |
|---|---|
| `provenance` | `data_kind=synthetic_fixture`, `fixture=true` |
| `gates` | F=`NOT_OPEN` / D=`BLOCKED` / D1=`PENDING`，**不许被流水线改成 OPEN** |
| `stages` | `d_gate` → `d4_sealed` → `panel_split` → `statistics` → `aggregation` |
| `stages[statistics].channels` | 描述性 / 决策**物理隔离两键**，无第三列 |
| `environment.runtime_versions` | 运行环境版本；`env_commit_hash` 来自 env_manifest，读不到记 `UNKNOWN` |
| `hashes` | 输入契约 + config + 只读封板工件；**不含报告自身**（避免自指） |
| `hash_check` | 重算账目，`mismatches=0` 即自检 0 偏差 |

> 模板里不预置任何指纹串。所有 SHA-256 都是运行时对交付本体计算，
> 不挂消息文本、不拿本机版本控制 HEAD 冒充环境指纹。

## 边界

- 不宣称**不可篡改 / 不可伪造**：SHA-256 只提供可独立复算的篡改检测，
  非伪造性由第四站复跑承担（protocol.md 注5补2）。
- CLI 一键跑通只裁**内部一致性**；公式对一手原文归 F 门，数据对现实归 D 门。
- 无真实行情、无模型训练、无 API、无 GPU、无前端、无可投稿结论。
