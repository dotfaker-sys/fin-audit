# -*- coding: utf-8 -*-
src='/data/workspace/coverage_v1_5.md'
dst='/data/workspace/coverage_v1_6.md'
L=open(src,encoding='utf-8').read().splitlines()

h_ver=next(i for i,l in enumerate(L) if l.startswith('> **版本 v1.5'))
h_b15=next(i for i,l in enumerate(L) if l.startswith('### v1.5 修订记录'))
h_h1 =next(i for i,l in enumerate(L) if l.startswith('### 候选 H1'))
h_h2 =next(i for i,l in enumerate(L) if l.startswith('### 检查项（原 H2 降级）'))

NEW_VER='> **版本 v1.6（第七轮审查：H1-only 修订，2026-12-04）**：按第七轮「第八轮只需要处理的事项」，只修第 4 节 H1 的 B / D / G；A、C、E、F、H 逐字未动，H 三门槛逻辑保持 v1.5 原文。全部历史修订记录块、第 0/1/2/3/5/6/7/8 节、分工、协议冻结状态、历史审计记录、停止规则原文、九项 Verdict 与零 GAP 判定**逐字未动**。第七轮裁定：文件身份与 `428=428` 均独立复核通过；H1 仍不通过，整份不签字。本版不请求整份验收。'

V16_BLOCK=r'''### v1.6 修订记录（第七轮审查：H1 仍不通过，只修 B / D / G）

> 第七轮对 `coverage_v1_5.md` 本体独立复算身份通过（82,035 bytes / 47,105 chars / 664 lines / `be9d44cf87b8b346`），并**独立复算了 `428=428` 剥离对拍 + A/C/E/F/H 逐小节比较**，不再只是我方自检件证据。本轮我侧复核：v1.5 完整 SHA-256 与第七轮公布值 `be9d44cf87b8b3461e73059d5bf96f9aaff5adbd31033262184d2666b5137e40` **逐字符一致**。
>
> 第七轮裁定：A / C / E / F 通过，H 逻辑通过且保持原文；B / D / G 部分通过；**H1 总体不通过，整份不签字**。本版只修三项：B/G 设计备择值、G 置信区间构造、D 全局 filtration 严格包含关系。不重写 A、C、E、F、H；不重开 H2；不动 `protocol.md`；不跑 Monte Carlo、不训练模型、不接 API、不写实验代码、不新增 GAP。

| 小节 | 第七轮阻断 | v1.6 处置 |
|---|---|---|
| B + G | 写了 `1−β` 却没定义功效针对哪个真实 FDR；边界 `p_0=α+Δ_min` 上拒绝概率至多显著性水平附近 | 引入 `p_design = α + Δ_min + η`（`η>0`），功效与 `N` 针对 `p_design` 计算；明确区分「最小有意义超标阈值」与「希望足够概率检出的真实效应」；`N = N(α, δ, Δ_min, η, 1−β, 主配置)` |
| G | 把 `[L,U]` 称为「单侧 `1−δ` 精确二项区间」却同时用上下界；联合覆盖率未规定 | 预注册改用**双侧 `1−δ` 精确二项区间（Clopper–Pearson）**，`L` 为下 `δ/2` 界、`U` 为上 `1−δ/2` 界，联合覆盖 ≥ `1−δ`；备选方案=两个单侧界按 Bonferroni 各分配 `δ/2`；明写「不得把两个单侧界直接称作一个单侧区间」 |
| D | 「全局 filtration 不含 `ε_{t+1}`」不自动意味着独立；未逐项约束所有本地流与 `ledger_t` 的信息来源 | 定义自然联合 filtration `H_t = σ(G_0^*, Z_0..Z_t, ε_1..ε_t)`；约束 `F_t^{local,A} ⊆ H_t`、`F_t^{local,B} ⊆ H_t`、`ledger_t` 为 `H_t`-可测 ⇒ `F_t^{global} ⊆ H_t`；由 `{ε}` iid + `G_0^*` 独立得 `ε_{t+1} ⊥ H_t`，再用塔性严格推出 `E[ε_{t+1}|F_t^{global}]=0` 与 `E[A_{t+1}|F_t^{global}]=cZ_t` |

- **D 节旧论证如实降级**：v1.5 由「不含 `ε_{t+1}`」直接写 `E[ε_{t+1}|F^global]=0` **不成立**——信息集不直接含未来变量，仍可能含与未来变量相关的信号；条件期望是否为零取决于独立性或明确的包含关系，而非变量是否可测（第七轮）。本版保留这句话作为被修正记录，不静默洗掉。
- **E 节通过、保持**：`E_A` 触发/未触发两口径、实验 B 为 V2 唯一主检验对象、A 不得合并进 V2 —— 第七轮判定无逻辑问题，逐字不动。
- **H 节逐字沿用 v1.5**（含其局部历史状态措辞）；当前有效整份状态以本版本行与本记录块为准，不静默改 H。
- **代际留白更新**：`v1.4 → v1.5` 的 `428=428` 已由第七轮**独立复核通过**，不再是单方证据；`v1.3 → v1.4` 的 `408=408` 仍只有我方自检件证据（验收方第六轮指出未收到 v1.3 本体，第七轮亦未报告复核该项），维持单方标注。本版另给 `v1.5 → v1.6` 剥离对拍供独立复算。
- **口径衔接**：第 7 节「建议顺序」与第 8 节「6 步可复现反例构造」为早期概要，保留原文；H1 实验结构以第 4 节 v1.6 的 A–H 小节为准。
- **Bailey 主页**：仍只作作者与系列工作锚点，全页无 SR₀ / DSR 公式；F2 逐符号待核，本轮未动已通过正文。
- **未归因项维持**：首轮挂载层「按路径命中旧副本」的内部机制，第三/四/五/六/七轮均无法由附件独立证明，属我方交付记录，**未独立归因**。

'''.splitlines()

B_NEW=r'''#### B. 有边界的研究假设（第七轮：补设计备择值）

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

**第六轮修正（预注册不是装饰）**：正式主判据必须对应 `H_1^MC`，即单侧置信下界 `> α + Δ_min` 才支持「达到预注册的实质性超标备择」；仅 `下界 > α` 只能作辅助判断「存在小幅超标」，**不得替代主假设检验**。`Δ_min` 在正式实验前写死，不许事后调。`[0.06,0.075]`（`α=0.05, Δ_min=0.03`）只支持 FDR 高于 α，不支持达到 `0.08`。

**第七轮补全：设计备择值（功效必须针对它）**。定义

```
p_0      = α + Δ_min                  # 主假设边界：最小有意义超标阈值
p_design = α + Δ_min + η,   η > 0    # 设计备择值：希望实验有足够概率检出的真实 FDR
```

理由（第七轮）：若真实 FDR 恰等于 `p_0`，要求置信下界**严格大于** `p_0` 才拒绝，边界上拒绝概率至多处于检验显著性水平附近，**达不到预注册的高功效 `1−β`**。故「写了 `1−β`」不等于功效设计完整；必须把 `p_0`（阈值）与 `p_design`（希望检出的真实效应）分开。

**样本量规划（预注册）**：

```
N = N(α, δ, Δ_min, η, 1−β, 主配置)
```

功效 `1−β` 针对 `p_design` 计算，不是针对 `p_0`。`η`、`β`/`1−β`、`N` 与 `Δ_min` 一并在正式实验前写死，不许看到结果后补；用途是避免「模拟 FDR 比 α 高一点点」在「实质性失控」与「有限重复微小偏差」之间含混。

'''.splitlines()

D_NEW=r'''#### D. 跨期概率模型 + 单流反例（第七轮：全局 filtration 严格包含关系）

**模型与参数范围（第六轮阻断项 2，保留）**：

```
ρ ∈ (0,1)
c = ρ / (ρ + √(1−ρ²))
d = √(1−ρ²) / (ρ + √(1−ρ²))
B_t      = Z_t
A_{t+1}  = c·Z_t + d·ε_{t+1}
```

`{Z_t}` 与 `{ε_t}` 为**两组跨时间 iid、相互独立**的 Rademacher 序列。`ρ∈(0,1)` ⇒ 分母 `ρ+√(1−ρ²)>0`、`c>0`、`d>0`、`c+d=1`。由此

```
|A_{t+1}| ≤ c·|Z_t| + d·|ε_{t+1}| = c + d = 1
M_1 = 1 + ½·A_1 ≥ 1 − ½ = 1/2 > 0
```

**不能只写 `c>0`（第六轮反例保留）**：若 `ρ<0`，分母可为负，可能出现 `c>0` 但 `d<0` 且 `|c|+|d|>1`；此时 `c+d=1` 仍成立，却不能推出 `|A_1|≤1` 与财富非负。

**旧论证降级（第七轮核心批评，如实留档）**：v1.5 写「全局 filtration **不含** `ε_{t+1}`」并据此直接得 `E[ε_{t+1}|F_t^{global}]=0`——**不成立**。信息集即使不直接包含未来变量，也可能包含与未来变量相关的信号；「不含某随机变量」不自动意味着与其独立。条件期望是否为零取决于**独立性**或**明确的包含关系**，而非变量是否可测。本版改用下面的严格链条。

**自然联合 filtration 与包含关系（第七轮要求）**：

```
G_0   := F_0^{local,A}
G_0^B := F_0^{local,B}
G_0^* := σ(G_0, G_0^B)
假设 G_0^* ⊥ ( {Z_t}_{t≥0}, {ε_t}_{t≥1} )          # 初始信息与两序列独立

H_t   := σ(G_0^*, Z_0, …, Z_t, ε_1, …, ε_t)        # 自然联合 filtration
```

逐项约束（D 节只含 A、B 两流，`i∈{A,B}`）：

```
F_0^{local,A} = G_0
F_t^{local,A} = σ(G_0, A_1, …, A_t),   A_s = c·Z_{s−1} + d·ε_s  (s≤t)   ⇒  F_t^{local,A} ⊆ H_t
F_t^{local,B} = σ(G_0^B, B_0, …, B_t), B_s = Z_s                      ⇒  F_t^{local,B} ⊆ H_t
ledger_t      为 H_t-可测（适应于 H_t），不得引入 ε_{t+1} 或 Z_{t+1} 的函数
Z_t           对 H_t 可测（由定义）

F_t^{global} = σ( ∪_{i∈{A,B}} F_t^{local,i}, Z_0, …, Z_t, ledger_t ) ⊆ H_t
```

**推广边界**：任何把本构造推广到 G 流的多流实验，须**逐流**给出 `F_t^{local,i} ⊆ H_t` 的约束（且 `ledger_t` 仍 `H_t`-可测）；否则本节推导不自动成立。D 节不替多流实验预先背书。

**严格条件期望链条**：

```
{ε} 跨时间 iid、{Z} 跨时间 iid、两序列相互独立、G_0^* 独立于两者
  ⇒  ε_{t+1} ⊥ H_t
  ⇒  E[ε_{t+1} | H_t] = 0
  ⇒  E[ε_{t+1} | F_t^{global}]
     = E[ E[ε_{t+1} | H_t] | F_t^{global} ] = 0                （塔性，F_t^{global} ⊆ H_t）
  ⇒  E[A_{t+1} | F_t^{global}] = c·Z_t + d·0 = c·Z_t
```

本地一侧：`F_t^{local,A} ⊆ σ(G_0, Z_0..Z_{t−1}, ε_1..ε_t)`，由 iid 与 `G_0` 独立得 `Z_t ⊥ F_t^{local,A}`、`ε_{t+1} ⊥ F_t^{local,A}`，故

```
E[A_{t+1} | F_t^{local,A}] = c·E[Z_t|F_t^{local,A}] + d·E[ε_{t+1}|F_t^{local,A}] = 0
```

`Z_t=+1` 为正概率事件 ⇒ C2 的「正概率事件上违反全局超鞅条件」成立。

**停时非本地性（形式化）**：`τ = 1 若 Z_0=+1；τ = 0 若 Z_0=−1`。由 `F_0^{local,A}=G_0 ⊆ G_0^*` 且 `G_0^* ⊥ Z_0`，

```
{τ ≤ 0} = {Z_0 = −1} ∈ F_0^{global}
{τ ≤ 0} = {Z_0 = −1} ∉ F_0^{local,A}
```

该事件概率 `1/2` 且与 `G_0` 独立，不可能是 `F_0^{local,A}` 中的事件 ⇒ `τ` **严格不是** A 流的本地停时。

**单流反例（第五轮代数验算成立；v1.5 补参数，v1.6 补 filtration 前提）**：

```
M_0 = 1,   M_1 = 1 + ½(c·Z_0 + d·ε_1)       （λ = ½ ≥ 0，满足 C3）
τ = 1 若 Z_0 = +1； τ = 0 若 Z_0 = −1

E[M_τ] = ½·E[1 + ½(c + d·ε_1) | Z_0=1] + ½·1
       = ½(1 + c/2) + ½ = 1 + c/4 > 1
```

验算要点：`ε_1` 条件均值为零；`τ=0` 时财富即 `M_0=1`；`ρ∈(0,1) ⇒ c>0,d>0`；`|A_1|≤1 ⇒ M_1≥1/2>0`。本地合法性由 `E[A_{t+1}|F_t^{local,A}]=0` 保证；全局漂移 `E[A_{t+1}|F_t^{global}]=c·Z_t` 由上面的塔性链条保证。

> **边界（必须保留）**：补齐 filtration 条件后，本节仍只证明 **D 节指定构造的单流机制**，**不是多假设 FDR 反例**，不证明 V2。V1 是否完整通过仍按验收方裁定，不由本节自行盖章；原论文双流例子同样只是 stopped e-value 失效、仍满足单检验尾概率界。

'''.splitlines()

G_NEW=r'''#### G. 判定规则预注册（第七轮：设计备择值 + 置信区间构造）

**符号分层写死**：

```
α        = FDR 控制目标（检验本身的水平）
δ        = 置信区间的错误概率
β        = 对 H_1^MC 预注册的 II 类错误概率；目标功效 = 1−β
Δ        = FDR − α                       （效应量）
Δ_min    = 最小有意义超标幅度            （正式实验前写死）
p_0      = α + Δ_min                    （主假设边界）
η        > 0                            （设计余量，正式实验前写死）
p_design = α + Δ_min + η                （功效计算针对的真实 FDR）
[L, U]   = 双侧 1−δ 精确二项区间（见下）
```

**置信区间构造（第七轮：术语与联合覆盖钉死）**：v1.5 把 `[L,U]` 称为「**单侧** `1−δ` 精确二项区间」却同时用 `L` 和 `U` 作两侧判断——**不严谨**：单侧区间通常只提供一个方向的界，两个单侧界直接合称一个单侧区间时联合覆盖率未规定。本版预注册采用：

```
[L, U] = 双侧 1−δ 精确二项区间（Clopper–Pearson）
         L = 下 δ/2 置信界，U = 上 1−δ/2 置信界
         联合覆盖率 ≥ 1−δ
```

**备选（须在预注册时二选一并写死）**：分别构造下 `1−δ/2` 单侧界与上 `1−δ/2` 单侧界，按 Bonferroni 分配错误概率，联合覆盖 ≥ `1−δ`。**不得把两个单侧界直接称作一个单侧区间**。主判据所用 `L`/`U` 必须与所选构造一致。

- 全 H0 每次模拟记 `1{R>0}` 的 Bernoulli 变量，`FDR̂` 即其均值（E 节口径）；
- **正式主判据（对应 B 节 `H_1^MC`）**：
  - `L > α + Δ_min` → **支持预注册的实质性超标备择**；
  - `U ≤ α` → **支持 FDR 控制目标成立 / 证伪超标**；
  - 其他情况 → **不确定**，或只能辅助报告存在小幅超标，不得宣称达到预注册效应。
- **辅助判断（不得替代主判据）**：若 `α < L ≤ α + Δ_min`，可报告「FDR 高于 α」，但**不能**宣称支持 `H_1^MC`；`α=0.05, Δ_min=0.03, [0.06,0.075]` 即属此类。
- **样本量规划（对应 B 节设计备择值）**：固定主实验重复次数前，按

  ```
  N = N(α, δ, Δ_min, η, 1−β, 主配置)
  ```

  以 **`p_design = α+Δ_min+η`** 为功效计算点，目标功效 `1−β`；**不是**以边界 `p_0=α+Δ_min` 为计算点（边界上拒绝概率至多显著性水平附近，达不到高功效）。`η`、`β`/`1−β`、`N` 与 `Δ_min` 一起预注册。实验前写死；**禁事后加重复次数**直到下界越过阈值；边看边跑须改用有效序贯置信区间。
- 多个 `T_max`/`G`/下注参数/停止规则时**预指定一个主要配置**，其余探索性，不得挑最显著冒充确认性结论；
- 模拟重复过程若用数据依赖停止规则，模拟层置信区间仍须有效——统计模拟不因重复数大自动获得任意停止许可。

'''.splitlines()

base = L[:h_ver] + [NEW_VER] + L[h_ver+1:h_b15] + V16_BLOCK + L[h_b15:]

r_h1 = next(i for i,l in enumerate(base) if l.startswith('### 候选 H1'))
r_h2 = next(i for i,l in enumerate(base) if l.startswith('### 检查项（原 H2 降级）'))
H1 = base[r_h1:r_h2].copy()

for i,l in enumerate(H1):
    if l.startswith('### 候选 H1') and 'v1.5' in l:
        H1[i]=l.replace('v1.5','v1.6'); break
for i,l in enumerate(H1):
    if l.startswith('> **验收状态**'):
        H1[i] = ('> **验收状态**：第七轮文件身份与 `428=428` 均独立复核通过；A / C / E / F 通过，H 逻辑通过并保持原文；'
                 'B / D / G 部分通过（功效缺设计备择值、置信区间构造术语不严、全局 filtration 缺包含关系）。'
                 '**H1 仍不通过，整份文件暂不签字**。本版只修 B / D / G，不请求整份验收；等第八轮按 A–H 逐段攻击。'
                 '最难一步（单流 stopped e-value 失效 → 预注册可复现全 H0 多流 FDR 超标）仍未走完。')
        break

def replace_section(lines, start_prefix, end_prefix, new_lines, label):
    s = next(i for i,l in enumerate(lines) if l.startswith(start_prefix))
    e = len(lines)
    for i in range(s+1, len(lines)):
        if lines[i].startswith(end_prefix) or lines[i].startswith('### 检查项'):
            e=i; break
    old=lines[s:e]
    print(f'{label}: replace segment {s+1}..{e} ({len(old)}→{len(new_lines)})')
    return lines[:s] + new_lines + [''] + lines[e:]

# 从后往前，避免下标漂移；E 保持原样（第七轮通过）
H1 = replace_section(H1, '#### G.', '#### H.', G_NEW, 'G')
H1 = replace_section(H1, '#### D.', '#### E.', D_NEW, 'D')
H1 = replace_section(H1, '#### B.', '#### C.', B_NEW, 'B')

R = base[:r_h1] + H1 + base[r_h2:]
open(dst,'w',encoding='utf-8').write('\n'.join(R)+'\n')

# ---- 一致性校验 ----
R2=open(dst,encoding='utf-8').read().splitlines()
def section(lines,s_prefix,e_prefix):
    s=next(i for i,l in enumerate(lines) if l.startswith(s_prefix)); e=len(lines)
    for i in range(s+1,len(lines)):
        if lines[i].startswith(e_prefix) or lines[i].startswith('### 检查项'):
            e=i; break
    return lines[s:e]
S15=L[h_h1:h_h2]
h1b=next(i for i,l in enumerate(R2) if l.startswith('### 候选 H1'))
h2b=next(i for i,l in enumerate(R2) if l.startswith('### 检查项（原 H2 降级）'))
S16=R2[h1b:h2b]
pairs=[('A','#### A.','#### B.'),('C','#### C.','#### D.'),('E','#### E.','#### F.'),
       ('F','#### F.','#### G.'),('H','#### H.','### 检查项')]
print('--- untouched ---')
for tag,s,e in pairs: print(f'  {tag} unchanged =', section(S15,s,e)==section(S16,s,e))
print('--- changed ---')
for tag,s,e in [('B','#### B.','#### C.'),('D','#### D.','#### E.'),('G','#### G.','#### H.')]:
    print(f'  {tag} changed =', section(S15,s,e)!=section(S16,s,e))

# 剥离对拍 v1.5 → v1.6
r_ver=next(i for i,l in enumerate(R2) if l.startswith('> **版本 v1.6'))
r_b16=next(i for i,l in enumerate(R2) if l.startswith('### v1.6 修订记录'))
r_b15=next(i for i,l in enumerate(R2) if l.startswith('### v1.5 修订记录'))
v15_stripped=L[:h_ver]+L[h_ver+1:h_h1]+L[h_h2:]
v16_stripped=R2[:r_ver]+R2[r_ver+1:r_b16]+R2[r_b15:h1b]+R2[h2b:]
print('strip equal v1.5→v1.6 =', v15_stripped==v16_stripped,
      '| v15 =',len(v15_stripped),'| v16 =',len(v16_stripped))
if v15_stripped!=v16_stripped:
    import difflib
    for d in list(difflib.unified_diff(v15_stripped,v16_stripped,n=1))[:25]: print(' ',d)
