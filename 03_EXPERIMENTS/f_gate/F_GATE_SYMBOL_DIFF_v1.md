# F_GATE_SYMBOL_DIFF_v1 — F 门逐符号对拍骨架（v1 · 2026-12-05）

> **定位**：F 门 = 公式逐符号对拍门（本项目公式 vs 一手原文公式），案头工作。
> **它不是 D 门**：连接真实含退市股行情的是 D 门（v2.0），与本件无门控耦合。
> **本件是骨架**：只钉死「对拍对象在哪、原文拿到没有、每个符号差在哪一步」，
> 不改任何代码、不动 `GATE_STATES` 常量、不宣布任何 F 项销案。
> 上游参照：`F_GATE_SOURCES_v1/F_GATE_PRIMARY_SOURCES.md`（v1, 2026-12-04，包外件）
> 及其 `sources.json`；本件与其判定口径一致，不重复摘录原文文本。

## 0. 对拍三方登记表

| 方 | 是什么 | 位置 | 状态 |
|---|---|---|---|
| 甲：本项目实现 | `fin_audit` 包 + 封板 smoke | `_github_publish`：`fin_audit/metrics.py`、`fin_audit/splitter.py`、`fin_audit/ebh.py`；`01_SEALED_PROTOCOL/smoke/eval_smoke_v11.py`（只读导入，字节未改） | 在仓 |
| 乙：一手原文 | P1–P6 六篇 | `F_GATE_SOURCES_v1/F_GATE_PRIMARY_SOURCES.md` §2 逐字摘录；PDF 字节**全部未落盘**（403） | 摘录层有、字节层无 |
| 丙：参考实现 | arch 7.2.0 / purgedcv 1.0.4 | `.portable-python/Lib/site-packages/arch/`、`.../site-packages/purgedcv/` | 已安装，仅作实现↔实现对照，**不能替代原文销案** |

**销案标准**（继承 F_GATE_PRIMARY_SOURCES §4）：甲的每个符号与乙的原文逐符号一致，
且经第四站独立复跑确认；丙只提供旁证。**实现 ↔ 实现一致 ≠ 销案。**

## 1. 逐项对拍清单

### F-C（DSR 输出量语义）— 语义已对原文，数值层 OPEN

- 甲：`metrics.py::DSRReport`（同时暴露 `psr` 与 `dsr_p_value`，禁止模糊字段名）；
  `smoke.dsr_p = 1 − PSR`（互补 p 值）。
- 乙：P2 `DSR ≡ PSR(SR₀) = Z[...]`，输出是置信度（0..1）非 p 值。**语义层已对齐**。
- 丙：`purgedcv.deflated_sharpe_ratio` 返回 PSR 置信度。
- 缺口：`sealed PSR=0.401761` vs `purgedcv DSR(n=10)=0.403736` 差 ≈0.002，
  源于 SR₀ 构造不同；原文未规定 purgedcv 的替代基准 ⇒ 数值层不裁定谁对。

### F-D（试验次数 N 定义）— 定义已对原文，口径判断属实现层

- 甲：`metrics.py::dsr_report`（`n_naive` / `n_for_dsr` / `cscv_rows` 三值并列 + 可比性脚注）。
- 乙：P2 `N = number of independent trials`，`V[{SR̂_n}]` 为 trials 间 SR 方差。**定义层已对齐**。
- 缺口：`_effective_n` 自相关启发式不是原文概念；「12 高估」是口径判断，原文不裁定。

### F1 / F2（ddof 与矩估计）— **A1/A2 对表完成（2026-12-05）：逐符号一致，ddof 维持显式声明**

- 甲：`metrics.py::ddof_declaration`（`sharpe_ddof=1, moment_ddof=0, consistent=False`
  显式声明）；`psr_moment_sensitivity`；封板 `eval_smoke_v11.py::sharpe/skew_kurt`。
- 乙：P1 附录 Python 已摘录（`stats[2]/stats[3]` 是传入的偏度/峰度，正文未写 ddof；
  `γ₄` 为 Pearson 峰度，正态=3）。
- **A1 结论（F1 PSR，封板 `psr_z` vs P1 摘录逐符号）**：
  分子 `(sr−sr_star)·sqrt(n−1)` ✓；分母 `sqrt(1−γ₃·sr+(γ₄−1)/4·sr²)` 三项逐符号 ✓
  （γ₃ 符号为负、(γ₄−1)/4、SR²）；`γ₄` 由 `skew_kurt` 以 `mean(m⁴)/mean(m²)²`
  计算 = Pearson 峰度（正态=3）✓ 与原文一致。
  差异归因：封板分母的 `max(1e-12, ·)` 数值下限护栏原文无——防负方差开根的
  实现自由度，显式可声明。**公式层逐符号一致。**
  ddof 层：`sharpe` 用 ddof=1、`skew_kurt` 用总体矩(ddof=0)——原文未规定
  ⇒ **维持 `DdofReport(consistent=False)` 显式声明，不销案（原文不裁定）**。
- **A2 结论（F2 SR₀，封板 `sr0` vs P2 摘录逐符号）**：
  整式 `√V·((1−γ)Z⁻¹[1−1/N] + γZ⁻¹[1−(1/N)e⁻¹])` 逐符号 ✓
  （封板 `1/(N*np.e)` = 原文 `(1/N)e⁻¹` ✓；γ=0.5772156649 ✓）。
  差异归因：V 取 `var(sr_list, ddof=1)`（原文只说 variance across trials，
  ddof 不裁定）；`N≤1 → 0` 特判原文无（封板件头已注册声明）。
  **整式一致；ddof 与 N 特判维持显式声明。**

### F3（PBO / CSCV）— **A3 对表完成（2026-12-05）：事件层一致，λ 命名同名不同物**

- 甲：`metrics.py::pbo_report`（S=4 默认）、`cpcv_folds`；封板 `cscv_pbo`：
  `lam=(Ntr−pos)/(Ntr+1.0)`，pos = 冠军 OOS 名次(0=最好)，`fails=(lam<=0.5)`。
- 乙：P4 已摘录（S 偶数、块 (T/S × N)、组合数 C(S,S/2)、`ω̄=r̄/(N+1)`、
  logit `λ_c=ln(ω̄/(1−ω̄))`、PBO = 冠军 OOS 排名低于中位的概率）。
- **A3 结论**：
  封板 `λ = (N−pos)/(N+1)` 恰为原文 **ω̄**（相对名次）：pos=0 → ω̄=N/(N+1)
  （OOS 榜首）✓；pos=N−1 → ω̄=1/(N+1)（垫底）✓。fail 事件 `ω̄≤0.5` ⟺
  `pos ≥ (N−1)/2` ⟺ 冠军落 OOS 下半区 ⟺ **原文 PBO 事件同事件** ✓。
  原文 logit `λ_c = ln(ω̄/(1−ω̄))` 是 ω̄ 的单调变换，仅用于分布诊断，
  PBO 事件不经过 logit ⇒ 封板不经 logit 直接判事件**行为等价**。
  **差异归因（命名层）**：封板变量名 `λ` 与原文 `λ_c`（logit）同名不同物——
  封板 λ 实为 ω̄。属命名清理项（改名 ω̄ 或加注释），走实现升级不动封板件。
  封板件头 v1.1 修订记录第 5 条自注的"λ 方向与 F3 全部符号仍待逐符号对
  一手原文销案"——**本轮对表完成该待核项**。
  其余待办：S 偶数强制缺失（封板 `b=T//S` 隐式截断已有告警，维持显式化处置）；
  purgedcv 聚合口径核对仅旁证。

### F-A（purge / embargo）— NOT_OPEN（原文层缺口）

- 甲：`splitter.py::purge_split` / `SplitConfig`（`interval` ∈ closed/half_open、
  `embargo_anchor` ∈ max_eval_time/test_fold_end；d4 默认口径逐元素等价）。
- 乙：P4 全文无 `purge/embargo`；契约出自 López de Prado《AFML》书，**公开 PDF 未取得**。
- 状态：只有实现↔实现证据（`tests/test_splitter_equivalence.py`），无原文可裁，维持 NOT_OPEN。

### F4 / F5 / F6（SPA 三档）— **原文全文已取得（2026-12-05），逐符号对拍可开工**

- **原文落盘**：Hansen (2005) JBES 23(4) 365–380 全文 PDF，
  来源 `https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Hansen.pdf`
  （Kevin Sheppard——arch 库作者本人——网站镜像；页眉为 JBES October 2005 排版版）。
  SHA-256 `fb5ada1987f86b1f07d721d6fb1707cf9029c1fa0271d5532dfb791ff8790761`，
  382,192 字节，16 页；全文文本已提取至包外 `F_GATE_SOURCES_v1/hansen2005_spa.txt`。
- **v1 摘要层判定勘误**（F_GATE_PRIMARY_SOURCES §2.5 / §3 F4–F6 行）：
  此前写「lower/consistent/upper 不是 Hansen 原文记号」——**全文证伪**。
  原文 §2.4–Theorem 2 明确使用 `μ̂^l / μ̂^c / μ̂^u` 三档重中心化估计量
  （`μ̂^l_k ≡ min(d̄_k, 0)`、`μ̂^u_k = 0`，且 `μ̂^l ≤ μ̂^c ≤ μ̂^u`）与
  `F^l_n ≤ F^c_n ≤ F^u_n` 分布包络，并称其为 "upper and lower bound for the
  distribution F_c"。arch 的 lower/consistent/upper 三档命名**正对原文 l/c/u**，
  三档对齐从「实现 ↔ 实现」升级为「实现 ↔ 原文记号层」。
- 甲：`metrics.py::spa_report` / `SPAReport`（三档 p-value）；丙：arch/bootstrap.py
  stationary bootstrap（版本 7.2.0 已钉）。
- **原文关键公式（逐字摘自全文提取文本）**：
  - F4 统计量：`T^SPA_n ≡ max[max_{k=1..m} n^{1/2} d̄_k / ω̂_k, 0]`，
    `ω̂²_k` 为 `ω²_k ≡ var(n^{1/2} d̄_k)` 的相合估计（§2.1 推荐项 1）。
  - F5 重中心化：`μ̂^c_k = d̄_k · 1{n^{1/2} d̄_k/ω̂_k ≤ −√(2 log log n)}`（§2.1 推荐项 2；
    §2.4 注明 √(2 log log n) 是能捕捉全部 µ_k=0 备择的最慢速率）。
  - F6 bootstrap：stationary bootstrap of Politis & Romano (1994)，块长几何分布
    参数 `q ∈ (0, 1]`，B 次重采样须大到结果对抽样不敏感（§3 开篇）。
- 待办 A6a：本项目 `spa_report` 的 studentization 与原文 `T^SPA_n` 逐符号对表
  （含 ω̂ 的估计方式、`max(·,0)` 截断位置）。
- 待办 A6b：三档 p-value 的 `μ̂` 实现与原文 `μ̂^l/μ̂^c/μ̂^u` 逐符号对表。
- 待办 A6c：stationary bootstrap 的 q 默认值、随机数流、B 与原文 §3 及 arch 实现三方对表。

### A6a–A6c 对拍结论（2026-12-05 完成，基于 arch 7.2.0 源码 + Hansen 全文）

**符号约定层：一致。** arch `loss_diff = benchmark − models` 与原文
`d_k,t ≡ L_0,t − L_k,t`（正 = 模型 k 更好）同向；本项目 `spa_report` 的
`losses = -R.T` 经 `benchmark − models` 后符号正确。

**A6b 重中心化层：一致（代数等价）。** 原文模拟统计量 ≡ `(mean*−d̄) + μ̂^H`；
arch 模拟统计量 = `mean* − μ̂^arch`。恒等式 `μ̂^arch = d̄ − μ̂^H` 逐档成立：
- arch `lower_mean = max(d̄,0)` = `d̄ − min(d̄,0)` ↔ 原文 `μ̂^l = min(d̄,0)` ✓
- arch `consistent_mean = d̄·1{非 clearly-poor}` = `d̄ − d̄·1{clearly-poor}` ↔
  原文 `μ̂^c = d̄·1{√n d̄_k/ω̂_k ≤ −√(2loglog n)}` ✓
  （arch 筛选阈值 `-sqrt((ω̂²/n)·2·log(log n))` 与原文阈值同构 ✓）
- arch `upper_mean = d̄` = `d̄ − 0` ↔ 原文 `μ̂^u = 0`（LFC）✓
p-value 方向亦吻合：arch lower ≤ consistent ≤ upper ↔ 原文 Corollary 2 讨论
"μ̂^l 的 p 值渐近小于正确值（liberal）；μ̂^u=0 给出保守值"。

**A6a 统计量层：不一致（重大差异）。** 原文观测统计量
`T^SPA_n = max[max_k √n·d̄_k/ω̂_k, 0]`（studentized）。arch 7.2.0 观测统计量为
`max_k d̄_k`（裸最大平均损失差，无 ω̂ 除法），模拟侧同样无 ω̂ 除法
（`arch_spa_720_source.py` L156–157、L180）。**arch 实现的是
"Hansen 重中心化 + Hansen 筛选"版 White RC，不是 Hansen 的 studentized SPA。**

**新发现（超出 A6 清单）：`studentize` 参数在 arch 7.2.0 中是纯标签。**
源码中 `studentize` 仅写入 `_info` 字典（L105–111），对 p-value 无任何作用；
实证验证：同数据同种子 studentize=True/False 输出逐位相同
（lower=0.856, consistent=0.996, upper=1.0）。`_loss_diff_var` 仅用于
consistent 档的 clearly-poor 筛选阈值，不用于统计量标准化。

**A6c bootstrap 层：基本一致。** arch stationary bootstrap = Politis–Romano
(1994) 几何块长（q = 1/block_size），与原文 §3 一致；arch 默认
`block_size = ⌊√T⌋`（L74–75），原文未规定默认 q（只给 q ∈ (0,1] 与最优块长
讨论）⇒ 默认值属实现自由度，须显式声明而非销案。

**对 F 门状态的影响**：F4/F5/F6 的"原文层缺口"已销（原文在手），但逐符号
对表揭示**统计量层 arch ≠ 原文** ⇒ `spa_report` 的三档 p-value 当前对齐的是
"Hansen 变体 RC"而非原文 SPA。处置：本骨架如实记账；是否引入 studentized
统计量（或改名/加注）属实现改进项，走 ROADMAP 版本升级，不动封板件、
不因对拍顺手改代码。

## 2. 原文层缺口清单（谁挡着销案）

| 缺口 | 挡住哪些项 | 解法 |
|---|---|---|
| P1/P2/P4 PDF 字节未落盘（403） | F1/F2/F3 的字节级复核 | 第四站按 §1 URL 自行下载 + 独立复算 SHA-256 |
| ~~P5 Hansen postprint 全文未取得~~ | ~~F4/F5/F6 全部~~ | **已解决（2026-12-05）**：Sheppard 镜像全文 PDF 落盘，SHA-256 已记录 |
| AFML 书章节无公开 PDF | F-A 全部 | 图书实体/合法电子版，暂无技术通道 |

## 3. 本轮增量与不变项

- **增量**：本骨架把「对拍对象三方登记」与「每项缺哪一步」钉死成可执行清单（A1–A6）。
- **不变项**：F 门整体状态仍 `NOT_OPEN`（`report.py::GATE_STATES` 一字未动）；
  无任何 F 项销案；封板件字节未改；`FINAL_DELIVERY_v7.zip` 指纹不变。
