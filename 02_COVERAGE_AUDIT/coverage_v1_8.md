# Open-Source Coverage Audit

> 任务 01：开源方法覆盖度审计 · 执行日期 2026-12-04 · 截止口径 2026-12-04
> **版本 v1.8（第九轮审查响应：外部随机源模型级封堵，2026-12-06）**：按第九轮裁定「D-IND 独立性推导条件成立；外部随机源处理待补（实质性小阻断，二选一）」，本版以 **v1.7 为基线**，**只改第 4 节 H1 的 D 小节**（新增随机源封闭性公理 **D-0′（方案 A）**：不存在清单外随机源、全部决策与 ledger 字段是已定义随机源截至 t 实现值的确定性函数、不使用随机化停时；方案 B 扩源条款留档未启用）与头部记录、[342] 状态行措辞精确化；A / B / C / E / F / G / H 与全部历史记录块逐字未动；不重开 H2、不动 `protocol.md`、不写实验代码。
> **版本代差如实记档**：v1.7（八交，sha256[:16] `9615815b604ab864`，793 行）已送达第九轮审查方并经独立核验（远端 main `e83984f` + CI #14 绿灯）；仓库内 `coverage_v1_6.md`（745 行，`9f358c9deb673f65`）仍为**未送达第八轮审查方的内部迭代**，留档不作为交付证据。本版以 v1.7 为基线，不采用 v1.6 的任何改写。
> 交付物：本文件 + 第 6 节关键论文/官方实现链接清单。
> 本轮**只做覆盖度审计修订**：未扩展代码、未接 API、未训练模型、未购买 GPU、未搭建前端、未修改已冻结的 `protocol.md`、未把合成数据读数写成真实金融有效性结论。第九轮另指定的 **H1 状态账本**与 **D-IND 实现级 checker** 为**独立交付物**（`03_EXPERIMENTS/h1/H1_STATUS_LEDGER.md`、`03_EXPERIMENTS/h1/dind_ledger_audit.py`，另行提交），不在本文件范围。


### v1.8 修订记录（第九轮审查：D-IND 条件成立，只补外部随机源封堵）

> 第九轮对 `coverage_v1_7.md` 本体核验通过（验收方独立核对远端 main `e83984f`、变更 4 文件、自检件、STATUS、MANIFEST 重签与 GitHub Actions #14 日志：pytest 通过、CLI 五站全过、哈希 22 项 0 偏差、门状态 F=NOT_OPEN / D=BLOCKED / D1=PENDING 未被改写）。

> 第九轮裁定：文件身份与交付记录**通过**；D 节生成关系**主体通过**；D-IND 独立性推导**条件成立**；**外部随机源处理待补**（实质性小阻断，二选一：方案 A 禁止 / 方案 B 扩源）；其他策略流假设验证**待核**；ledger 实现级机器检查**未执行**；**H1 最终研究价值仍不通过，整份暂不签字**。本版只处理外部随机源封堵与状态行措辞精确化，其余逐字不动。

| 第九轮阻断/要求 | v1.8 处置 |
|---|---|
| 引入外部随机化 `U_t` 且 ledger 字段依赖它时，当前 `H_t` 不含 `U_t`；即便 `U_t` 与创新项独立，也不能推出该字段对 `H_t` 可测——需二选一：A 禁止 / B 正式扩源；建议先采用 A，除非实验确实需要随机化停止 | **方案 A 落地为公理 D-0′（随机源封闭性）**：不存在清单 `(G_0^*, {ε}, {Z})` 之外的随机源；每个 t 的停止决策、ledger 字段与拒绝集是已定义随机源截至 t 实现值的**确定性函数**；**不使用随机化停时**。方案 B 扩源条款（④⑤⑥）在 D-0′ 正文留档，未启用前随机化停止不在本节覆盖范围——不为未使用的可能性扩模型 |
| v1.7 原泄露路径③把外部随机化「归入实现不变量②」分类有误 | 第九轮抓出：**D-F2 是模型级条件，独立性不能替代可测性**；依赖 `U_t` 的 ledger 字段对 `H_t` 不可测 ⇒ `F_t^{global} ⊄ H_t` ⇒ 包含关系断 ⇒ D-IND 不适用。泄露路径③改写为模型级封堵；**v1.7 记录块原样保留、不静默改写**，分类错误在 D 节正文与本记录块显式留痕 |
| v1.7 正文 [342]/自检 [116] 称「V2 未跑」，与 `03_EXPERIMENTS/h1` 已入档的 2153 次实验记录（`k=0/2153`、FDR̂=0、CP [0, 0.0017]）字面冲突 | **状态行措辞精确化**：V2（原始计划实验 B）**已跑但判据错位**——拒绝从未触发（阈值 `1/α=20` vs `M_τ≈1.09`），实际检验的是「财富能否达 e-BH 阈值」而非「停止规则是否破坏 FDR」；「未完成」的是**拒绝可实际触发的有效主检验**。统一代际账本见独立交付物 `03_EXPERIMENTS/h1/H1_STATUS_LEDGER.md`（消除「计划代号 V2」与「脚本代际 v2」重名歧义） |
| 其他流 D-F1 待核、ledger 实现级机器检查未执行 | 维持**待核 / 未执行**如实标注；实现级 checker 为独立交付物（`03_EXPERIMENTS/h1/dind_ledger_audit.py`），产出供验收方独立复核——**checker 不代替验收方复核**（对拍须覆盖实现层，不止陈述层） |

- **D-0′ 引入理由（第九轮抓出，原样入档）**：独立性 ≠ 可测性。依赖 `U_t` 的 ledger 字段即使 `U_t` 与创新阵列、Z 独立，仍非 `H_t`-可测；v1.7 推导的有效性实际**条件于「未引入外部随机化」**，该条件此前只由实现不变量兜底、未立为公理——本版补齐为 D-0′，包含关系自此**无条件**成立。
- **成本为零佐证**：模型现有联合决策（`τ^G`、`t*_A`、e-BH 拒绝集）本来就是流数据与 Z 的确定性函数，方案 A 不排除任何在用机制。
- **H1 总体状态维持**：`单流 stopped e-value 失效 ⇏ 多流 FDR 超标`——D-0′ 封闭的是**模型级随机源边界**，V2 有效主检验仍未完成，**H1 仍不通过，整份不签字**，不因 D-0′ 而自行盖章。
- **归属边界（第九轮裁定原样入档）**：本轮数学修补属「研究记录纪律与概率论证基建」，归属覆盖度审计线的 H1 档案；**不进 FIN-AUDIT 创新叙事**；ROADMAP v1.2 候选 A 同步降级为封存候选（另行提交）。
- **未归因项维持**：首轮挂载层「按路径命中旧副本」的内部机制，第三～九轮均无法由附件独立证明，属我方交付记录，**未独立归因**。

### v1.7 修订记录（第八轮审查：D 主体通过，只补全局 filtration 封闭）

> 第八轮对 `coverage_v1_5.md` 本体独立复算身份通过（82,035 bytes / 664 lines / 47,105 chars / `be9d44cf87b8b346`，与 v1.5 自检件一致，验收方独立计算而非照抄）。

> 第八轮裁定：文件身份与交付完整性通过；B / G 修订通过；D 单流代数与参数范围主体通过，**全局 filtration 未封闭**；E 修订通过；H 三门槛逻辑保持不重开；**H1 最终研究价值不通过，整份不签字**。本版只处理 D 节全局 filtration，其余逐字不动。

| 第八轮阻断/要求 | v1.7 处置 |
|---|---|
| 「不显式包含 ε_{t+1}」≠ 独立；需显式条件 `ε_{t+1} ⟂ F_t^{global}` 对每个 t 成立，且要有生成关系或独立性假设支撑 | D 节两步封闭：**第一步生成关系**——主 σ-域 `H_t := σ(G_0^*, 截至t全部流创新项, Z_0..Z_t)`；**D-F1** 全流信息生成约束（A 流构造验证；其余流公理地位 + 同构 Rademacher 流可构造实例 + 实验段逐流机器核验待核）；**D-F2** ledger 逐字段可测性（联合可测前提 + 基例/归纳步展开）⇒ `F_t^{global} ⊆ H_t`；**第二步独立性**——**D-0** 三组随机源相互独立（含 `G_0^* ⟂ Z` 子句）⇒ `ε_{t+1}^i ⟂ H_t`；合并得 **D-IND：ε_{t+1}^i ⟂ F_t^{global} 对每条流、每个 t 成立**；原两行条件期望推导重走、每项标注支撑 |
| 「如果另一个策略流的历史或某 ledger 字段能间接透露 ε_{t+1}」 | 泄露路径显式封堵三条：① 跨流历史只含截至 t 的信息（与 ε_{t+1} 独立：跨期+跨流）；② ledger 逐字段钉在 H_t 上，未来输入即违反 D-F2（可判定实现不变量）；③ 随机化停止的外部随机源——系统随机源清单穷尽 + 外部随机化独立性与记账纪律归入实现不变量 |
| 「不能只写一句『未来信息不可用』就算完成」 | D-F1/D-F2/D-0 是**显式模型假设**并如实分级（A 流 D-F1 = 构造验证；其余流 = 公理）；对应实现层不变量 ①抽样纪律 ②ledger 逐字段审计 ③流间与跨重复独立 ④时钟同步声明，全部标注「实验段逐条机器检查，当前未执行、标待核」；模型假设与实现遵守分开验收 |
| 不要动 A、C、F、H；不重开 H2；不改 protocol.md；下一版不大面积改写 | 以 v1.5 为基线：机器对拍——剥离「头部（版本行+v1.7 记录块）」与「H1 小节」后，v1.5 与 v1.7 逐行相等（见自检件）；H1 内部再逐小节对拍：A/B/C/E/F/G/H 零字符改动、仅 D 小节改写；未重开 H2；未动 protocol.md |

- **D-F2 前提修正（本侧对抗审查抓出）**：ledger 记账输入的可测性用**联合**口径 `σ(∪_j F_s^{local,j}, Z_0..Z_s)` 而非单流可测——跨流联合决策（全局停时 `τ^G`、实验 A 触发时刻 `t*_A`、e-BH 拒绝集）不对任何单流可测，单流前提对本模型自带的联合决策为假。
- **D-0 子句补全（本侧对抗审查抓出）**：v1.5 第 397 行「G_0 独立于 {Z_t} 与 {ε_t}」**不是**仅凭 ε 阵列独立即可得的推论——还需 `G_0^* ⟂ {Z_s}`；D-0 显式含此子句，原假设由 D-0 蕴含、本版起不再单列。
- **D-F1 如实分级（本侧对抗审查抓出）**：第八轮要求「证明其他流历史不泄露」，但 D 节只构造了 A 流——对其余流，D-F1 是**公理**不是已证构造；如实标注 + 给同构 Rademacher 流可构造实例 + 实验段逐流机器核验（待核），不把公理包装成证明。
- **H1 总体状态维持**：`单流 stopped e-value 失效 ⇏ 多流 FDR 超标`——D 节封闭的是**机制层的概率基础**，V2（全 H0 多流 FDR 实验）仍一行未跑，**H1 仍不通过，整份不签字**，不因 D 封闭而自行盖章。
- **口径衔接**：第 7 节「建议顺序」与第 8 节「6 步可复现反例构造」为早期概要，保留原文；H1 实验结构以第 4 节 v1.7 的 A–H 小节为准。
- **未归因项维持**：首轮挂载层「按路径命中旧副本」的内部机制，第三～八轮均无法由附件独立证明，属我方交付记录，**未独立归因**。

### v1.5 修订记录（第六轮审查：H1 仍不通过，只修 B / D / E / G）

> 第六轮对 `coverage_v1_4.md` 本体独立复算身份通过（74,901 bytes / 43,065 chars / 592 lines / `0433292487c680b4`）。**用户本轮只收到 v1.4，没有收到 v1.3 本体**，故 v1.4 自检件里的 `408=408` 跨版本逐行相等只能记为**我方提供的机器证据**，不能冒充用户本轮复核结果；v1.5 自检件另给 `v1.4 → v1.5` 的剥离对拍，验收方可用手上的 v1.4 独立核。
>
> 第六轮明确：A 通过、C3 数学修复通过、F/H 结构修订通过；B / D / E / G 部分通过；D 主体代数成立但参数范围与完整 filtration 定义仍不充分；**H1 仍不通过，整份不签字**。本版不重写 A、不重开 H2、不动 `protocol.md`、不写实验代码、不跑 Monte Carlo、不训练模型、不接 API、不新增 GAP、不把合成读数写成真实金融有效性结论。

| 小节 | 第六轮阻断/要求 | v1.5 处置 |
|---|---|---|
| B + G | 预注册了 `Δ_min`，判据却仍按 `α` 比较；缺目标功效 | B 明写主判据对应 `H_1^MC: FDR≥α+Δ_min`；G 改三层判据：下界 `>α+Δ_min` 才支持实质性超标；`α<下界≤α+Δ_min` 仅辅助报告小幅超标；预注册目标功效 `1−β` 入样本量规划 |
| D | `ρ` 范围未钉死，`c>0` 不足以保证 `d>0` 与 `|A|≤1`；filtration 只是自然语言 | 显式 `ρ∈(0,1)` ⇒ `c>0,d>0,c+d=1,|A_{t+1}|≤1,M_1≥1/2`；给出 `F_t^{local,A}` / `F_t^{global}` 生成关系、初始独立假设与 ledger 适应过程 |
| E | 实验 A 最终财富定义不完整；A/B 不能笼统给一个 V2 | 写全 `t*_A`、`τ_A`、触发/未触发两种财富向量；明确 **V2 主检验对象 = 实验 B**，实验 A 仅机制验证/次要诊断，结果分开报 |
| H | 保持现有三门槛逻辑，不再改写 | H 节**逐字沿用 v1.4**（含其局部「第五轮验收」状态措辞）；当前有效整份状态以本版本行与本记录块为准，不静默改 H |

- **B/G 阻断项 1 反例照收**：`α=0.05, Δ_min=0.03`，单侧区间 `[0.06,0.075]` 支持「FDR>α」却**不支持**达到 `0.08`；故原 `下界>α ⇒ 支持超标` 不能替代预注册备择。v1.5 把它降为辅助判断。
- **D 阻断项 2 反例照收**：若 `ρ<0`，分母可为负，`c>0` 仍可能成立但 `d<0`、`|A_1|≤1` 不再由 `c+d=1` 得到；第六轮要求补 `ρ∈(0,1)`（或直接规定 `c,d>0,c+d=1`）。本文采用前者。
- **第六轮「最难一步」原样挂着**：`单流 stopped e-value 失效 ⇏ 多流 FDR 超标`。v1.5 只把参数、filtration、判据与停止后财富钉死，**没有跑全 H0 多流 FDR 实验**，不把机制层面成功包装成金融回测研究缺口。
- **口径衔接**：第 7 节「建议顺序」与第 8 节「6 步可复现反例构造」为早期概要，保留原文；H1 实验结构以第 4 节 v1.5 的 A–H 小节为准。
- **Bailey 主页全文**：本轮附的 `David H Bailey` 主页全文仍只作作者与系列工作锚点；`Financial mathematics` 段列两篇 backtest-overfitting 系列论文，**全页无 SR₀ / DSR 公式**，与 v1.4 第 6 节「主页本身不含 SR₀ 公式」一致；F2 逐符号仍待核，本轮未动已通过正文。
- **未归因项维持**：首轮挂载层「按路径命中旧副本」的内部机制，第三/四/五/六轮均无法由附件独立证明，属我方交付记录，**未独立归因**。

### v1.4 修订记录（第五轮审查：H1 仍不通过，D 节单流代数验算成立）

> 第五轮对 `coverage_v1_3.md` 本体独立复算身份通过（73,917 bytes / 42,201 chars / 575 lines / `dcdf7c1c7139eba2`），只审第 4 节 H1。**D 节单流反例已由第五轮独立代数验算成立**，不再留「审查方给出、待核」——`E[M_τ]=1+c/4>1` 的推导无隐藏步骤、`ε_1` 条件均值为零、`τ=0` 时财富 `M_0=1`、`c>0`、`1+λA_1≥1/2>0` 非负。**但这只通过单流机制层面**，不等于 V1 全通过、V2 通过，更不等于 FDR 反例成立。本轮只修 H1，不动 A 的既有口径、不重开 H2、不动 `protocol.md`、不写代码、不新增 GAP。

| 小节 | 第五轮裁定 | v1.4 处置 |
|---|---|---|
| A | 通过 | 保持现有口径；补「金融场景也可能有跨期依赖」不得写成创新；须拿出随机变量/信息集/条件分布映射 |
| B | 部分通过 | 补预注册备择 `H_0^MC: FDR≤α` / `H_1^MC: FDR≥α+Δ_min`；三层（理论保证不可援引 / stopped e-value 无效 / FDR 超标）明写互不等价 |
| C | **不通过** | **C3 新增 `λ≥0`**（原推导缺此条件，`λ=-0.5, E[X]=-0.1` 会反转不等式）；C1 补 filtration 递增与 ledger 累计定义；C5 补 `τ=∞` 时 `M_τ:=M_∞`，不只定义极限 |
| D | 通过（单流） | 升级为「单流数学构造已验算」；显式 `c>0`；把「A 流初始 filtration 不含 `Z_0`」写成正式假设；保留「非多假设 FDR 反例」边界 |
| E | 部分通过 | 实验 A 补 `τ_A=min{inf{...}, T_max}`，逾期取 `M_{T_max}`；实验 B 补 `FDR̂=(1/N)Σ 1{τ_BH^(j)≤T_max}` 的 Bernoulli 口径 |
| F | 部分通过 | 四组对照拆成**机制验证层 / FDR 验证层**两张表，原论文双流反例归前者，不再给 FDR 表当阳性结果 |
| G | 部分通过 | 区分 `α`（FDR 目标）与 `δ`（MC 单侧置信区间错误概率）；`Δ=FDR−α`、`Δ_min` 入样本量规划；单侧 `1−δ` 精确二项区间 |
| H | **不通过** | 撤「二者任一失败即降级」；改 `H1 研究价值 = V1 ∧ V2 ∧ V3`；V1 限定为「D 节指定构造是否成立」，候选反例失败**不否证存在性** |

- **C3 的数学漏洞（第五轮给出，逐字落档）**：`E[M_{t+1}|F_t]=M_t(1+λ E[X|F_t])`，若 `λ<0` 而 `E[X|F_t]≤0`，乘积反号令 `1+λE[X|F_t]>1`，财富过程反而有正条件漂移。反例 `E[X]=-0.1, λ=-0.5 → 1.05>1`。故采用「限制 `λ≥0` + 保留 H0 条件均值约束」这一更易审计的修法。
- **第五轮显式指出的最难一步不变**：从单流 stopped e-value 失效，构造出**预注册、可复现、全 H0 下 FDR 真正超过 α 的多流实验**。在该结果出来之前，不给 H1 盖章。
- **口径衔接**：第 7 节「建议顺序」与第 8 节「6 步可复现反例构造」为早期概要，保留原文；H1 实验结构以第 4 节 v1.4 的 A–H 小节为准。
- **未归因项维持**：首轮挂载层「按路径命中旧副本」的内部机制，第三/四/五轮均无法由附件独立证明，属我方交付记录，**未独立归因**。

### v1.3 修订记录（第四轮审查：H1 仍不通过，A–H 逐项落地）

> 第四轮对 `coverage_v1_2.md` 本体独立复算身份通过（66,150 bytes / 38,457 chars / 474 lines / `5b3e95e70e825b91`），只审第 4 节 H1。**六刀进入正文 ≠ 数学上成立**：核心要求是「新增信息如何让某个本地合法财富过程在具体停止机制下变成无效 e-value，并进一步让 e-BH 实际 FDR 超标」，中间任一环不得靠下一环替它补证。本轮**只修 H1**，不动已通过四项、不动 `protocol.md`、不写代码、不新增 GAP、不重开 H2。

| 小节 | 第四轮裁定 | v1.3 处置 |
|---|---|---|
| A 创新性 | 通过，须再收紧 | 补「金融字段存在 ≠ 概率结构变化」；`pred_time`/`eval_time`/purge/embargo 必须映射到随机变量与可用信息集，不能据此宣称 GAP |
| B 假设 | **不通过** | 撤回「causal condition 失败 ⇒ FDR 超标」普遍蕴含式；写入确定性停止时间反例；改为有边界的实验假设 |
| C 形式化 | 部分通过 | C1 停时判定改事件条件；C2 (4a) 改正概率事件限定；C3 补财富过程与非负性；C4 ledger 改适应过程；C5 补可选停止边界 |
| D 概率模型 | 部分通过 | 接出审查方给的 `E[M_τ]=1+c/4>1` 单流反例；明确 iid 序列；标注「审查方给出、本轮未验算、非 FDR 反例」 |
| E 实验拆分 | 部分通过 | `G/(αk)` 去掉待核；实验 A 增两步机制验证；实验 B 增有限观察期限 `T_max` |
| F 实验顺序 | 基本通过 | 增无效停止对照、有限期限；实验 4 四组对照按性质分层，不混算 |
| G 预注册 | 部分通过 | 固定模拟停止规则、Bernoulli 记录、精确二项单侧区间、禁事后加重复、主配置预指定 |
| H 证伪条件 | **不通过** | 拆开 causal condition（Assumption 3.1，DGP 条件独立性）与 local stopping；撤回括号等价；拆成三个独立 Verdict |

- **本轮最重的一处纠错**：H 节原写「causal condition 自动成立（即 `τ^G` 恰为每条流的本地停时）」——两种充分条件被等同，**概念性错误**。2502.08539 的 Assumption 3.1 是关于数据生成机制的条件独立性，不是关于停止时间属于哪条 filtration；原论文明确区分「本地停止后合并 e-BH」与「根据 e-BH 输出再做全局选择性停止」两条路线（原文逐字**待核**）。
- **D 节新增内容的状态**：`M_1 = 1 + ½A_1`、`τ = 1 if Z_0=+1 else 0`、`E[M_τ] = 1 + c/4 > 1` 由第四轮审查给出，**逐式转录，本轮未执行、未独立验算**，标待核；且它只证明单流 stopped e-value 失效，**不是多假设 FDR 反例**。
- **口径衔接**：第 7 节「建议顺序」与第 8 节「6 步可复现反例构造」为 v1.1/v1.2 概要表述，保留原文；H1 实验结构以第 4 节 v1.3 的 A–H 小节为准。
- **未归因项维持**：上轮挂载层「按路径命中旧副本」的内部机制，第三/四轮均指出无法由附件独立证明，属我方交付记录，**未独立归因**，不写成已销案事实。

### v1.2 修订记录（第三轮审查：4/5 通过，H1 为唯一阻断项）

> 第三轮裁定：**交付完整性通过；①②④⑤ 四项文本修订通过；H1 不通过；整份暂不签字**。本轮**只修 H1**，其余已通过内容不顺手改乱，不重开 H2、不动冻结协议、不新增 GAP、不写代码、不改总表与裁定表。

| 刀 | 第三轮审查意见 | v1.2 处置 |
|---|---|---|
| 1 | 全局停时「必然不是本地停时」过强；`⊆` 只推出「未必」 | C 节改为「一般不保证是每条流的本地停时，须逐流验证」，并列出两种仍是本地停时的情形 |
| 2 | 「条件期望违反 / `E[M_{τ^G}]>1`」用斜杠当等价，不成立 | 拆为 (4a) 全局超鞅失效 与 (4b) stopped e-value 失效两个独立命题，明写 (4a) 不自动推出 (4b) |
| 3 | 「共享公共因子」只是目标，不是概率模型；同期相关 ≠ 跨期预测 | D 节换为审查方给的 Rademacher 跨期结构，明写须同时满足本地条件均值为 0、全局非 0；三条性质标「构造目标，须机器验证」 |
| 4 | `τ^G` 用 `1/α`，与 e-BH 排序拒绝边界 `G/(αk)` 不对齐 | E 节拆成实验 A（一般全局停止）与实验 B（首次 e-BH 非空拒绝停止），不混用 |
| 5 | e-value 失效 ≠ FDR 必然超标；56+8 混合会掩盖分母 | 第五步独立实测 FDR；G 节先跑全 H0（`FDR=P(R>0)`），再单独跑混合场景查功效/FDP |
| 6 | 10,000 次未预注册判定规则 | G 节预注册效应量、MC 标准误、单侧 CI、正面/证伪/不确定三档判据；10,000 由效应与方差决定 |

- **创新性收窄（第三轮要求，先于假设写死）**：不再把「local e-process + global stopping 可能破坏 e-value 合法性」本身当作创新——2502.08539 已直接重叠；H1 收窄为第 4 节 A 小节的金融流程接口问题。
- **① 的两项边界登记（不改已通过正文）**：F2 公式逐符号仍待核；`γ` 为 Euler–Mascheroni 常数，须与收益偏度符号区分。两项均转入 F2 销案待办，本轮不动 L112 等已通过行。
- **口径衔接**：第 7 节「建议顺序」与第 8 节「6 步可复现反例构造」为 v1.1 概要表述，保留原文；H1 实验结构以第 4 节 v1.2 的 A–H 小节为准。
- **上轮送达代际归因的状态**：第三轮指出「仅凭两个新附件无法独立证明上一轮挂载层内部究竟如何命中缓存」。该归因属我方交付记录，**未独立归因**，不写成已销案事实。

### v1.1 修订记录（第二轮审查裁定照收）

| # | 审查意见 | 本版处置 |
|---|---|---|
| 1 | H2 中「高估 N 使 DSR 偏乐观」方向反了 | 全文改为「高估 N → SR₀ 抬高 → DSR 更保守；低估 N → DSR 偏乐观」；H2 降级为口径一致性检查 |
| 2 | RLiable / PRUDEX / Conformal 三处覆盖度过度推断 | 总表与对应方法项降级为「评价工具或条件性方法存在，金融有效性待验证」；Verdict 仍 USE / EXTEND，不增加 GAP |
| 3 | H1 用双时间戳重叠代替 filtration 错配，逻辑跳跃 | 补 filtration 形式化定义、超鞅条件与五步必要链条；不再从字段重叠直接推结论 |
| 4 | 2610.09339 的金融应用范围被放大 | 明确其为序贯区间发现 / 风险度量回测，不等于一般策略回测，也不自动解决 H1 |
| 5 | 「零 GAP」表述超出证据范围 | 全文钉住：仅在**本清单及已核查证据范围内**未确认 GAP；不宣称「金融预测评估领域不存在 GAP」 |

> **结论适用范围（第二轮审查显式钉住）**：本文件证明的是「在这份覆盖清单及其已核查证据范围内，没有确认出足以支撑新方法主张的 GAP」，**不是**「金融预测评估领域不存在 GAP」。两个命题差得相当远，不得互换。

## 0. 证据分级与铁律

- **已核**：直接读取一手页（arXiv 摘要页 / 出版社书目页 / 官方 proceedings PDF / 官方 repo README / PyPI / Bioconductor / ReadTheDocs / CITATION.cff）并保留可逐字复核的原文。
- **待核**：仅有二手转述（新闻站、博客、聚合页、书目转录），**不得作为判定的唯一依据**。
- **UNCERTAIN**：一手锚点缺失，已逐条写明缺什么。
- 每条文献必须挂一手锚点：arXiv ID / DOI / 官方 proceedings 页 / 官方 repo URL / 出版社书目页。**GAP 不凭感觉填写**：须有论文、官方实现或可复现反例支持。
- 「本项目已有」只表示**已落盘且可复跑的行为证据**，不等于公式已逐符号对一手原文销案，也不等于在真实行情上有效。F1–F6 与 D1 六项均未闭。
- **主动纠偏**：此前对话里「purgedcv 通过 pyOpenSci 同行评审」的说法，本轮未取到 pyOpenSci 官方评审页，标**待核**，不作任何判定依据；purgedcv 的一手锚点改用官方 `CITATION.cff`（版本 1.0.4、发布日期 2026-12-02、Zenodo DOI 10.5281/zenodo.20312695、MIT、repo `eslazarev/purged-cross-validation`）。
- **主动纠偏**：PRUDEX-Compass 一手摘要逐字为「6 axes ... with a total of **17** measures」；TradeMaster 官方文档曾写「6 axes and 16 measures」。两处口径不一致，本文件以 arXiv 摘要 17 为准，16 标待核，不影响判定。

---

## 1. 九项方法逐项审计

### Method: Purged / Embargo CV

- Original paper: López de Prado, *Advances in Financial Machine Learning*, Wiley, Feb 2018, **ISBN 978-1-119-48208-6**；Wiley 官方书目页目录逐字给出「**7 Cross-Validation in Finance 103**」。已核（出版社书目页）。
- Official implementation: `purgedcv` 1.0.4（`pip install purgedcv` / conda-forge），sklearn 原生；提供 `purge`、`apply_embargo`、`WalkForwardSplit`、`PurgedKFold`、`PurgedGroupKFold`、`CombinatorialPurgedCV`、`audit_splitter`。已核（PyPI 页 + 官方 repo + CITATION.cff）。
- Problem addressed: 金融标签由未来窗口构造，训练/验证时间区间天然重叠；purging 删除标签区间与测试窗相交的训练样本，embargo 在测试窗后加隔离带阻断序列相关残余泄漏。
- Core assumptions: 观测可按 bar index / 时间戳全序；每条观测有明确 label 起止区间；embargo 长度以 bar 计足以覆盖自相关；切分不依赖测试期结果。
- Inputs: 带时间戳或标签区间的样本、`n_splits`、purge/embargo 长度、是否单向 walk-forward。
- Outputs: `(train_idx, test_idx)` 折叠序列；CPCV 额外给出可重组的回测路径；`audit_splitter` 给出逐折泄漏/重叠审计。
- Existing implementation in our project: D4 封板件已实现 Purged KFold + 单向 walk-forward 四路对拍、双时间戳 `pred/eval`、四冻结字段（`business_day` / `closed` 区间 / `leak.count=obs` / `embargo.unit=bar_index`）、CI 首条不变量 `leak_obs == |naive| - |kf0|`、AST oracle 独立性红线、`gate_integrity` 绊线、刺客金丝雀、M1/M2 自检。**功能面与 purgedcv 高度重合，属行为证据，非公式销案。**
- What our project does not cover: CPCV 回测路径重组与多路径聚合（purgedcv 原生支持）；与 sklearn `cross_val_score` 生态即插即用；Adaptive/Bagged CPCV 变体；F1–F6 逐符号销案。
- Potential gap: **无方法学缺口**。四冻结字段 + 不变量 + 变异电池是「实现审计与防错机制」，不是新统计方法；purgedcv 的 `audit_splitter` 已覆盖「切分器审计」这一功能，差别只在粒度。
- Evidence: Wiley 书目页（ISBN + ch.7）；purgedcv PyPI 组件清单逐字含 `PurgedKFold`、`CombinatorialPurgedCV`、`audit_splitter`；CITATION.cff 逐字写明「algorithms are due to Marcos Lopez de Prado (2018) and Bailey and Lopez de Prado (2012, 2014)」。Adaptive/Bagged CPCV 见第 6 节（出版社页已核、DOI 待核）。
- Verdict: **USE**（自研 splitter 止步；补 CPCV 路径重组直接接 purgedcv，属 EXTEND 的工程动作，不新增方法）。

  独立复核路径：`pip install purgedcv==1.0.4`，用同一组带 pred/eval 双时间戳的合成样本分别调 `PurgedKFold` / `audit_splitter` 与本项目 D4，比对索引集合与不变量；再取 Wiley 书目页核对 ch.7。若索引集合一致，「自研 splitter 有新意」即被否证。

### Method: CSCV / PBO

- Original paper: Bailey, Borwein, López de Prado, Zhu, *The Probability of Backtest Overfitting*, **Journal of Computational Finance 20(4), 2017, 39–69, DOI 10.21314/JCF.2016.322**。已核（LBNL eScholarship 官方 PDF 页给出期刊卷期与 DOI；Google Scholar 给出页码 39–69）。
- Official implementation: purgedcv `CombinatoriallySymmetricCV` + `probability_of_backtest_overfitting`（PyPI 原文：「CSCV: symmetric IS/OOS folds, **the PBO substrate**」）。已核。
- Problem addressed: 在 N 组配置中挑样本内最优者，其样本外排名常低于中位数；PBO 量化「样本内冠军在样本外跌破中位数」的概率，CSCV 用等长对称划分使 IS/OOS 夏普可比。
- Core assumptions: T×N 收益矩阵按同一时间轴对齐且已 purge；S 为偶数、子块等长；各列来自同一研究过程（否则 N 不代表真实试验数）；收益近似平稳使夏普可比。
- Inputs: T×N 收益矩阵、子块数 S。
- Outputs: λ（样本外相对排名）经验分布、PBO 标量、逐组合 IS/OOS 明细。
- Existing implementation in our project: `eval_smoke v1.1` 已有 CSCV S=4→S=16（6→12,870 组合）、PBO 行为路径、S8 构造性哨兵夹具（3 策略×T=4，手算期望 PBO=0.0，v1.0 错位版读 1.0）、kill ledger 双视图。**行为证据，非公式销案。**
- What our project does not cover: `effective_n_trials` 联动；小 S / 强序列相关下的 PBO 偏差修正；策略列高度相关时 PBO 低估的诊断。
- Potential gap: 无。2017 年定型方法，2026 年已有 MIT 许可的 sklearn 原生实现。
- Evidence: eScholarship 官方 PDF；purgedcv PyPI 组件清单；本项目 S8 哨兵只证明「实现错位可被构造性夹具抓到」，不证明方法缺口。
- Verdict: **USE**。

  独立复核路径：同一 T×N 合成矩阵（含一个注入的过拟合列）分别跑 purgedcv `probability_of_backtest_overfitting` 与本项目 PBO 路径，比对 λ 分布与 PBO 在 1e-6 容差；用 JCF 官方页核对 C(S,S/2) 组合枚举与 λ 定义。一致则本项目无方法增量。

### Method: Reality Check（White 2000）

- Original paper: Halbert White, *A Reality Check for Data Snooping*, **Econometrica 68(5), September 2000, 1097–1126, DOI 10.1111/1468-0262.00152**。已核（Wiley Online Library 官方页逐字给出卷期页码与 DOI）。
- Official implementation: **`arch.bootstrap.SPA`**（`arch` 官方 ReadTheDocs）逐字写明「Test of Superior Predictive Ability (SPA) of White and Hansen. **The SPA is also known as the Reality Check or Bootstrap Data Snooper**」，参数为 `benchmark` / `models` / `block_size`（缺省 √T）/ `reps` / `bootstrap='stationary'|'cbb'|'mbb'` / `studentize`，并给出 lower / consistent / upper 三种 p-value 的重中心化口径。已核。
- Problem addressed: 同时比较多个策略相对同一基准时，取最大统计量因数据窥探高估显著性；RC 用 stationary bootstrap 给出 max-statistic 临界值，控制「至少一个策略优于基准」的族级错误。
- Core assumptions: 收益差序列满足使 block bootstrap 有效的混合/平稳条件；基准固定外生；策略集合研究前确定；块长相对依赖长度足够大。
- Inputs: 策略相对基准的收益差矩阵、block length、bootstrap 次数、α。
- Outputs: RC 统计量、bootstrap p 值、是否拒绝「无策略优于基准」。
- Existing implementation in our project: `eval_smoke v1.1` 有 RC 行为路径 + stationary bootstrap 块长网格（ℓ=1/2/5/10/20）；无真数据回传（D1 六项未做）；S6 给出依赖长度判据（ρ=0.85 → 依赖长度≈6.7，ℓ≤5 反保守、ℓ≥10 逼近校准）。**行为证据。**
- What our project does not cover: 块长自动选择规则；RC 相对 SPA 的低功效诊断；与 DSR/PBO 的联合解释；`arch` 三种重中心化口径的对接。
- Potential gap: 无。方法 2000 年定型，且已有权威 Python 实现；本项目缺的是真数据与公式对拍，不是方法。
- Evidence: Wiley 官方页；`arch` 官方文档（含 White 2000 与 Hansen 2005 两条参考文献）；本项目 S6 块长读数只作行为证据。
- Verdict: **USE**。

  独立复核路径：在 Wiley 页核对 68(5):1097–1126 与 DOI；用 `arch.bootstrap.SPA(..., studentize=False)` 的三种 p-value 与本项目 RC 路径在同一合成矩阵上对拍；在 CRAN/Bioconductor 无需另找实现。数值一致则无缺口。

### Method: SPA Test（Hansen 2005）

- Original paper: Peter R. Hansen, *A Test for Superior Predictive Ability*, **JBES 23(4), 2005, 365–380, DOI 10.1198/073500105000000063**。已核（书目页 + Google Scholar 卷期页码 + DOI）。摘要逐字：「more powerful and less sensitive to poor and irrelevant alternatives... studentized test statistic... sample-dependent null distribution」。
- Official implementation: **`arch.bootstrap.SPA`**（同上，官方 ReadTheDocs）；`onlineFDR` 与 e-GAI 是另一条在线 FDR 线，不替代 SPA。已核。
- Problem addressed: RC 把劣于基准的策略也计入统计量分布导致功效偏低；SPA 用 studentized 统计量 + 样本依赖零分布，在控数据窥探同时提升功效。
- Core assumptions: 与 RC 同（block bootstrap 有效、基准外生、策略集合预设）；额外要求对「差策略」的重中心化不破坏 bootstrap 一致性；`studentize` 与 `nested` 影响有限样本 size。
- Inputs: 策略相对基准收益差矩阵、block length、reps、`studentize`、`nested`、α。
- Outputs: SPA 统计量、lower/consistent/upper 三种 p 值、`better_models()` 拒绝集。
- Existing implementation in our project: `eval_smoke v1.1` 有 SPA 行为路径（与 RC 同走 stationary bootstrap 块长网格）、C3 金丝雀（统计量符号翻转）与 C4（bootstrap 改 iid）；无公式级对拍、无真数据。**行为证据。**
- What our project does not cover: studentized / unstudentized 双口径区分；`nested` 方差估计；`c`（log(log t) 界）参数敏感性；与 RC 的功效对比实验。
- Potential gap: 无。
- Evidence: JBES 书目页 + `arch` 官方文档（逐字列出 White 2000 与 Hansen 2005、三种重中心化口径）。
- Verdict: **USE**。

  独立复核路径：在 tandfonline 的 JBES 23(4) 卷期页核对 DOI；用 `arch.bootstrap.SPA` 的 `studentize=True/False` 与本项目 SPA 路径对拍；检查 C3/C4 金丝雀是否只翻转对应检验（隔离性已在 21/21 内）。一致则无缺口。

### Method: DSR / PSR

- Original paper: Bailey & López de Prado, *The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality*, **JPM 40(5), 2014, 94–107; SSRN 2460551; DOI 10.2139/ssrn.2460551**。已核（SSRN 摘要页逐字给出卷期页码与 DOI）。
- Official implementation: purgedcv `probabilistic_sharpe_ratio`、`deflated_sharpe_ratio`、`deflated_sharpe_ratio_full`、`effective_n_trials`、`min_track_record_length`、`minimum_backtest_length`、`optuna_integration.TrialSharpeRecorder`。已核（PyPI 组件清单）。
- Problem addressed: 观测夏普是多次试验后的最大值，且收益非正态（偏度/峰度）使标准误低估；DSR 把试验次数 N、偏度、峰度、样本长度折进显著性概率；PSR 给出「真实 SR > 目标」的概率。
- Core assumptions: 收益近似 iid 或经块处理；**N 可被如实估计**（相关试验需 `effective_n_trials`）；偏度峰度可由样本稳定估计；试验之间独立同分布是朴素 N 有效的前提。
- Inputs: 观测 SR、样本长度、N（或 effective N）、偏度、峰度、目标 SR。
- Outputs: DSR / PSR 概率值；`DSRDiagnostics` 中间量。
- Existing implementation in our project: `eval_smoke v1.1` 有 DSR/PSR 行为路径、S4 双因子 2×2（Gap₁⟸N、Gap₂⟸矩，两轴正交；N=1 特判 SR₀=0 且 DSR≡PSR）、C1 金丝雀（喂 N=1）、kill ledger 双视图 `dsr_N / cscv_rows / sets_equal`。F1–F6 逐符号销案未做；`dsr_N` 来自 ledger 朴素计数，**未与 `effective_n_trials` 对拍**。**行为证据。**
- What our project does not cover: `effective_n_trials` 估计；非 iid 收益下 DSR 的 bootstrap 变体；DSR 与 e-process 证据的合并语义（见 H2）；Optuna 调参流与 `TrialSharpeRecorder` 对接。
- Potential gap: 无方法学缺口；`dsr_N` 与 `effective_n_trials` 的对拍是**正确性项**，不是新方法。
- Evidence: SSRN 页；purgedcv PyPI 同包列出 `deflated_sharpe_ratio` 与 `effective_n_trials`；本项目 S4 只证明「双因子正交」这一行为性质。
- Verdict: **USE**。

  独立复核路径：用 purgedcv `deflated_sharpe_ratio` 对 ledger 中同一组 (SR, T, N, skew, kurt) 复算；再对相关试验序列跑 `effective_n_trials` 核对 N 口径。**方向（v1.1 修正）**：按 SR₀ ≈ σ_SR·[(1−γ)Φ⁻¹(1−1/N) + γΦ⁻¹(1−1/(Ne))]（第二轮审查给出，与本项目 F2 待核清单一致），N 增大 → 随机最优基准 SR₀ 抬高 → PSR(SR₀) 下降 → **DSR 更保守**；**低估 N 才使 DSR 偏乐观**。公式本身仍属 F2 待核，此处仅取单调性方向，不作公式销案。故朴素计数高估 N 的风险是过度保守与功效损失，低估 N 的风险是假阳性；两者均为必须修的正确性问题，不是研究问题。

### Method: e-BH

- Original paper: Wang & Ramdas, *False discovery rate control with e-values*, **arXiv:2009.02824**（v5, Dec 2021）。摘要逐字：「the e-BH procedure controls the FDR at the desired level — **with no correction — for any dependence structure** between the e-values」。已核。
- Official implementation: 作者公开仓库「e-BH」（Ruodu Wang / Aaditya Ramdas，含 R codes for multi-armed bandit、correlated z-tests、CoinGecko 数据与结果表）；仓库完整 URL 本次未解析出，**标待核**。`onlineFDR`（Bioconductor，DOI 10.18129/B9.bioc.onlineFDR）覆盖 LORD++/SAFFRON 在线 FDR，是相邻但不同的线。
- Problem addressed: 传统 BH 在 p 值独立或 PRDS 下才有 FDR 保证；金融多策略回测中策略高度相关（同源数据、共用特征），e-BH 在任意依赖下无修正控 FDR。
- Core assumptions: 每个假设输入是合法 e-value（H0 下 E[e]≤1）；e-value 构造须在**当时 filtration** 下有效；停止时刻与全局/局部 filtration 一致（见 arXiv:2502.08539）。
- Inputs: 每策略一个 e-value（或 e-process 某时刻取值）、目标 FDR α。
- Outputs: 拒绝集。
- Existing implementation in our project: **未实现**。kill ledger 多策略判定走 DSR/PBO/RC/SPA 的 p 值型路径，无 e-value 通道。
- What our project does not cover: 从回测收益构造合法 e-value；e-BH 拒绝集；stopped e-BH 的 local/global filtration 检查；在线 FDR（e-GAI / e-LOND / e-SAFFRON）。
- Potential gap: 不是「e-BH 本身缺」，是「本项目缺 e-BH 通道」。生态已成熟，接进来属适配。
- Evidence: arXiv:2009.02824 摘要；arXiv:2502.08539 指出 e-BH 与 e-process 联用时的全局/局部 filtration 陷阱；arXiv:2506.01452（e-GAI，提出 e-LORD / e-SAFFRON，任意依赖下 online FDR 且动态分配检验水平）；Bioconductor `onlineFDR` 官方页。
- Verdict: **EXTEND**（接现成 e-BH / stopped e-BH / onlineFDR，先查 filtration 条件；不新造多重检验方法）。

  独立复核路径：构造 N 个相关策略（部分纯噪声），为每个策略构造已知合法的 e-value，10,000 次重复比较 BH(p) 与 e-BH 的实测 FDR；再按 arXiv:2502.08539 的 causal condition 逐条检查本项目多策略流是否 local=global。若不满足，「每步重跑 e-BH」写法无效，应改全局停止规则而非发新论文。

### Method: Betting / e-process

- Original paper: Waudby-Smith & Ramdas, *Estimating means of bounded random variables by betting*, **arXiv:2010.09686**（JRSSB **86(1)**, published 2023-02-16；NSF PAR 页给出卷期）；理论基础 Howard, Ramdas, McAuliffe, Sekhon, *Time-uniform, nonparametric, nonasymptotic confidence sequences*, **arXiv:1810.08240**（摘要逐字：「uniformly valid over an unbounded time horizon」）。已核。
- Official implementation: `confseq`（Steve Howard，PyPI 0.0.11，含 `betting.py` / `predmix.py` / `conjmix_bounded.py`，Home-Page `github.com/gostevehoward/confseq`）——经 Wheelodex 元数据指向，官方 repo 页**标待核**。e-BH 作者仓库、onlineFDR 为相邻实现。
- Problem addressed: 固定样本 p 值不允许「看着数据决定何时停」；betting/e-process 把证据做成非负超鞅，配 Ville 不等式可在任意数据依赖停止时刻保持 Type-I 控制，并给出 time-uniform 置信序列。
- Core assumptions: 观测有界（betting CS 原始形式）或满足 sub-Gaussian / Bernstein 条件；下注规则是**过去**的可测函数；停止时域相对同一 filtration；厚尾收益必须 clip（clip 改变被检验对象，须预注册并做敏感性）。
- Inputs: 逐期收益流（有界或裁剪）、下注/财富更新规则、α。
- Outputs: e-process 轨迹、财富过程、time-uniform CS、任意时刻可停止的拒绝决定。
- Existing implementation in our project: **未实现 e-process**。已有 append-only kill ledger 与固定样本路径；ledger 形态具备，但上面跑的不是超鞅。
- What our project does not cover: e-process 构造与财富更新；Ville 型 anytime-valid 阈值；与 e-BH / stopped e-BH 组合；与 purged/embargo 切分器的 filtration 对齐（H1）。
- Potential gap: **「把 e-process 接进金融风险度量回测」已被先行占据**，arXiv:2610.09339（sequential resetting）用 e-value + test supermartingale 给出 anytime-valid FDR 界并明确列出 financial backtesting 应用，arXiv:2609.05089（On E-Backtesting）给出风险度量回测的 e-process 与样本量确定；arXiv:2502.08539 已形式化 stopped e-BH 的 filtration 条件。**适用范围（v1.1 收窄）**：第二轮审查指出，2610.09339 的金融示例聚焦**序贯区间发现 / 风险预测模型在特定时期低估损失**，2609.05089 聚焦**风险度量回测**；二者都不等于「一般多策略回测的跨策略 filtration 对齐」，也不覆盖全部金融策略评估问题（实验段原文范围**待核**）。它们压缩了本方向的创新空间，但**不自动解决 H1**，更不能据此宣称「整个金融策略评估领域已被覆盖」。剩的是「按条件接进来」的适配层。
- Evidence: arXiv:2010.09686 / 1810.08240 摘要；arXiv:2610.09339 摘要逐字含「applications ... to **financial backtesting**」；arXiv:2609.05089（test supermartingale、Ville 不等式、`α_obs`、betting process 优化 e-power）；arXiv:2502.08539 摘要逐字：「each stopped e-process is an e-value only for stopping times in its own local filtration, but the se-BH procedure employs a stopping time with respect to a global filtration. This can cause information to leak across time」。
- Verdict: **EXTEND**。边界：若声称「提出面向金融风险度量回测的序贯检验」，会被 2610.09339 / 2609.05089 先行占据；但它们先行的是**风险度量/区间发现**这一支，不是一般多策略回测（见 H1 形式化部分）。本版不因此新增 GAP。

  独立复核路径：读 2610.09339 的 financial backtesting 实验段，逐字核对其对象是风险度量回测还是多策略回测（**本项待核**）；读 2502.08539 的 causal condition，逐条检查本项目 ledger 各流 filtration（重点：全局停止时刻是否读了其他流的已实现信息——若是，`M^i_{τ^G}` 不再是合法 e-value，se-BH 失效）；H0 纯噪声合成流跑 10,000 次检验随时停止下误拒率 ≤α。不满足时正确做法是改停止规则，不是发新论文。

### Method: RLiable

- Original paper: Agarwal, Schwarzer, Castro, Courville, Bellemare, *Deep Reinforcement Learning at the Edge of the Statistical Precipice*, **arXiv:2108.13264**, NeurIPS 2021。摘要/官方页主张 interval estimates、performance profiles、IQM。已核（arXiv 编号 + 官方 repo README）。
- Official implementation: **`github.com/google-research/rliable`**（README 逐字列出 Stratified Bootstrap CIs、Performance Profiles、IQM、Optimality Gap、Probability of Improvement、`reps=50000` 用法）。已核。「NeurIPS 2021 Outstanding Paper Award」经二手页转录，**标待核**（不影响判定）。
- Problem addressed: RL 用少量种子报点估计会系统性误判算法优劣；rliable 把种子间方差纳入结论。
- Core assumptions: 各 run 可交换/近独立；任务集合代表目标分布；分层 bootstrap 按任务重采样（跨任务独立）；**不处理单条回测内的时序自相关**。
- Inputs: 算法×任务×种子回报矩阵（金融场景即 策略×市场/时期×种子 的 SR/收益矩阵）。
- Outputs: IQM ± CI、median ± CI、performance profile、P(A>B)、optimality gap、sample efficiency curve。
- Existing implementation in our project: **未实现多种子聚合层**。`eval_smoke` 是单种子确定性行为路径；D4 比的是切分器不是策略排序。
- What our project does not cover: 多种子训练/评估；IQM 与 stratified bootstrap CI；performance profile；跨任务（跨时间/跨资产/市场状态）聚合报告。
- Potential gap: **聚合统计量层无方法缺口**，但不能据此推出「跨时间/跨资产泛化已解决」（v1.1 降级）。RLiable 估计的是**给定实验设计下**的统计不确定性：它把是否对 task 维度重采样作为显式选项，不自动解决金融时序自相关、时间窗口间依赖、市场结构变化、训练/测试时间泄漏、跨资产结果的统计代表性；也不替研究者设计合理的金融任务总体。PRUDEX-Compass（arXiv:2302.00586，作者一手 PDF `personal.ntu.edu.sg/boan/papers/TMLR23-PRUDEX.pdf`）给出金融 RL 专用 **6 轴 17 度量**，Universality 轴包含国家/资产类型/时间尺度，但需区分「**评价维度**」「**具体指标**」「**实际实验是否报告了这些指标**」三层：它是系统化评价框架，**不是证明跨市场泛化成立的统计检验**。二者均为「评价工具或条件性方法存在，金融有效性待验证」，属验证项，不新增 GAP。
- Evidence: rliable 官方 README（分层 bootstrap 按任务重采样为显式选项）；arXiv:2302.00586 摘要逐字「6 axes ... with a total of 17 measures」；NTU 作者 PDF 摘要（4 个真实市场数据集、8 个 FinRL 方法、可视化工具公开）。
- Verdict: **USE，缩小覆盖表结论**（仅聚合统计层可复用；金融任务设计与外推有效性须独立验证，不是统计方法缺口）。

  独立复核路径：用 rliable 官方 notebook 对「策略×时期×种子」矩阵算 IQM CI，与手算分层 bootstrap 比对；在 arXiv:2302.00586 核对 6 轴 17 度量与 Universality 定义，并核对论文实际报告了哪些指标；显式检查：rliable 的 task 重采样是否处理了单条回测内的自相关（答案：否）。若只复用了聚合工具而未设计金融任务总体，则「跨时间/跨资产泛化已完整覆盖」的主张被否证——**但这否证的是覆盖度措辞，不构成新方法缺口**。

### Method: FinRL-Meta / FinRL Contests

- Original paper: **FinRL-Meta**, Liu et al., *FinRL-Meta: Market Environments and Benchmarks for Data-Driven Financial Reinforcement Learning*, **arXiv:2211.03107**, NeurIPS 2022 Datasets & Benchmarks。已核官方 proceedings PDF（`papers.nips.cc` hash `0bf54b80686d2c4dc0808c2e98d430f7`）：摘要逐字三挑战为「low signal-to-noise ratio of financial data, **survivorship bias of historical data**, and **backtesting overfitting**」。配套期刊版 DOI 10.1007/s10994-023-06511-w（Machine Learning 113(5), 2024: 2795–2839），经书目转录，**标待核**。
- Official implementation: `github.com/AI4Finance-Foundation/FinRL-Meta`（arXiv 摘要页给出 repo 链接）。**FinRL Contests** 一手论文 **arXiv:2504.02281**（2025-04-03，*FinRL Contests: Benchmarking Data-driven Financial Reinforcement Learning Agents*）：摘要逐字给出 2023–2025 系列、200+ participants / 100+ institutions / 20+ countries、任务含 stock trading / order execution / crypto trading / **LLM-engineered signals**，并明写「task formulations, data curation pipelines, environment implementations, **evaluation protocols**」。已核（arXiv 一手页）；ICAIF 官方 proceedings 条目**待核**。
- Problem addressed: 金融 RL 缺统一、无幸存者偏差、可复现的数据—环境—评测流水线；Contests 把统一评测协议做成公开竞赛规则（含提交截止后收集 OOS 数据、滚动窗口 paper trading、防未来泄漏）。
- Core assumptions: 数据层已处理退市/幸存者偏差；交易成本、滑点、可执行性显式固定；评测在留出期；同环境与同种子集合下比较。
- Inputs: 市场数据（含已退市标的）、环境配置、算法与超参、训练/验证/测试期划分。
- Outputs: 统一口径回测指标、排行榜、可复现配置。
- Existing implementation in our project: **无**。本项目刻意不接数据、不训练 agent，只在评测统计层工作；D4 的双时间戳/闭区间检查在语义上对应「数据—环境时间对齐」，但不是其环境实现。
- What our project does not cover: 数据层幸存者偏差处理；RL 环境（订单执行、成本模型）；Contests 式统一评测协议与提交校验；跨市场/跨时期基准集。
- Potential gap: 本项目与 FinRL-Meta 是**互补分层**（在其评测层之下做统计有效性门禁），不是竞争。可做的增量是「把 D4 泄漏门禁作为环境前置校验钩子」，属工程整合。
- Evidence: NeurIPS 2022 官方 PDF；arXiv:2504.02281 摘要；arXiv:2505.07078（FINSABER，一手摘要页：更长窗口 + 100+ symbols 的系统回测显示此前 LLM 优势显著劣化，明确点名 survivorship 与 data-snooping biases）——这是「现有报告不可信」的已发表反例，但**不是方法缺口**。
- Verdict: **EXTEND**（接入其数据/环境/评测协议，不重建基准）。

  独立复核路径：在 NeurIPS proceedings 页核对收录；在 arXiv:2504.02281 核对 evaluation protocols 原文；在 dl.acm.org 的 ICAIF 2023/2024 proceedings 检索 FinRL Contest 条目；若协议已含留出期与统一成本，本项目门禁只能作为实现加固，不构成新基准。

---

## 2. 总覆盖表

> 「尚未验证 / 尚未建立」**只代表本项目尚未完成证据核查或真数据回传，不代表别人没有解决**。凡生态已成熟者，判断列一律给 USE / EXTEND 并注明「直接接入」。

| 研究能力 | 现有方法覆盖程度 | 本项目现状 | 初步判断 |
|---|---|---|---|
| 时间序列防泄漏 | 完整：purgedcv `PurgedKFold` / `apply_embargo` / `CombinatorialPurgedCV` / `audit_splitter`；AFML ch.7 为原始出处 | 已有部分实现（D4 封板件，行为证据） | **USE**：自研 splitter 止步；补 CPCV 路径重组走 EXTEND 工程动作 |
| 多重检验 | 完整：e-BH 任意依赖控 FDR；`arch.bootstrap.SPA` 覆盖 RC/SPA；onlineFDR（Bioconductor）覆盖 LORD++/SAFFRON；e-GAI 覆盖在线 FDR | 已有部分实现（DSR/RC/SPA 行为路径，无 e-value 通道） | **EXTEND**：接现成实现，先查 stopped e-BH 的 filtration 条件 |
| 回测过拟合检测 | 完整：CSCV/PBO + DSR + `effective_n_trials` 同包覆盖（purgedcv 1.0.4） | 已有部分实现（CSCV S=4→16、PBO/DSR 路径、S8 哨兵） | **USE**：公式对拍后销案，不新增方法 |
| 跨时间泛化 | **评价工具存在，金融有效性待验证**：rliable 分层 CI / performance profile（给定实验设计下的不确定性）；PRUDEX Universality 维度；FinRL Contests 留出期协议；FINSABER 滚动窗口复现。均不自动处理时序自相关、窗口间依赖、市场结构变化与训练/测试泄漏 | 尚未验证（无跨时期真数据回传，D1 六项未做） | **USE（仅聚合统计层）+ 验证项**：补真数据与任务总体设计，判 GAP 不成立 |
| 跨资产泛化 | **评价视角存在，非统计保证**：rliable 跨任务聚合；PRUDEX Universality/Diversity（维度 ≠ 实际报告的指标 ≠ 泛化成立的检验）；FINSABER 100+ symbols；FinRL-Meta 动态 universe | 尚未建立（无跨资产任务矩阵） | **USE（评估层）+ EXTEND**（接入 FinRL-Meta 数据层）；跨资产统计代表性待验证 |
| 市场状态变化 | **条件性方法存在**：FINSABER bull/bear/sideways 分层；Adaptive/Bagged CPCV（ScienceDirect 官方页，DOI 待核）；conformal 的 distribution-shift 扩展（需重新审查交换性条件）；TradeMaster 市场状态标注 | 尚未验证（无状态切分与状态条件化读数） | **EXTEND**：状态作为「任务」分层报告，不自研检测法；覆盖保证须按状态条件单独验 |
| 预测到决策的价值转化 | **方法存在，金融链路未验证**：SPO / SPO+ 决策损失与 Fisher 一致性（arXiv:1710.08005，含 portfolio optimization 实验）；FinRL 决策层环境。「有决策损失」≠「金融 RL 的 reward→决策价值转化已建立」 | 尚未建立（本项目停在回测统计层） | **USE（方法现成）+ 验证项**：若要转化直接接 DFL/SPO，不判 GAP |
| 预测能力可信域 | **条件性方法存在**：conformal prediction 在 **i.i.d./exchangeability** 下的无分布假设非渐近边际覆盖（arXiv:2107.07511，文中列 distribution shift / time series 扩展）；time-uniform CS（arXiv:1810.08240）。基础覆盖定理的条件在金融时间依赖与结构漂移下须重新审查 | 尚未建立（无预测区间 / 置信序列输出） | **USE（接现成方法）+ 验证项**：接 conformal + betting CS 时须声明所用覆盖类型，不判 GAP |

> **conformal 覆盖的四层必须分开（v1.1 新增）**：① 标准交换性条件下的**边际覆盖**；② covariate shift 下的**加权覆盖**；③ 时间序列依赖下的覆盖；④ 非平稳环境下的**在线/自适应覆盖**。四者不能统称「conformal 已覆盖」。金融市场的时序依赖与分布漂移恰好落在 ③④，基础定理不直接搬到。

**读表结论（范围限定）**：**在这份覆盖清单及其已核查证据范围内**，八行**没有一行满足 GAP 判定条件**（「找到现有方法没有解决的问题，并有文献或实验依据」）。五行 USE、三行 EXTEND；RLiable / PRUDEX / conformal / SPO 四行的「完整覆盖」措辞按第二轮审查降级为「评价工具或条件性方法存在，金融有效性待验证」。把 EXTEND 包装成「新方法」正是停止规则②要拦的情况；把「本清单内零 GAP」写成「领域内零 GAP」同样是越权结论。

---

## 3. 三条停止规则（原文，不得临时修改）

①如果现有方法已经完整覆盖研究问题，不重复开发。

②如果只剩接口整合、工程封装，就把项目定位为评估工具，不宣称方法创新。

③只有发现明确缺口，并能写出可证伪的研究假设，才进入下一阶段。

**逐条对照本轮结果**

- 规则①命中：Purged/Embargo CV、CSCV/PBO、RC、SPA、DSR/PSR、RLiable 六项。purgedcv 单包覆盖切分 + CPCV + CSCV + PBO + DSR + `effective_n_trials` + `audit_splitter`；`arch.bootstrap.SPA` 单类覆盖 RC 与 SPA；继续自研属违反规则①。
- 规则②命中：全部 EXTEND 项（e-BH / stopped e-BH / onlineFDR 接入、e-process 接入、FinRL-Meta 钩子、rliable + PRUDEX 报告层、conformal / SPO 接入）。产物是「更可靠的评估流水线」，正确定位是**评估工具 / 基准适配层**；论文形态最多 benchmark/tool 类，且须明确致谢与对比现成包，不得写成方法创新。
- 规则③**未满足**：第 4 节唯一保留的候选 H1 标 UNCERTAIN，反例本轮只给构造、未实测（用户约束「先不要扩展代码」），缺 filtration 审计实测与对 arXiv:2610.09339 **适用范围**的正面对比；H2 已按第二轮审查降级为口径一致性检查，不再是研究假设。**因此不进入下一阶段，不进入模型训练。**

### 3.1 第二轮审查裁定表（v1.1 照收，不改写）

| 审查对象 | 判定 | 处理 |
|---|---|---|
| Purged / Embargo CV | 方法重复风险成立 | USE |
| CSCV / PBO | 方法重复风险成立 | USE |
| RC / SPA | 现成实现覆盖主要检验 | USE |
| DSR / PSR | 方法重复风险成立，但 N 口径要核对 | USE（v1.1 已修方向） |
| e-BH | 已有方法可接入，filtration 要检查 | EXTEND |
| Betting / e-process | 已有方法可接入，不能宣称原创 | EXTEND（2610 范围已收窄） |
| RLiable | 聚合统计可复用，金融任务设计未解决 | USE，缩小覆盖表结论 |
| FinRL-Meta / Contests | 数据环境和基准可复用 | EXTEND |
| PRUDEX / Conformal / SPO | 评价框架或方法存在，不等于金融可信域已验证 | 修正总表措辞（已办） |
| H1 | 理论问题成立，反例链条未建立 | UNCERTAIN，保留待证伪 |
| H2 | 方向性错误，检验对象不一致 | **降级重写**（已办） |

> 项目定位（第二轮裁决，未推翻）：**金融回测统计有效性评估工具 / 现成方法的严格适配、实现审计与证据验收层**。研究创新性：尚未证明方法创新。模型训练：暂不启动。API：暂不接入。

---

## 4. 候选研究缺口与降级检查项

> 本节保留**一个候选（H1，UNCERTAIN）**与**一项降级后的正确性/语义一致性检查（原 H2）**，**均不构成已确认 GAP**。按铁律，GAP 必须有论文、官方实现或可复现反例支持；H1 当前支撑是「现成方法的适用条件在本项目结构下未被验证」，属 UNCERTAIN；原 H2 因 N 方向错误与检验对象不一致，按第二轮审查**降级重写，不再作为研究假设**。
> **本轮不执行反例**：用户明确「先不要扩展代码」，故只给可复现步骤与预期读数，不写脚本、不跑数。反例未实测 ⇒ H1 不能升 GAP ⇒ 停止规则③门槛未过。

### 候选 H1（主）：多策略回测全局停时与本流 filtration 的对齐（v1.8，外部随机源封堵修订）

> **验收状态**：第九轮——文件身份与交付记录通过；D 节生成关系主体通过；D-IND 独立性推导条件成立，外部随机源漏洞已按第九轮建议以 **D-0′（方案 A）** 模型级封堵（待验收方复核）；其他流 D-F1 假设验证**待核**；ledger 实现级机器检查**未执行**（checker 为独立交付物，产出供验收方独立复核）；**H1 最终研究价值仍不通过——V2（原始计划实验 B）已跑但判据错位：2153 次实验中 e-BH 拒绝从未触发（阈值 `1/α=20` vs `M_τ≈1.09`），实际检验的是「财富能否达 e-BH 阈值」而非「停止规则是否破坏 FDR」（`h1_findings.md` 在案），拒绝可实际触发的有效主检验未完成**，整份文件暂不签字。本版按第九轮只补外部随机源封堵；实验代际统一账本见 `03_EXPERIMENTS/h1/H1_STATUS_LEDGER.md`。

#### A. 创新性收窄（第五轮：通过，保持口径）

一般性机制不得再当创新：2502.08539 已正式区分 local/global filtration、给出 causal condition、双流反例、global e-process 与 stopped e-BH 的关系，并讨论异步数据流与时间索引错位；该工作后续发表于 *Statistics & Probability Letters*，**不是尚未正式发表的边缘预印本**（期刊页逐字**待核**）。

**金融字段存在 ≠ 概率结构变化**（第四轮要求，保留）。`pred_time`、`eval_time`、purge/embargo 必须最终**映射到随机变量、信息集与条件分布**；在此之前它们只是索引与数据语义，**不能据此宣称 GAP**。A 节不得把「金融场景也可能有跨期依赖」写成创新本身；唯一可研究的三问（时间戳/异步评估/ledger 是否形成条件之外的信息依赖、是否改变条件期望或停止后期望、现有方法能否适配）维持 v1.3 原文。

#### B. 有边界的研究假设（第六轮：判定规则对应 `Δ_min`）

确定性停止时间反例保留：它准确否定了 `¬causal condition ⇒ FDR>α`。三层**互不等价**，写死：

1. causal condition 不成立 → **理论保证不能直接援引**；
2. stopped e-value 无效 → **某个具体停止后随机变量期望 > 1**；
3. FDR 超标 → **指定多流实验的实际错误发现率 > α**。

v1.3 的实验问句保留，并补**预注册备择效应**：

```
H_0^MC : FDR ≤ α
H_1^MC : FDR ≥ α + Δ_min        （Δ_min = 预先规定的最小有意义超标幅度）
Δ      := FDR − α                （效应量，入模拟样本量规划）
```

**第六轮修正（预注册不是装饰）**：正式主判据必须对应 `H_1^MC`，即单侧置信下界 `> α + Δ_min` 才支持「达到预注册的实质性超标备择」；仅 `下界 > α` 只能作辅助判断「存在小幅超标」，**不得替代主假设检验**。`Δ_min` 在正式实验前写死，不许事后调。

**样本量规划边界（第六轮要求）**：固定主实验重复次数 `N` 前，按 `α`、`δ`、`Δ_min`、**预注册目标功效 `1−β`**（或等价 `β`）与主配置确定 `N`；`β` / `1−β` 同属预注册条件，不许看到结果后补。用途：避免「模拟 FDR 比 α 高一点点」在「实质性失控」与「有限重复微小偏差」之间含混。


#### C. 形式化定义（第五轮：C3 阻断项修，C1/C5 补边界）

- `F_t^{local,i} = σ(策略 i 截至 t 可获得的信息)`；`F_t^{global} = σ(∪_i F_t^{local,i}, ledger 截至 t 已产生且对当前决策可用的累计信息)`。
- **C1（补）**：两族 filtration **本身递增**（`F_t ⊆ F_{t+1}`）；ledger 历史按**截至 t 的累计信息**定义，不得含未来结果。判断 `τ^G` 是否为第 i 流本地停时，逐 t 检查 `{τ^G ≤ t} ∈ F_t^{local,i}`；仅「对终端 σ-代数可测」不够。
- **C3 财富过程（修）**：

  ```
  M_0^i = 1,   M_{t+1}^i = M_t^i · (1 + λ_{t+1}^i · X_{t+1}^i)
  ```

  条件：① `λ_{t+1}^i` 为 `F_t^{local,i}`-可测；② **`λ_{t+1}^i ≥ 0` 几乎处处（新增）**；③ `1 + λX ≥ 0` 几乎处处（保证财富非负）；④ `X` 有界；⑤ H0 下 `E[X_{t+1}^i | F_t^{local,i}] ≤ 0`。

  **为什么必须加 ②（第五轮给出的反例，逐字落档）**：

  ```
  E[M_{t+1}|F_t] = M_t·(1 + λ·E[X|F_t])
  E[X] = −0.1, λ = −0.5  →  1 + λE[X] = 1.05 > 1
  ```

  `λ<0` 乘非正条件均值会**反转不等式**，财富反而有正条件漂移。采用「限制 `λ≥0` + 保留 H0 条件均值约束」这一更易审计的修法（第五轮建议的第一条）。`X` 与收益流的映射须写死。

- **C5（补）**：非负超鞅、初值 1 下由可选停止 / Fatou 得 `E[M_{τ^i}^i] ≤ 1`；若允许无限停时，定义 `M_∞ := liminf_{t→∞} M_t`，并**明确 `τ=∞` 时 `M_τ := M_∞`**——不能只定义极限而不定义停止后变量。Ville：`P(∃t: M_t^i ≥ 1/α) ≤ α`。
- **C2（保留）**：(4a) 只须 `P(E[M_{t+1}^i|F_t^{global}] > M_t^i) > 0`（正概率事件上违反几乎处处条件），不写处处严格大于；(4a) ≠ (4b) `E[M_{τ^G}^i]>1`；前者不自动推出后者。
- **C4（保留）**：ledger 是自然联合 filtration 的**适应过程**，不得塞未来停止结果或事后审计记录。
- **三个概念分层（保留）**：时间语义 / 索引运算 / 信息集，区间重叠不自动推出 filtration 错配。
- **第五步独立（保留）**：2502.08539 双流反例 `E[M¹_τ]=1.25>1` 却仍 `P(M¹_τ≥1/α)≤α`；e-BH 等价于对倒数 p-value 用 BH，FDR 膨胀最坏量级 `1+½+...+1/G`，但「可能」不是「本构造必然」。(4b) 之后须**独立**实测 FDR（实验段逐字**待核**）。

#### D. 跨期概率模型 + 单流反例（第六轮：参数范围与 filtration 完整定义）

**模型与参数范围（第六轮阻断项 2）**：

```
ρ ∈ (0,1)                                   # 新增：直接钉死
c = ρ / (ρ + √(1−ρ²))
d = √(1−ρ²) / (ρ + √(1−ρ²))
B_t      = Z_t
A_{t+1}  = c·Z_t + d·ε_{t+1}
```

`{Z_t}` 与 `{ε_t}` 为**两组跨时间 iid、相互独立**的 Rademacher 序列。`ρ∈(0,1)` ⇒ 分母 `ρ+√(1−ρ²)>0`、`c>0`、`d>0`、`c+d=1`（也可直接规定 `c,d>0,c+d=1` 作为等价边界；本文采用 `ρ∈(0,1)`）。由此

```
|A_{t+1}| ≤ c·|Z_t| + d·|ε_{t+1}| = c + d = 1
M_1 = 1 + ½·A_1 ≥ 1 − ½ = 1/2 > 0
```

**为什么不能只写 `c>0`（第六轮反例照收）**：若 `ρ<0`，分母可为负，可能出现 `c>0` 但 `d<0` 且 `|c|+|d|>1`；此时 `c+d=1` 仍成立，却**不能**推出 `|A_1|≤1` 与财富非负。v1.4 只保留 `c>0` 不足，故本版补 `ρ∈(0,1)`。

**filtration 完整生成关系（第六轮要求）**：令 `G_0 := F_0^{local,A}` 为 A 流初始信息，正式假设 `G_0` **独立于整组 `{Z_t}_{t≥0}` 与 `{ε_t}_{t≥1}`**（尤其不含 `Z_0`）。定义

```
F_0^{local,A} = G_0
F_t^{local,A} = σ(G_0, A_1, …, A_t)                       (t ≥ 1)
F_t^{global}  = σ( ∪_i F_t^{local,i}, Z_0, …, Z_t, ledger_t )
```

**全局 filtration 封闭性（第八轮要求：生成关系与独立性，两步缺一不可）**

第八轮阻断（照收，v1.5 原论证如实降级）：v1.5 由「`F_t^{global}` 不显式含
`ε_{t+1}`」直接写 `E[ε_{t+1}|F_t^{global}]=0`——**该推理不成立**。信息集不显式
包含一个随机变量，不等于与它独立；若其他策略流的历史或某 ledger 字段与
`ε_{t+1}` 相关，条件期望非零，原推导即失效。本版以两步封闭，不再依赖
「不显式包含」式论证。记号约定：`ε_{t+1} := ε_{t+1}^A`（A 流创新项），其余流
同理加流标号。

**第一步（生成关系）：显式给出整个多流系统的信息生成过程。**

先钉死系统的全部随机源（除此之外不存在其他随机源）：

```
全部随机性  :=  ( G_0^*,  {ε_s^i : i ∈ 全部流, s ≥ 1},  {Z_s : s ≥ 0} )

H_t  :=  σ( G_0^*,  {ε_s^i : 1 ≤ s ≤ t, i ∈ 全部流},  Z_0, …, Z_t )

G_0^* := σ( ∪_i F_0^{local,i} )        # 全部流的初始信息（含 G_0 := F_0^{local,A}）
```

（`H_t` 随 t 单调递增由构造直接可见——生成集随 t 只增不减；C1 的递增性
约束的是 F 族本身，此处引用其纪律、不依赖其结论。）

**D-F1（全流信息生成约束）**：对每条流 `i` 与每个 `t`，

```
F_t^{local,i}  ⊆  σ( G_0^*,  {ε_s^j : 1 ≤ s ≤ t, j ∈ 全部流},  {Z_s : 0 ≤ s ≤ t} )  ⊆  H_t
```

即：**任何一条流在 t 及之前可观测的一切，只由（全部流的）初始信息、截至 t
的各流创新项、截至当期的全局 bets 生成**——同期 bet `Z_t` 允许进入本地历史
（放宽不伤结论：全部 Z 与任何 ε 独立，见 D-0）；除此之外的任何信息源（未来
创新项、未来 bets、外部随机性——清单外随机源由 D-0′ 整体排除）都不进入
任何流的本地历史。**两条流的地位
如实分级**：

- A 流：由构造直接验证——`A_s = c·Z_{s−1} + d·ε_s (s ≤ t)` ⇒
  `F_t^{local,A} = σ(G_0, A_1, …, A_t) ⊆ σ(G_0^*, {ε_s^j : s ≤ t}, Z_0..Z_t) ⊆ H_t`；
- 其他流：D 节只构造了 A 流，故对其余流 **D-F1 以公理地位引入**（D-F1(ii)），
  并给可构造的充分实例——同构 Rademacher 流 `B_{t+1} = c′·Z_t + d′·ε_{t+1}^B`
  （ρ′∈(0,1)）即满足 D-F1（与 A 流同理）；实验段须**逐流机器核验** D-F1
  （当前未执行，标待核）。

**D-F2（ledger 无前视，从自然语言升级为可测性条件）**：`ledger_t` 的**每个
字段**都是**确定性记账函数**，其输入全部落在 `σ(∪_j F_s^{local,j}, Z_0..Z_s)`
内（s 为该字段记账时刻）——注意用**联合**可测性而非单流可测性：跨流联合
决策（全局停时 `τ^G`、实验 A 的触发时刻 `t*_A`、e-BH 拒绝集）不对任何单流
可测，但都是全部流历史与全局 bets 的确定性函数。逐字段归纳：**基例**——
`ledger_0` 的字段输入落在 `σ(∪_j F_0^{local,j}, Z_0) = H_0` 内；**归纳步**——
`ledger_t = ledger_{t−1} ∪ 新增字段`，每个新增字段的输入落在
`σ(∪_j F_t^{local,j}, Z_0..Z_t) ⊆ H_t` 内，且 `ledger_{t−1}` 对 `H_{t−1} ⊆ H_t`
可测，故 `ledger_t` 对 `H_t` 可测。ledger 字段的合法输入只有：决策时刻、
决策流/联合决策标识、该决策依据的当期可测量——**禁止**以任何 t 之后的
抽样（含 `ε_{t+1}`）为输入。

**第二步（独立性公理）：**

**D-0（随机源独立性，本节模型的显式公理）**：三组随机源
`( G_0^*,  {ε_s^i : i ∈ 全部流, s ≥ 1},  {Z_s : s ≥ 0} )` **相互独立**：
① 创新项阵列 `{ε_s^i}` 整体相互独立（跨流、跨期皆独立）；
② `G_0^* ⟂ {Z_s}_{s≥0}`；
③ `{ε_s^i}` 整体 ⟂ `( G_0^*, {Z_s}_{s≥0} )`。
此公理统一承担 v1.5 原 `G_0` 独立性假设（`G_0 ⊆ G_0^*`，子 σ-域继承独立
性，故原假设由 D-0 蕴含，本版起不再单列）。

由 D-0①③，对每条流 `i` 与每个 `t`：`ε_{t+1}^i ⟂ H_t`——`H_t` 恰由独立三组的
**其余部分**生成。

**D-0′（随机源封闭性——第九轮要求的模型级封堵，方案 A）**：不存在上述清单
之外的随机源。每个 t 的停止决策（`τ^G`、`t*_A`、e-BH 拒绝集）、ledger 字段
与拒绝集都是已定义随机源截至 t 的实现值的**确定性函数**；特别地，**本节构造
不使用随机化停时**。理由（第九轮抓出）：引入外部随机化 `U_t` 且 ledger 字段
依赖它时，`U_t` 不在清单内 ⇒ 不被 D-0 覆盖 ⇒ 该字段对 `H_t` **不可测**（即便
`U_t` 与创新阵列、Z 独立——**独立性不能替代可测性**）⇒ `F_t^{global} ⊄ H_t`
⇒ 下方包含关系断、D-IND 不适用；v1.7 将该路径「归入实现不变量②」分类有误
（实现层声明救不回模型级的包含关系），本版升级为公理并留痕。若未来实验确实
需要随机化停止，须走**方案 B**：将 `{U_s}` 并入随机源清单、`H_t` 扩为
`σ(G_0^*, {ε_s^i : s≤t}, Z_0..Z_t, U_0..U_t)`、D-0 增补三条子句（④ `{U_s}`
跨期独立；⑤ `{U_s} ⟂ {ε}`；⑥ `{U_s} ⟂ (G_0^*, Z)`）并重证 D-IND 后方可启用
——在此之前，随机化停止不在本节覆盖范围，不为未使用的可能性扩模型。

**两步合并 ⇒ 审查方要求的最小条件（D-IND）**：

```
F_t^{global} = σ( ∪_i F_t^{local,i}, Z_0, …, Z_t, ledger_t )  ⊆  H_t
     （D-F1 + D-F2 ⇒ 包含关系；H_t 的定义不含 ledger，无循环；
       D-0′ 保证不存在清单外随机源，包含关系无条件成立）
ε_{t+1}^i  ⟂  H_t  ⊇  F_t^{global}                     （D-0①③）
⇒  ε_{t+1}^i ⟂ F_t^{global}    对每条流 i、每个 t 成立        （D-IND）
```

**三条泄露路径的显式封堵**：

1. *其他策略流的历史透露 `ε_{t+1}`*：其他流历史 ⊆ `H_t`，只含截至 t 的创新项、
   共享初始信息与截至当期的 Z（D-F1）；`ε_{t+1}^A` 与这三者皆独立（D-0①③，
   跨期且跨流）。流间**同期相关**被允许（经共享 `G_0^*` 或共享历史），但任何
   流都触及不到任何流的**未来**创新项——同期相关 ≠ 跨期预测（第三轮措辞
   在此落地为公理）。
2. *ledger 字段透露 `ε_{t+1}`*：D-F2 把 ledger 逐字段钉在 `H_t` 上。若实现层把
   未来抽样写进 ledger，D-F2 即被违反、反例构造失败——**可判定的实现
   不变量**，不是文本姿态。
3. *随机化停止 / 外部随机源*：**模型级封堵（D-0′，方案 A）**——清单外随机源
   不存在；依赖 `U_t` 的 ledger 字段对 `H_t` **不可测**（独立性不能替代
   可测性），故 D-F2 直接失效、包含关系断、D-IND 不适用——这是模型外行为，
   不是实现瑕疵。v1.7 原表述「归入实现不变量②审计」分类有误（第九轮抓出），
   本版升级为公理并如实留痕。方案 B 扩源路径见 D-0′ 正文，未启用前随机化
   停止不在覆盖范围。

**由 D-IND 重走原推导**（原两行条件期望，现在每一项都有显式支撑）：

```
E[A_{t+1} | F_t^{local,A}] = c·E[Z_t | F_t^{local,A}] + d·E[ε_{t+1} | F_t^{local,A}] = 0
     # E[Z_t | F_t^{local,A}] = 0：D-F1 的中间界 σ(…, Z_0..Z_{t−1}) 与 Z_t 独立
     #   （Z 序列跨期 iid + D-0②③）；E[ε_{t+1} | F_t^{local,A}] = 0：D-0① + 包含关系
E[A_{t+1} | F_t^{global}]  = c·Z_t + d·E[ε_{t+1} | F_t^{global}] = c·Z_t
     # E[ε_{t+1} | F_t^{global}] = 0 由 D-IND（F_t^{global} ⊆ H_t 包含 + ε_{t+1} ⟂ H_t，
     #   条件期望经次 σ-域性质传递）
```

对 t=0，全局 filtration 含 `Z_0`（`H_0 ⊇ σ(G_0^*, Z_0)`，与 v1.5 原文一致）。
`Z_t=+1` 为正概率事件，故 C2 的「正概率事件上违反全局超鞅条件」成立。

**模型地位与实现不变量（如实分级，不互相冒充）**：D-F1(ii) / D-F2 / D-0 /
D-0′ 是
**本节构造性反例的模型假设**——反例的合法性由假设承担，本节不把它们写成
已证事实（A 流的 D-F1 部分是构造验证；其余流是公理）。对应实现层不变量
（实验段执行时逐条机器检查，**当前未执行，标待核**；实现级 checker 为第九轮
独立交付物，产出供验收方独立复核，不代替验收）：① 抽样纪律——全部
t 时刻决策与记账完成后才抽 `ε_{t+1}`；② ledger 逐字段审计——无未来输入；
外部随机化由 D-0′ **模型级禁止**（可判定检查：实验代码出现清单外随机源
调用即违规）；③ 流间与跨重复独立——N 次 MC 重复
各自独立种子、不跨重复共享随机数（否则 G 节 Bernoulli/二项口径失效）；
④ 时钟同步声明——本节全部流共用同一全局索引 t（同步模型）；异步流
（2502.08539 点名场景）**不在本节范围**，如需覆盖须另行建模。**假设是否
足以支撑反例 = 本轮审查对象；实现是否遵守假设 = 实验段验收对象**，两者
分开签字。

**停时非本地性（形式化）**：`τ = 1 若 Z_0=+1；τ = 0 若 Z_0=−1`。则

```
{τ ≤ 0} = {Z_0 = −1} ∈ F_0^{global}
{τ ≤ 0} = {Z_0 = −1} ∉ F_0^{local,A}
```

该事件概率 `1/2` 且与 `G_0` 独立，不可能是 `F_0^{local,A}` 中的事件 ⇒ `τ` **严格不是** A 流的本地停时。

**单流反例（第五轮代数验算成立；v1.5 补全参数条件）**：

```
M_0 = 1,   M_1 = 1 + ½(c·Z_0 + d·ε_1)       （λ = ½ ≥ 0，满足 C3）
τ = 1 若 Z_0 = +1； τ = 0 若 Z_0 = −1

E[M_τ] = ½·E[1 + ½(c + d·ε_1) | Z_0=1] + ½·1
       = ½(1 + c/2) + ½ = 1 + c/4 > 1
```

验算要点：`ε_1` 条件均值为零；`τ=0` 时财富即 `M_0=1`；`ρ∈(0,1) ⇒ c>0,d>0`；`|A_1|≤1 ⇒ M_1≥1/2>0`。本地合法性由上面的 `E[A_{t+1}|F_t^{local,A}]=0` 保证；全局 `E[A_{t+1}|F_t^{global}]=c·Z_t`。

> **边界（必须保留）**：本节通过的是 **D 节指定构造的单流机制**（主体代数 + 参数范围 + filtration 生成关系 D-F1/D-F2 与独立性公理 D-0 已写入），**不是多假设 FDR 反例**，不证明 V2。V1 是否完整通过仍按验收方裁定，不由本节自行盖章；原论文双流例子同样只是 stopped e-value 失效、仍满足单检验尾概率界。


#### E. 两个实验分开（第六轮：完整停止后财富与 V2 主检验对象）

- **阈值**：`k·E_(k)/G ≥ 1/α ⟺ E_(k) ≥ G/(α·k)`（arXiv:2009.02824，第四轮已核）。`k=1` 需 `G/α`，非 `1/α`。
- **实验 A｜一般全局停止（完整最终财富定义）**：

  ```
  t*_A = inf{ 1 ≤ t ≤ T_max : ∃i, M_t^i ≥ 1/α }
  τ_A  = t*_A                     若 t*_A 存在
       = T_max                    若到 T_max 仍未触发
  E_A  = ( M_{τ_A}^1, …, M_{τ_A}^G )
  ```

  即：**触发时**对每条流取 `M_{t*_A}^i`，**未触发时**取 `M_{T_max}^i`；不再只写未触发口径。A/B 有限观察期限一致。D 节隐蔽问题保留：B 流因 `Z_t` 触发停止发生在 A 下一期增量被观察之前，`τ_A` 未必利用跨期信息；两步机制验证（① 显式 `τ` 验 stopped e-value，② 单独测 `τ_A` 阈值停止）分别报告，不许把 ① 当 ②。
- **实验 B｜se-BH 决策停止（FDR 口径）**：`τ_BH = inf{t ≤ T_max : e-BH 拒绝集非空}`；超过 `T_max` 未拒绝则**最终拒绝集为空**。全 H0 下 `FDR = P(R>0)`，估计量写成

  ```
  FDR̂ = (1/N) · Σ_{j=1..N} 1{ τ_BH^(j) ≤ T_max }
  ```

  直接转成 Bernoulli 事件统计，避免实现时对「最终拒绝集」定义分歧。
- **V2 主检验对象（第六轮要求，预注册）**：**实验 B 是 V2 的唯一主检验对象**（它产生 e-BH 拒绝集 / `FDR̂`）；实验 A 是**机制验证与次要诊断**（停止后财富向量 / stopped e-value），其读数不得与实验 B 合并成一个笼统 V2 结果。两组结果分别报；若 A 只是 stopped e-value 失效而 B 未在全 H0 下 FDR 超标，V2 仍记为未成立。
- A/B 不得混成一个实验；有限期限两组口径一致，但主/次角色不同。


#### F. 实验顺序（第五轮：四组拆成两层）

六步顺序保留（复现原论文双流反例 → 跨期模型验本地/全局条件均值 → 分开验两种停止 → 全 H0 校准 → 混合功效 → 最后接金融时间语义）。**无效停止对照**（确定性 `T` 或不携带 A 未来增量信息的规则）保留：证明 causal condition 不满足本身不致 FDR 超标。有限观察期限保留。

**四组对照不再塞进同一张 FDR 对比表（第五轮：原分类错误）**——原论文双流反例是 **stopped e-value 失效的阳性对照**，不是「已证明 FDR 超标」的阳性对照。拆两层：

| 层次 | 对照对象 | 验收目标 |
|---|---|---|
| 机制验证 | 原论文双流反例 | 能否复现 stopped e-value 失效 |
| 机制验证 | D 节新构造 | 能否复现 `E[M_τ]=1+c/4>1` |
| FDR 验证 | 本地停止后合并 e-BH | 合法基线 |
| FDR 验证 | 拟议全局停止 | 待检验对象 |
| FDR 验证 | 合法 global e-process | 合法全局基线 |
| FDR 验证 | 确定性停止 | 阴性对照 |

「不显著损失功效」须有预先规定的比较界限（保留）。

#### G. 判定规则预注册（第六轮：判据对应 `Δ_min` 与功效）

**符号分层写死**：

```
α        = FDR 控制目标（检验本身的水平）
δ        = Monte Carlo 单侧置信区间的错误概率
β        = 对 H_1^MC 预注册的 II 类错误概率；目标功效 = 1−β
Δ        = FDR − α                       （效应量）
Δ_min    = 最小有意义超标幅度            （正式实验前写死）
[L, U]   = 单侧 1−δ 精确二项区间的下/上置信界
```

- 全 H0 每次模拟记 `1{R>0}` 的 Bernoulli 变量，`FDR̂` 即其均值（E 节口径）；
- **正式主判据（对应 B 节 `H_1^MC`）**：
  - `L > α + Δ_min` → **支持预注册的实质性超标备择**；
  - `U ≤ α` → **支持 FDR 控制目标成立 / 证伪超标**；
  - 其他情况 → **不确定**，或只能辅助报告存在小幅超标，不得宣称达到预注册效应。
- **辅助判断（不得替代主判据）**：若 `α < L ≤ α + Δ_min`，可报告「FDR 高于 α」，但**不能**宣称支持 `H_1^MC`；第六轮反例 `α=0.05, Δ_min=0.03, [0.06,0.075]` 即属此类。
- **样本量规划**：固定主实验重复次数 `N` 前，按 `α`、`δ`、`Δ_min`、目标功效 `1−β` 与主配置确定；`β`/`1−β` 与 `N` 一起预注册。实验前写死；**禁事后加重复次数**直到下界越过阈值；边看边跑须改用有效序贯置信区间。
- 多个 `T_max`/`G`/下注参数/停止规则时**预指定一个主要配置**，其余探索性，不得挑最显著冒充确认性结论；
- 模拟重复过程若用数据依赖停止规则，模拟层置信区间仍须有效——统计模拟不因重复数大自动获得任意停止许可。


#### H. 三个独立 Verdict（第五轮：修 V1/V3 逻辑）

**撤回 v1.3 末句**「H1 是否保留取决于 V1 与 V2；二者任一先行失败即降级」——**漏掉 V3**。若 V1 成功、V2 成功、但 V3 失败（金融时间戳/purge/embargo/ledger 实际没产生新信息集问题，或已有论文完整解决接口），那只是一个有趣的统计模拟结果，**不能据此保留金融回测领域的独立研究 GAP**。

**最终逻辑**：

```
H1 的研究价值 = V1 ∧ V2 ∧ V3
```

三个 Verdict **仍独立**，但要保留「金融流程接口」这个研究方向，三道门槛必须**分别成立**；V1、V2 不能替 V3 作证。

| Verdict | 问什么（v1.4 限定） | 由什么否证 |
|---|---|---|
| V1 数学机制 | **D 节指定构造**是否成立（本地合法、全局不合法、停止后 `E[M_τ]>1`） | 该构造的机器验算；**候选反例失败只说明这个构造失败，不否证「存在其他本地合法、全局不合法的财富过程」** |
| V2 FDR 失控 | 指定多流模型与停止规则下，实测 FDR 是否超 α | 全 H0 校准实验 B 的单侧 `1−δ` 置信区间 |
| V3 金融接口价值 | purge/embargo、异步 eval、ledger 是否**实际改变信息集**；是否已有论文解决 | 第 6 步逐项映射 + 覆盖度检索 |

**第四轮「失败层次」表照收**（全 H0 FDR 上界 ≤α 否定 V2 预注册场景；causal condition 成立 ≠ 停时是本地停时；找到已发表工作否证 V3 创新性；purge/embargo 只改索引否定 V3 特定动机）。

**状态**：

- V1：**D 节单流构造已由第五轮代数验算成立**（本版升级），但只覆盖「指定构造」，不覆盖存在性全命题；多流嵌入未验。
- V2：**未实测**（全 H0 校准未跑）。
- V3：**未映射**（金融字段 → 随机变量/信息集未做）。
- **当前 Verdict：UNCERTAIN，且本项未通过第五轮验收**（A 通过、D 单流通过，B/C/E/F/G/H 仍有缺口）。整份 `coverage.md` **暂不签字**；本轮不请求整份验收。
- 2610.09339 / 2609.05089 先行的是风险度量回测与序贯区间发现一支，压缩创新空间，但**不自动覆盖收窄后的 V3**。

### 检查项（原 H2 降级）：`dsr_N` 口径与 e-process 的语义一致性核查

> **v1.1 降级说明**：第二轮审查判定原 H2「方向性错误，检验对象不一致」，**论证不成立**。故从候选研究假设中撤下，改写为**正确性与语义一致性检查**（清单 B 的既有条目，非新研究假设、非 GAP、不进入停止规则③的判定）。本节候选缺口只剩 H1 一个。

- **错误一：N 的方向（已全文纠正）**。按 SR₀ ≈ σ_SR·[(1−γ)Φ⁻¹(1−1/N) + γΦ⁻¹(1−1/(Ne))]（第二轮审查给出，与 F2 待核清单一致；此处仅取单调性，不作公式销案）：N 越大 → SR₀ 越高 → 观测 SR 相对随机最优基准越不突出 → **DSR 越保守**。

  | N 的估计错误 | 对 DSR 的典型影响 |
  |---|---|
  | 高估试验次数 | 更高的随机最优基准，DSR **更保守**（功效损失） |
  | 低估试验次数 | 更低的随机最优基准，DSR **偏乐观**（假阳性） |

  原文「高估 N 使 DSR 偏乐观」方向反了；相应地，原「构造目标 = DSR(朴素 N) 判可信 ∧ e-BH 拒绝集为空」在相关试验朴素计数通常**高估** N 的前提下自相矛盾，若真要构造该组合须改为**低估** N 的设定——但见错误二，该组合本身也不构成反例。

- **错误二：两个检验未必在检验同一个原假设**。DSR 处理「经策略选择后，观测 Sharpe 是否超过选择偏差调整后的基准」；e-process 处理「在指定 filtration 与原假设下，序贯证据是否足以拒绝」。二者结论不同（例如一个策略没有足够证据证明期望收益为正，但 DSR 仍可能较高，或反过来）**只是不同检验产生不同判断，不等于统计矛盾，更不等于「双重计数」**。要判断是否存在冲突，必须先统一五项：**① 被检验的原假设；② 数据生成机制；③ 策略选择过程；④ 停止规则；⑤ 决策阈值**。五项未统一前，任何「结论不一致」的观察都没有可解释的语义。

- **保留的检查清单（正确性项，本轮不执行）**：① 用 purgedcv `effective_n_trials` 与 kill ledger 的 `dsr_N` 对拍，判定朴素计数是**高估还是低估**，并按上表记录对 DSR 方向的影响；② 在协议/ledger 中显式标注 DSR 为**描述性诊断**、e-BH/e-process 为**决策依据**，避免两种口径并列展示被误读为可相加的证据；③ 若未来确要合并两者，先销 F2 并逐项统一上述五项，再谈语义。

- **Verdict：降级为正确性 / 语义一致性检查**（非研究假设、非 GAP、不计入候选缺口）。

### 明确保留为「待核」、不作 GAP 依据的线索

- **PROMOTE「Can We Stop the Backtest Yet」**（e-process + append-only ledger + promotion≠profit）：概念与 H1（及降级前的 H2）同构，来源权威极低，缺 arXiv ID / DOI / 官方 repo，**标待核，不作任何判定依据**。若后续核实其已公开预印本含相同主张，H1 新颖性需重评。
- **purgedcv 的 pyOpenSci 评审状态**：本轮未取到官方评审页，**待核**，不作依据。
- **Adaptive / Bagged CPCV**：ScienceDirect 官方文章页（PII `S0950705124011110`）已核标题与摘要（逐字含 Bagged CPCV / Adaptive CPCV / non-stationarity / regime shifts / Walk-Forward 缺陷），但 DOI、卷期、作者解析缺失，**标待核**；不影响基础 CPCV 的 USE 判定。

---

## 5. 已有能力与尚未实现能力区分

### 清单 A：已有能力（已落盘、可复跑，**仅行为证据**）

| 层 | 已有能力 | 证据性质 | 对应生态成熟方法 |
|---|---|---|---|
| 切分 | Purged KFold + 单向 walk-forward 四路对拍 | 行为证据 | purgedcv `PurgedKFold` |
| 切分 | 双时间戳 `pred/eval`、`closed` 区间、`embargo.unit=bar_index` | 冻结字段，CI 不变量已挂 | purgedcv `audit_splitter` |
| 切分 | `leak.count=obs`、`business_day`、`leak_obs==\|naive\|-\|kf0\|` | CI 首条不变量 | purgedcv `audit_splitter` |
| 门禁 | AST oracle 独立性红线、`gate_integrity` 绊线、刺客金丝雀 | 结构性检查 | 无直接对应（**工程加固**） |
| 门禁 | M1/M2 开关级自检、源码级变异电池 | 自检 | 无直接对应（**工程加固**） |
| 统计 | DSR/PSR、PBO/CSCV(S=4→16)、RC/SPA 行为路径 | 行为证据，非公式销案 | purgedcv DSR/PBO、`arch.SPA` |
| 统计 | kill ledger 双视图 `dsr_N/cscv_rows/sets_equal` | 一致性检查 | 无直接对应（工程加固） |
| 统计 | stationary bootstrap 块长网格、S4 2×2 正交轴 | 行为证据 | RC/SPA 标准做法 |
| 测试 | 四个代码级金丝雀、S8 构造性哨兵夹具、`eval_smoke` 21/21 | 合成数据，非金融有效性 | 无直接对应（工程加固） |
| 协议 | `protocol.md` 注1→注5补3、五站读数通道、七笔账、双轨、Q1/Q2 队列 | 已冻结，本轮未修改 | 无对应 |

> 右列「无直接对应（工程加固）」几行是本项目相对现成包唯一可能称得上自有贡献的部分，但性质是**审计与防错机制，不是统计方法**。按停止规则②，正确表述是「提供更严格的实现审计与门禁」，不是「提出新方法」。

### 清单 B：尚未实现 / 尚未验证

| 能力 | 状态 | 现成可接方法 | 是否构成方法缺口 |
|---|---|---|---|
| F1–F6 公式逐符号对一手原文销案 | 未做 | purgedcv 源码 + 原论文 | 否，正确性项 |
| D1 六项真数据回传 + exception schema v2 | 未做 | FinRL-Meta 数据层 | 否，数据项 |
| CPCV 回测路径重组与多路径聚合 | 未实现 | purgedcv `CombinatorialPurgedCV` | 否 |
| `effective_n_trials` 与 `dsr_N` 对拍 | 未实现 | purgedcv `effective_n_trials` | 否，正确性项 |
| e-value 构造与 e-BH / stopped e-BH | 未实现 | arXiv:2009.02824、2502.08539、作者 e-BH 仓库 | 否（filtration 对齐待验，H1） |
| e-process / betting CS / time-uniform CS | 未实现 | arXiv:2010.09686、1810.08240、`confseq` | 否 |
| sequential resetting 用于回测 | 未实现 | arXiv:2610.09339 | 否，**风险度量回测 / 序贯区间发现一支已被先行**；一般多策略回测的 filtration 对齐见 H1 |
| e-backtesting 与样本量确定 | 未实现 | arXiv:2609.05089 | 否 |
| 在线 FDR（LORD++/SAFFRON / e-GAI） | 未实现 | Bioconductor `onlineFDR`、arXiv:2506.01452 | 否 |
| rliable 多种子聚合（IQM / 分层 CI / profile） | 未实现 | `github.com/google-research/rliable` | 否 |
| PRUDEX-Compass 六轴报告 | 未实现 | arXiv:2302.00586 + TradeMaster | 否 |
| 跨时间 / 跨资产 / 市场状态分层报告 | 尚未验证 | rliable 任务分层 + FinRL-Meta 留出期 + FINSABER | 否 |
| 预测到决策价值（SPO / SPO+） | 尚未建立 | arXiv:1710.08005 | 否 |
| 预测可信域（conformal / 分布偏移） | 尚未建立 | arXiv:2107.07511 | 否 |
| FinRL Contests 评测协议对齐 | 部分核实 | arXiv:2504.02281；ICAIF proceedings 页待核 | 否 |
| Adaptive / Bagged CPCV 对接 | 未实现 | ScienceDirect PII S0950705124011110（DOI 待核） | 否 |

**结构性判断**：本项目当前不是「方法不够」，是「方法都没接、证据都没回传」。十六项未实现/未验证能力中，十三项有明确一手锚点的现成方法可接，三项因锚点缺失标待核。这种结构下先立研究假设风险很高——先接方法、先回传真数据、再看残留问题是否还在，比现在就宣称创新更稳。

---

## 6. 关键论文与官方实现链接清单

> 逐条带一手锚点。状态口径见第 0 节。「待核」项不作判定唯一依据。

| 对象 | 一手锚点 / 链接 | 状态 |
|---|---|---|
| AFML ch.7（purge/embargo 原始出处） | Wiley 官方书目页 `https://www.wiley.com/en-us/Advances+in+Financial+Machine+Learning-p-9781119482086`；ISBN 978-1-119-48208-6；目录「7 Cross-Validation in Finance 103」 | 已核 |
| PBO / CSCV 原论文 | LBNL eScholarship 官方 PDF `https://escholarship.org/content/qt4w1110bb/qt4w1110bb.pdf`；JCF 20(4), 2017, 39–69；DOI `10.21314/JCF.2016.322` | 已核 |
| White Reality Check | Wiley `https://onlinelibrary.wiley.com/doi/10.1111/1468-0262.00152`；Econometrica 68(5), 2000, 1097–1126 | 已核 |
| Hansen SPA | DOI `10.1198/073500105000000063`；JBES 23(4), 2005, 365–380 | 已核（书目页） |
| DSR / PSR 原论文 | SSRN `https://ssrn.com/abstract=2460551`；DOI `10.2139/ssrn.2460551`；JPM 40(5), 2014, 94–107 | 已核 |
| Bailey 作者主页（第二轮审查提供） | `https://davidhbailey.com`（LBNL 退休高级科学家；主页自述与 López de Prado 等合著 backtest overfitting 系列；**主页本身不含 SR₀ 公式**，公式方向以第二轮审查与 F2 待核清单为据，不把主页当公式出处） | 已核（用户文档），仅作作者与系列工作锚点 |
| RC + SPA 权威实现 | `arch.bootstrap.SPA` 官方文档 `https://arch.readthedocs.io/en/latest/multiple-comparison/generated/arch.bootstrap.SPA.html` | 已核 |
| purgedcv（切分/CPCV/CSCV/PBO/DSR/审计） | PyPI `https://pypi.org/project/purgedcv/`；repo `https://github.com/eslazarev/purged-cross-validation`；CITATION.cff：v1.0.4 / 2026-12-02 / Zenodo DOI `10.5281/zenodo.20312695` / MIT | 已核 |
| purgedcv 的 pyOpenSci 评审声明 | 官方评审页未取到 | **待核，不作依据** |
| e-BH 原论文 | `https://arxiv.org/abs/2009.02824`（Wang & Ramdas） | 已核 |
| e-BH 作者实现 | GitHub「e-BH」（Ruodu Wang / Aaditya Ramdas，含 R codes for MAB / correlated z-tests）— 完整 repo URL 未解析 | 待核 |
| Betting CS | `https://arxiv.org/abs/2010.09686`；JRSSB 86(1), 2023-02-16（NSF PAR 页） | 已核 |
| Time-uniform CS | `https://arxiv.org/abs/1810.08240`（Howard, Ramdas, McAuliffe, Sekhon） | 已核 |
| `confseq` 实现 | PyPI `confseq` 0.0.11，Home-Page `https://github.com/gostevehoward/confseq`（经 Wheelodex 元数据指向） | 待核（官方 repo 页未直读） |
| stopped e-BH 的 filtration 条件 | `https://arxiv.org/abs/2502.08539`（Wang, Dandapanthula, Ramdas） | 已核 |
| E-Backtesting | `https://arxiv.org/abs/2609.05089` | 已核 |
| Sequential resetting（含 financial backtesting） | `https://arxiv.org/abs/2610.09339` | 已核 |
| Online FDR / e-GAI | `https://arxiv.org/abs/2506.01452`；Bioconductor `https://bioconductor.org/packages/onlineFDR/`，DOI `10.18129/B9.bioc.onlineFDR`，Bioinformatics 2019 DOI `10.1093/bioinformatics/btz191` | 已核 |
| RLiable 论文 | `https://arxiv.org/abs/2108.13264`；NeurIPS 2021 | 已核（arXiv）；Outstanding 奖项待核 |
| RLiable 实现 | `https://github.com/google-research/rliable` | 已核（README） |
| PRUDEX-Compass | `https://arxiv.org/abs/2302.00586`；作者 PDF `https://personal.ntu.edu.sg/boan/papers/TMLR23-PRUDEX.pdf`（6 轴 **17** 度量） | 已核；TradeMaster 文档「16」待核 |
| FinRL-Meta | `https://arxiv.org/abs/2211.03107`；NeurIPS 2022 D&B 官方 PDF `https://papers.nips.cc/paper_files/paper/2022/file/0bf54b80686d2c4dc0808c2e98d430f7-Paper-Datasets_and_Benchmarks.pdf`；repo `https://github.com/AI4Finance-Foundation/FinRL-Meta` | 已核 |
| FinRL-Meta 期刊版 | DOI `10.1007/s10994-023-06511-w`（Machine Learning 113(5), 2024: 2795–2839） | 待核（书目转录） |
| FinRL Contests | `https://arxiv.org/abs/2504.02281`（2025-04-03，含 evaluation protocols / LLM-engineered signals / 200+ 参赛者 / 100+ 机构 / 20+ 国家） | 已核（arXiv）；ICAIF proceedings 待核 |
| FINSABER | `https://arxiv.org/abs/2505.07078`（*Can LLM-based Financial Investing Strategies Outperform the Market in Long Run?*，滚动窗口、100+ symbols、survivorship 与 data-snooping biases） | 已核（摘要页）；作者字段解析缺失待核 |
| SPO / SPO+（预测到决策） | `https://arxiv.org/abs/1710.08005`（Elmachtoub & Grigas，含 portfolio optimization 实验） | 已核（arXiv）；Management Science 卷期待核 |
| Conformal prediction（可信域） | `https://arxiv.org/abs/2107.07511`（Angelopoulos & Bates，distribution-free / non-asymptotic，扩展至 distribution shift 与 time series） | 已核（摘要页） |
| Adaptive / Bagged CPCV | ScienceDirect 官方文章页 `https://www.sciencedirect.com/science/article/pii/S0950705124011110` | 已核（出版社页）；DOI / 卷期 / 作者待核 |
| PROMOTE「Can We Stop the Backtest Yet」 | 无一手锚点 | **待核，不作依据** |

---

## 7. 当前结论（按停止规则）

**现在能不能宣称方法创新：不能。**

**九项方法中六项判 USE（Purged/Embargo CV、CSCV/PBO、RC、SPA、DSR/PSR、RLiable），三项判 EXTEND（e-BH、betting/e-process、FinRL-Meta/Contests），零项 GAP；八行总覆盖表同样零 GAP——但仅在「这份覆盖清单及其已核查证据范围内」成立，不推出「金融预测评估领域不存在 GAP」**（v1.1 范围限定，第二轮审查要求）。

关键压制来自 2025–2026 年文献与成熟实现：arXiv:2610.09339 把 e-value + test supermartingale 用于 **financial backtesting（序贯区间发现 / 风险度量回测一支）**并给 anytime-valid FDR 界；arXiv:2609.05089 解决 **e-backtesting（风险度量）**样本量；arXiv:2502.08539 形式化 stopped e-BH 的 filtration 陷阱；purgedcv 1.0.4 与 `arch.bootstrap.SPA` 把 2014–2017 年的检验工程化。**但 2610/2609 不等于覆盖所有金融策略评估问题，也不自动解决 H1**；RLiable / PRUDEX / SPO / conformal 提供的是评价工具或条件性方法，「预测到决策」与「可信域」的**金融有效性仍待验证**（v1.1 已降级总表措辞）。

本项目相对现成包的增量是**审计不变量、门禁绊线、双时间戳冻结字段、五站读数通道**，性质是实现审计与工程加固。按规则②，当前唯一定得住的定位是：

> **金融回测统计有效性评估工具 / 现成方法的严格适配层**——不宣称方法创新。

**是否进入下一阶段：不进入。** 按规则③，唯一保留的候选 H1 仍 UNCERTAIN（反例只给构造、本轮不执行），原 H2 已降级为核查清单；不进入代码扩展、不接 API、不训练模型。本阶段到此收口，等待对 v1.1 的复核。

**若复核通过，建议的下一阶段顺序（供审查，不本轮执行）**：① 补第 6 节剩余待核锚点（pyOpenSci、DOI、ICAIF proceedings、confseq repo、PRUDEX 17v16、2610.09339 金融实验段范围）；② 用 purgedcv 与 `arch.SPA` 对 D4 / `eval_smoke` 做公式级对拍（消 F1–F6 与 `dsr_N`/`effective_n_trials` 正确性风险；对拍时按 v1.1 修正后的 N 方向记录高估/低估对 DSR 的影响）；③ 接 rliable + PRUDEX 报告层与 FinRL-Meta 留出期协议，**同时显式设计金融任务总体并声明所用 conformal 覆盖类型**，把「跨时间/跨资产/市场状态/可信域」从「尚未验证」变成有读数的验证项；④ 最后才用 H1 的合成反例（流间相关 + 全局停时）检验 filtration 错配是否真实存在。只有反例在 10,000 次重复下稳定成立、且确认无已发表工作先占，才满足规则③。

**一句话（v1.1 范围限定）**：项目还有值得做的工程与验证工作，但**在这份覆盖清单及已核查证据范围内，没有确认出足以支撑新方法主张的 GAP**；这不等于「金融预测评估领域不存在 GAP」。把现有东西包装成新方法会撞上 2025–2026 年的 e-process 回测文献与 2026 年的成熟开源包。诚实定位为评估工具，是当前证据下唯一站得住的选择。

---

## 8. 独立复核说明（验收要求）

本文件每个 Verdict 后均附「独立复核路径」：给出具体页面/命令/比对夹具与「若一致则主张被否证」的判定式。第 6 节每条链接可直接打开核对；第 4 节保留一个候选 H1（含 filtration 形式化定义、五步必要链条、6 步可复现反例构造、预期读数与证伪条件）与一项降级后的口径一致性检查（原 H2）。凡「待核」项均未用作判定唯一依据；凡「尚未验证」均指本项目未完成证据核查，不代表生态未解决。**本轮 v1.1 未产生任何新的合成读数**，只修改研究判断层措辞与方向；分工、协议冻结状态、历史审计记录、停止规则原文、九项 Verdict 与零 GAP 判定均未改动，因此不存在把合成结果写成真实金融有效性的风险，也不存在借修订新增 GAP 的情况。
