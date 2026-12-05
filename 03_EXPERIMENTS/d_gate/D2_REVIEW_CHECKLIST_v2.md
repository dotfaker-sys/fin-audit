# D2-03 独立复核清单（v2 实验 · 2026-12-05）

复核者无需本仓库外的对话上下文。每条命令在仓库根目录可独立执行，
预期输出已写明；任何一条不符即复核不通过。

## 0. 前置事实锚（复核时对照）

| 事实 | 证据位置 |
|---|---|
| 康得新 2018-06-04 停牌、2018-11-06 复牌 | 增补 v3.1 §2（公司公告，一级来源）；快照 `002450.csv` 首日 = 2018-11-06 |
| 康得新 2019-07-08 起停牌（收到行政处罚事先告知书） | 同上；快照末日 = 2019-07-05 |
| 乐视网整理期最后交易日 2020-07-20 收 0.18 元、2020-07-21 摘牌 | `D2_DELISTING_EVIDENCE_v1.md` §1（四源交叉）；快照 `300104.csv` 末日 = 2020-07-20 |
| 主预注册冻结未改动 | `git diff <D2-02 commit> HEAD -- 03_EXPERIMENTS/d_gate/D_GATE_V2_PREREG.md` 应为空 |

## 1. 溯源完整性（16/16 哈希实测）

```bash
python -c "from fin_audit.provenance import validate_provenance; \
print(validate_provenance('03_EXPERIMENTS/d_gate/data_provenance.json', \
schema_path='03_EXPERIMENTS/d_gate/data_provenance.schema.json', strict=True))"
```
预期：`{'ok': True, 'checked': 16, 'unverified_source_assets': [16 个代码], ...}`。
**全部 UNKNOWN 是诚实记档，不是缺陷**——v1 缓存复用断开来源证据链。

## 2. 契约 strict 路径（真实数据）

```bash
python -m fin_audit.cli verify --config 03_EXPERIMENTS/d_gate/verify_config_realdata_v2.json \
  --out /tmp/v2recheck --strict; echo RC=$?
```
预期：五站全过、RC=0、`data_kind = real_data_snapshot`、`gates = F:NOT_OPEN D:BLOCKED D1:PENDING`。
另核：`python -c "from fin_audit.panel import Panel; Panel.from_dir('03_EXPERIMENTS/d_gate/realdata_contract_v2', fixture=False, strict=True)"` 无异常。

## 3. C0 ≡ v1 原样重放（防"重放口径漂移"）

```bash
python 03_EXPERIMENTS/d_gate/d_gate_realdata_v2.py
```
脚本内嵌断言：C0 各策略日 SR 与 `d_gate_realdata_v1_result.json` 逐项一致
（<1e-12），任何漂移直接 AssertionError。同时重生成结果/报告。

## 4. 确定性复算（契约与溯源逐字节可复现）

```bash
python 03_EXPERIMENTS/d_gate/build_contract_v2.py && \
python 03_EXPERIMENTS/d_gate/build_provenance_v2.py && git status --short
```
预期：`git status` 无新改动（两个生成器确定性重跑，输出与提交件逐字节一致）。

## 5. 前视禁令（窗口外价格未入窗口内收益）

```bash
python -c "
import pandas as pd
r = pd.read_csv('03_EXPERIMENTS/d_gate/realdata_contract_v2/returns.csv')
lev = r[r.asset_id=='300104.SZ']
print('300104 最后 eval_time =', lev.eval_time.max())  # 预期 2020-07-20（整理期末日）
print('300104 收益行数 =', len(lev))                    # 预期与快照报价日一致，无窗口外行"
```
预期：300104 收益止于 2020-07-20；任何三板（400084）价格不出现在契约中。

## 6. 状态机抽查（事件锚对账）

- 康得新 2019-07-08 起无行情：契约中 `002450.SZ` 最后 eval_time = 2019-07-05；
- 报告 `d_gate_realdata_v2_report.md` 状态分布：NO_QUOTE_LONGTERM = 345
  （康得新 2019-07-08→窗口末）、DELISTED_TERMINATION_KNOWN = 112
  （乐视网摘牌后）、窗口内 DELISTED_TERMINATION_UNKNOWN = 0（主口径不 BLOCKED）；
- 乐视网 market_exit 结算日 = 2020-07-21，结算价 0.18 = 整理期最后收盘
  （账面价值中性，收益 0）。

## 7. MANIFEST 自洽

```bash
python tools/build_manifest.py && git status --short
```
预期：重跑无新改动（清单 = git 包内容；运行输出目录 verify_out/fa_out/fin_audit_report
不入清单）。

## 8. 读数措辞红线（人工核对报告）

- 主结论只挂 F；C0/CL/CN 全部标注敏感性口径；
- CN 明确声明使用窗口外知识；
- 全部读数带"来源未核实"；幸存者偏差只声明 HAND_PICKED_POOL_ONLY；
- 无任何"已消除幸存者偏差 / FDR 受控证明 / 理论保证"类措辞；
- D 门不销案（D1 六项 + 独立复跑未完成）。
