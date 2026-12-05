# -*- coding: utf-8 -*-
src='/data/workspace/coverage_v1_4.md'
dst='/data/workspace/coverage_v1_5.md'
L=open(src,encoding='utf-8').read().splitlines()

h_ver=next(i for i,l in enumerate(L) if l.startswith('> **版本 v1.4'))
h_b14=next(i for i,l in enumerate(L) if l.startswith('### v1.4 修订记录'))
h_h1 =next(i for i,l in enumerate(L) if l.startswith('### 候选 H1'))
h_h2 =next(i for i,l in enumerate(L) if l.startswith('### 检查项（原 H2 降级）'))

NEW_VER='> **版本 v1.5（第六轮审查：H1-only 修订，2026-12-04）**：按第六轮「下一版只需要修这几处」，只修第 4 节 H1 的 B / D / E / G；A、C、F 与 H 三门槛逻辑保持 v1.4 原文，H 节逐字未动。前五轮历史修订记录块、第 0/1/2/3/5/6/7/8 节、分工、协议冻结状态、历史审计记录、停止规则原文、九项 Verdict 与零 GAP 判定**逐字未动**。第六轮裁定：文件身份通过；H1 仍不通过，整份不签字。本版不请求整份验收。'

V15_BLOCK=r'''### v1.5 修订记录（第六轮审查：H1 仍不通过，只修 B / D / E / G）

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

'''.splitlines()

B_NEW=r'''#### B. 有边界的研究假设（第六轮：判定规则对应 `Δ_min`）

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

'''.splitlines()

D_NEW=r'''#### D. 跨期概率模型 + 单流反例（第六轮：参数范围与 filtration 完整定义）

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

其中 `ledger_t` 为截至 t 已产生、对当前决策可用且适应于自然联合 filtration 的累计信息，不含未来停止结果或事后审计记录；`F_t^{global}` 含 `Z_t`（因 `B_t=Z_t`）但**不含 `ε_{t+1}`**。对 t=0，全局 filtration 含 `Z_0`。

由 `A_s = c·Z_{s-1} + d·ε_s (s≤t)` 可知 `F_t^{local,A}` 只由 `G_0` 与 `{Z_0,…,Z_{t-1}, ε_1,…,ε_t}` 的函数生成；iid 与 `G_0` 独立 ⇒ 它独立于 `Z_t` 与 `ε_{t+1}`，故

```
E[A_{t+1} | F_t^{local,A}] = c·E[Z_t | F_t^{local,A}] + d·E[ε_{t+1} | F_t^{local,A}] = 0
E[A_{t+1} | F_t^{global}]  = c·Z_t + d·E[ε_{t+1} | F_t^{global}] = c·Z_t
```

`Z_t=+1` 为正概率事件，故 C2 的「正概率事件上违反全局超鞅条件」成立。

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

> **边界（必须保留）**：本节通过的是 **D 节指定构造的单流机制**（主体代数 + 参数范围 + filtration 生成关系已写入），**不是多假设 FDR 反例**，不证明 V2。V1 是否完整通过仍按验收方裁定，不由本节自行盖章；原论文双流例子同样只是 stopped e-value 失效、仍满足单检验尾概率界。

'''.splitlines()

E_NEW=r'''#### E. 两个实验分开（第六轮：完整停止后财富与 V2 主检验对象）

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

'''.splitlines()

G_NEW=r'''#### G. 判定规则预注册（第六轮：判据对应 `Δ_min` 与功效）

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

'''.splitlines()

# ---- 组装：版本行 + v1.5 记录块，其余先在 v1.4 基线上 ----
base = L[:h_ver] + [NEW_VER] + L[h_ver+1:h_b14] + V15_BLOCK + L[h_b14:]

# ---- 在 H1 小节内做局部替换 ----
r_h1 = next(i for i,l in enumerate(base) if l.startswith('### 候选 H1'))
r_h2 = next(i for i,l in enumerate(base) if l.startswith('### 检查项（原 H2 降级）'))
H1 = base[r_h1:r_h2].copy()

# H1 标题：仅版本号
for i,l in enumerate(H1):
    if l.startswith('### 候选 H1') and 'v1.4' in l:
        H1[i]=l.replace('v1.4','v1.5')
        break

# 顶部验收状态行
for i,l in enumerate(H1):
    if l.startswith('> **验收状态**'):
        H1[i] = ('> **验收状态**：第六轮 A 通过 / C3 数学修复通过 / F·H 结构修订通过；B / D / E / G 部分通过，'
                 '其中 D 主体代数成立但参数范围与 filtration 定义仍不充分；**H1 仍不通过，整份文件暂不签字**。'
                 '本版按第六轮只修 B / D / E / G，H 三门槛逻辑保持 v1.4 原文不改，不请求整份验收；'
                 '等第七轮按 A–H 逐段攻击。最难一步（单流 stopped e-value 失效 → 预注册可复现全 H0 多流 FDR 超标）仍未走完。')
        break

def replace_section(lines, start_prefix, end_prefix, new_lines, label):
    s = next(i for i,l in enumerate(lines) if l.startswith(start_prefix))
    e = next(i for i,l in enumerate(lines) if i>s and (l.startswith(end_prefix) or l.startswith('### 检查项')))
    old = lines[s:e]
    assert old, f'{label} old empty'
    print(f'{label}: replace L{s+1}..L{e} ({len(old)}→{len(new_lines)} lines in H1 segment)')
    return lines[:s] + new_lines + [''] + lines[e:]

# 按从后往前替换，避免下标漂移
H1 = replace_section(H1, '#### G.', '#### H.', G_NEW, 'G')
H1 = replace_section(H1, '#### E.', '#### F.', E_NEW, 'E')
H1 = replace_section(H1, '#### D.', '#### E.', D_NEW, 'D')
H1 = replace_section(H1, '#### B.', '#### C.', B_NEW, 'B')

R = base[:r_h1] + H1 + base[r_h2:]
open(dst,'w',encoding='utf-8').write('\n'.join(R)+'\n')

# ---- 一致性校验 ----
R2 = open(dst,encoding='utf-8').read().splitlines()
def section(lines, s_prefix, e_prefix):
    s=next(i for i,l in enumerate(lines) if l.startswith(s_prefix))
    e=len(lines)
    for i in range(s+1, len(lines)):
        if lines[i].startswith(e_prefix) or lines[i].startswith('### 检查项'):
            e=i
            break
    return lines[s:e]
# v1.4 原 H1 内的 A/C/F/H
H1_14 = L[h_h1:h_h2]
A14, C14, F14, H14 = (section(H1_14,'#### A.','#### B.'), section(H1_14,'#### C.','#### D.'),
                      section(H1_14,'#### F.','#### G.'), section(H1_14,'#### H.','### 检查项'))
H1_15 = R2[next(i for i,l in enumerate(R2) if l.startswith('### 候选 H1')):
           next(i for i,l in enumerate(R2) if l.startswith('### 检查项（原 H2 降级）'))]
A15, C15, F15, H15 = (section(H1_15,'#### A.','#### B.'), section(H1_15,'#### C.','#### D.'),
                      section(H1_15,'#### F.','#### G.'), section(H1_15,'#### H.','### 检查项'))
print('A unchanged =', A14==A15, '| C unchanged =', C14==C15,
      '| F unchanged =', F14==F15, '| H unchanged =', H14==H15)

# 剥离对拍：v1.4 剥离「版本行 + H1」；v1.5 剥离「版本行 + v1.5 块 + H1」
r_ver=next(i for i,l in enumerate(R2) if l.startswith('> **版本 v1.5'))
r_b15=next(i for i,l in enumerate(R2) if l.startswith('### v1.5 修订记录'))
r_b14=next(i for i,l in enumerate(R2) if l.startswith('### v1.4 修订记录'))
r_h1b=next(i for i,l in enumerate(R2) if l.startswith('### 候选 H1'))
r_h2b=next(i for i,l in enumerate(R2) if l.startswith('### 检查项（原 H2 降级）'))
v14_stripped = L[:h_ver] + L[h_ver+1:h_h1] + L[h_h2:]
v15_stripped = R2[:r_ver] + R2[r_ver+1:r_b15] + R2[r_b14:r_h1b] + R2[r_h2b:]
print('strip equal v1.4→v1.5 =', v14_stripped==v15_stripped,
      '| v14 =',len(v14_stripped),'| v15 =',len(v15_stripped))
if v14_stripped!=v15_stripped:
    import difflib
    for d in list(difflib.unified_diff(v14_stripped,v15_stripped,n=1))[:25]: print(' ',d)
