# fin-audit

**验钞机，不是印钞机。**

一个金融回测统计有效性评估工具 / 现成方法的严格适配与证据验收层。它不输出买卖信号、不接实盘、不预测价格、不产生 alpha、不训练模型。输入是一组回测回报与实验配置，输出一份带 SHA-256 账目的判定报告：在防泄漏切分、多重检验校正、跨种子聚合之后，这批读数内部是否自洽。

## 边界（先读这一段）

- 绿灯只裁**内部一致性**，不代表公式验真，也不代表真实金融有效性。
- **F 门** `NOT_OPEN`：F1–F6 公式逐符号对一手原文尚未销案。
- **D 门** `BLOCKED`：没有含退市股的真实行情，只有合成夹具。
- **D1** `PENDING`：真实环境提交哈希待回传。
- 三态由 `fin_audit/report.py` 的 `GATE_STATES` 常量硬钉，流水线不得改成 OPEN。
- 不宣称统计方法创新；`purgedcv` / `arch` / `rliable` 的统计能力不是本项目原创，本项目只提供严格适配与防错外壳。
- SHA-256 只提供**可独立复算的篡改检测**，不提供不可伪造性；非伪造性靠第四站复跑。

## 安装与复跑

```bash
pip install -e .
pytest -q
fin-audit verify --config 03_EXPERIMENTS/cli_fixture/verify_config.json --out /tmp/fa_out
```

依赖版本注意：`rliable 1.2.0` 要求 `arch<8`；`arch 7.2.x` 与 `statsmodels 0.15` 不兼容。已验证可跑的组合见 `REQUIREMENTS_LOCKED.txt`。

端到端预期读数：`stages=5/5`、`checked=22 / mismatches=0`、`gates: F=NOT_OPEN D=BLOCKED D1=PENDING`。

## 目录

| 路径 | 内容 |
|---|---|
| `fin_audit/` | 12 个模块：路径解析、切分、口径对齐、预注册阈值、面板、D 门、多种子聚合、e-BH、CLI、报告 |
| `tests/` | 8 个测试文件；同环境同输入可全绿，跨环境以行为层对拍为准 |
| `tools/` | `build_manifest.py`：MANIFEST 机器生成器（公开复算） |
| `01_SEALED_PROTOCOL/` | 封板协议、切分门禁、变异电池、两代冒烟、哈希梯子 |
| `02_COVERAGE_AUDIT/` | 覆盖度审计（当前 v1.6 整份未签字，H1=UNCERTAIN；旧代际见 git 历史） |
| `03_EXPERIMENTS/` | H1 Monte Carlo、F 门对拍、D 门阻塞证据、合成夹具 |
| `04_DELIVERY_HISTORY/` | 封板件 0 改动对拍基准 zip + 逐代 PATCH_NOTES |
| `ROADMAP.md` | 升级计划（v1.0.x 工程修复 → F 门 → H1 修正 → D 门真实数据） |
| `MANIFEST.md` | 全量逐文件哈希（136 条 + 自身 = 137；生成器在 `tools/`；v1.1.0 更新） |

> **2026-12-05 瘦身**：蓝图 HTML ×5、平铺副本目录、构建脚本、两个非对拍 zip、
> coverage 旧代际共 66 文件已删除，原件见 git 历史 commit `bbf310b`（不改写历史）。

## 四个工程里程碑

`0.1.0` 路径解耦 → `0.2.0` 切分/口径 → `0.3.0` 面板/D 门 → `0.4.0` 聚合/e-BH → `1.0.0` CLI/报告。**四个里程碑走完，两扇门一扇都没开。**

## 许可

本项目原创代码以 Apache-2.0 授权，见 `LICENSE`。第三方组件的许可与署名见 `NOTICE`。版权论文全文与扫描页不随本仓库分发。
