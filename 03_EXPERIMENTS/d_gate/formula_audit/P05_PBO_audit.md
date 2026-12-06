# P0-5 销案文件（二）：PBO（Probability of Backtest Overfitting, CSCV）四对拍

> 状态：**实现级对拍完成；一手原文逐字核对未完成**——F 门维持 NOT_OPEN。
> 对拍对象：`fin_audit/metrics.py::pbo_report`；读数出处：`d_gate_realdata_v3_result.json` audit 块。

## 1. 公式（陈述口径；一手原文核对状态如实标注）

CSCV（Combinatorially Symmetric Cross-Validation）：

1. 策略收益矩阵按时间切分为 S 个等长子块（实现 S=4，组合数 C(S, S/2)=6）
2. 每个组合 λ：训练块组合训练选优 → 验证块组合外测；记相对排名 O_n = rank/N
3. λ 的过拟合统计 logit λ* = ln( Ō/(1−Ō) )，Ō = 平均验证期相对排名
4. PBO = #{λ : λ* ≥ 0} / 组合数——即「训练选优者在验证期跑输中位数」的对称概率

**一手原文核对状态**：Bailey, Borwein, López de Prado, Zhu (2017, Journal of Computational Finance) 原文逐字核对 = **待核**。同上：本文件公式是实现依据的陈述，非原文引用。

## 2. 假设

| 假设 | 核查 |
|---|---|
| 子块时间排列对收益序列的平稳性近似成立 | 611 日/4 块 ≈ 153 日/块；重尾收益下 CSCV 读数为近似口径 |
| 排名对称性（训练/验证互换） | CSCV 定义自带 |
| S 的选择不翻转结论 | v2 实测 S=4；S 敏感性未测——如实记为限制 |

## 3. 输入（v3 实测）

- 与 DSR 同一收益矩阵；`pbo_report(RT, S=4)`
- 读数：v2 遗留 PBO=0.167（F 口径），v3 回归锚下输入逐位一致 ⇒ 读数可复算

## 4. 实现↔公式逐符号对照

- 切分 → 组合枚举 → 训练/验证排名 → logit → 频率统计：逐符号 ✓（metrics.py 实现顺序与公式一致）
- 已知差异：无新增（v2 F 门对拍遗留项不变）
- 独立复算路径：v3 result 的 srs 输入可由报告重建收益矩阵后重跑 pbo_report 复算

## 5. 处置与剩余待办

- 实现级对拍：**完成**
- 一手原文逐字核对：**未完成**；S 敏感性（S=6/8）未跑——列入 F 门销案前置清单
- 同 DSR：完成原文核对前不宣称「已销案的标准方法」
