# ROADMAP — 升级计划（v1.0.0 之后）

> 本文件接替已删除的 `fin_audit_blueprint_rev1–rev5.html`（原件见 git 历史
> commit `bbf310b`），成为「计划不冒充实现」的机器断言锚点：
> `tests/test_blueprint_claims.py` 断言本文件不得宣称两扇门已开、
> 不得回归「不可篡改」类过度措辞。

## 原则（继承协议线，不变）

- **工具链完工只裁内部一致性**：绿灯不等于公式验真，也不等于真实金融有效性；两扇门只有外部证据能开。
- **一次升版一次重签**：先全量 `pytest -q` 绿 → 升 `pyproject` 版本 → 重签 `MANIFEST.md`。
- **合成夹具不冒充真实数据**：`fixture=True` 标记不摘；`env_commit_hash` 读不到记 `UNKNOWN` 并阻塞。
- **创新与否由预注册实验裁决，不由宣称产生**：现有实现的统计能力（`purgedcv` / `arch` / `rliable`）
  不是本项目原创；下述候选空白只有跑完预注册实验并得出双向结论后，才能写进论文或 README。
- **SHA-256 只提供可独立复算的篡改检测**，不提供不可伪造性。

## v1.0.x — 工程修复（v1.0.1 已落地前两项，2026-12-05）

| # | 事项 | 现状 | 验收 |
|---|---|---|---|
| 1 | `report.py` 空账目漏洞：`verify_hashes({"inputs":{},"artifacts":{}})` 返回 `ok=True, checked=0`，空账目也绿灯 | **已修复（v1.0.1）**：verify_hashes 空账目 fail-closed + build_report 装配断言 + `test_empty_ledger_fails_closed` 构造性哨兵 | 达成 |
| 2 | GitHub Actions CI：Linux 上锁定 `REQUIREMENTS_LOCKED.txt` 组合跑全量 pytest | **已建（v1.0.1）**：`.github/workflows/ci.yml`（ubuntu + 3.12 + 锁定组合 + 门状态断言冒烟） | 首次 push 后在 GitHub Actions 面板核验绿灯 |
| 3 | `REPRODUCE.md` 与 README 的命令在 Linux bash 下逐条过一遍 | 未做（本地无 Linux；CI 落地后以 CI 绿灯代偿大半） | 待 CI 首跑核验 |

> v1.0.1 另含：`fin_audit/metrics.py::spa_hansen_report`（Hansen 2005 严格
> studentized SPA 三档实现，配 `tests/test_spa_hansen.py`）——A6a 对拍发现的
> arch 统计量层差异（无 studentization）的实现侧修复；arch 版 `spa_report`
> 保留并列对照。白名单精确闭合（无新增 .py），版本断言两处同步 1.0.1。

## v1.1 — F 门销案（含文献地基扩充）

F1–F6 逐符号对一手原文，当前全部按排期未销。**前置任务：文献地基扩充**——
当前锚定的一手原文仅 Bailey 系列 4 篇左右（且 `politis1994.txt` 为空壳），
逐符号销案前必须按下表补齐（**版权全文不入仓**，只记 URL + 获取渠道 + SHA-256 + 逐符号笔记）：

| F 点 | 公式内容 | 一手原文 |
|---|---|---|
| F6 | stationary bootstrap | Politis & Romano (1994), *JASA* |
| F4 | Reality Check（全中心化） | White (2000), *Econometrica* |
| F5 | SPA（重中心化） | Hansen (2005), *J. Business & Econ. Statistics* |
| F1 | PSR 三阶矩口径 | Bailey & López de Prado (2014), *Journal of Portfolio Management*（The Deflated Sharpe Ratio） |
| F2 | DSR 的 N（有效试验数） | 同上 + Bailey et al. (2014) Pseudo-Mathematics and Financial Charlatanism, *Notices of the AMS* |
| F3 | CSCV λ / PBO | Bailey, Borwein, López de Prado & Zhu (2015/2017), *Journal of Computational Finance* |
| H1/e-BH | e-value 与 e-BH 阈值 | Vovk & Wang (2021), *Annals of Statistics* 49(3)，arXiv:1912.06116；Wang & Ramdas (2022)（e-BH），arXiv:2009.02824；Xu & Ramdas (2023)（online/sequential e-BH），arXiv:2311.06412 |
| H1/e-BH | stopped e-BH / anytime-valid FDR | **Wang, Dandapanthula & Ramdas (2025), *Statistics & Probability Letters*, arXiv:2502.08539**（Assumption 3.1 因果条件 + local vs global e-process + Thm 2.4）；Choe & Ramdas (2024)，arXiv:2402.09698（e-lifting adjuster）；Waudby-Smith & Ramdas (2023), *JRSS-B*，arXiv:2010.09686（betting e-process）；Ramdas & Wang (2025) 专著 *Foundations and Trends in Statistics*，arXiv:2410.23614（权威仲裁来源） |
| 多重检验对照 | haircut Sharpe / t-stat | Harvey & Liu (2015)；Harvey, Liu & Zhu (2016), *Review of Financial Studies* |

- 产出：`F_GATE_SYMBOL_DIFF` 逐符号销案文档；逐项裁定 一致 / 差异已归因 / 不可核。
- 开门条件：六项全部销案且差异归零 → F 门 `OPEN`；存在未归因差异 → 保持 `NOT_OPEN` 并附差异表。

## v1.2 — 候选空白 A：stopped e-BH 在金融多策略回测中的适用性（H1 翻案，已按 2025 前沿重构）

> **封存（2026-12-06，第九轮审查裁定：H1 从 FIN-AUDIT 长期主创新叙事独立）**：
> 本候选不再投入新工程；文献记录与已入档实验保留，实验代际账本见
> `03_EXPERIMENTS/h1/H1_STATUS_LEDGER.md`，最终研究价值裁决维持「不通过」
> （不因 coverage v1.7/v1.8 的 D 节数学修补升级）。主方法候选移交 **v1.3**。
> 以下历史文本保留不改写（封存声明置顶）。

**理论核心已被最新文献解决，本候选收窄为应用/实证空白**（2026-12-05 文献核查）：

- 理论现状：**Wang, Dandapanthula & Ramdas (2025, SPL, arXiv:2502.08539)** 给出 stopped e-BH
  的 anytime-valid FDR 控制——条件是各 e-process 相对同一**全局 filtration** 是 adapted 的；
  逐假设「局部」构造的 e-process 若违反该因果条件，FDR 保证失效。作者验证了 genomics
  等场景满足条件；**金融回测场景未被覆盖**。
- 原命题演化史（诚实入档）：H1 首轮（2026-12-04）因财富尺度判据缺陷，命题未被检验
  （`03_EXPERIMENTS/h1/h1_findings.md`）；2026-12-05 重构为纯理论空白；同日文献核查发现
  理论空白已被 2025 论文填补——**候选三次变形，全部入档，不隐瞒**。
- 现存真空白（金融特有，S1 论文全文零提及金融/回测/多策略；一手来源清单见工作区
  `H1_SOURCES_v2/SOURCES.md`，版权 PDF 不入仓）：
  1. **filtration 局部性核验**：G 个策略共享同一行情流 → 各策略 e-process 可能天然 global；
     但策略使用不同特征子集/数据视图（local 构造）→ 条件被违反。回测场景到底落在哪一侧？
     **灰色地带已精确化**：S1 的 Assumption 3.1 要求 `Y_n ⟂ 全部历史 | X_n`（结果变量处
     马尔可夫）——行情自相关（GARCH/动量）违反它，策略特征吸收全部历史又可能近似成立，
     成立性本身就是实证问题。
  2. **违反条件时的 FDR 失真实测**：S1 Supp 5.5 给出机制（跨流未来泄露 ⇒ 停止后局部
     e-process 期望 >1），失真上界 ≈ log G（S4 Thm 1）；构造 local e-process（不同特征
     视图）+ 上偏早停，实测 stopped e-BH 的 FDR 膨胀并对着上界打。
  3. **补救路线实测**：违反时用 S2 的 e-lifting adjuster 或退 p-value 路线，控制能否恢复、
     恢复的代价（功效损失）多大——S1 只给了理论出口，无金融量化。
  4. **重尾自相关回报下条件的稳健性**：S1 的条件满足清单含「非参数重尾条件均值检验」，
     但未覆盖金融收益的序列相关结构。
- 预注册要点（新预注册先于新脚本落盘）：主判据直接统计 FDR（CP 区间 vs α+Δ_min），
  废弃财富阈值判据；停止规则三档（固定 N / 随机停 / 上偏早停）；必须复现并对照
  arXiv:2502.08539 的定理 3.1/3.3 作为理论锚。双向结论均可发表（适用边界 + 失真量化）。

## v1.3 — 候选空白 B：金融重尾回报下 rliable 聚合的 CI 覆盖率校准

- 背景：`aggregate.py` 把 rliable（Agarwal et al. 2021，RL benchmark 工具）的
  IQM + 分层 bootstrap 搬到跨种子回测评估——这个跨领域搬运本身没人检验过：
  其 CI 覆盖率论证基于 RL 得分分布，**金融日回报是重尾 + 自相关**。
- 待检验命题：在 t(3) / GARCH(1,1) 等重尾自相关合成分布下，分层 bootstrap CI 的
  实测覆盖率 < nominal (1−δ)？
- 若失真：修正方向为 block bootstrap 替换——即「rliable 的金融适配」，这是
  适配层内真正的方法贡献；若不失真：null result 同样入档可发表。
- 依赖：纯仿真，无需真实数据；与 v1.1 的 stationary bootstrap 原文销案共用 F6 工作。

## v2.0 — D 门真实数据

1. **数据源**：含退市股的 universe（机构库 / 付费 API）。免费 Yahoo 无退市状态，
   结构性不足已归档 `03_EXPERIMENTS/d_gate/d_gate_status.md`。
2. **D1 六项回传**：commit hash / seed / universe 退市股核查 / 累积曲线 /
   `eval_time.unit` / 区间边界 + `leak.count`。
3. `exception schema v2` 空模板填真值；`panel.py` / `aggregate.py` / `ebh.py`
   走真实数据全链路复跑。
4. **开门条件**：数据完备 + D1 六项全回传 + 独立环境复跑通过 → D 门 `OPEN`。

## 备选：验收协议方法论论文

S8 哨兵（静默索引错位被 20/20 绿灯盖住）、刺客金丝雀、七笔账、变异电池——
把这套「回测预注册 / 机器断言验收」流程与真实抓错案例集写成 position paper，
投 reproducibility / 统计方法论方向。素材现成，写作量大，排 F 门销案之后。

## 版本序列

`1.0.0`（工程收口，当前）→ `1.0.x` 工程修复 → `1.1` 文献地基 + F 门 →
`1.2` 候选 A（**封存**：H1 与主叙事解耦，见上）→ `1.3` 候选 B（rliable 校准，**当前主方法候选**）→
`2.0` D 门真实数据。
每步完成以 STATUS.md 记录为准；本文件只写计划，不冒充完成。
