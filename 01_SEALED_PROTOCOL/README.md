# RL for Finance 验收协议 — 落盘归档

## 这是什么

**不是策略库，不是交易框架，不产生 alpha。** 它是一台「验钞机」：输入别人（或自己）的一条回测曲线，输出「在防泄漏切分 + 多重检验校正 + 跨 seed 置信区间之后，这个结论还成不成立」。

更准确地说，本包归档的是**一套可审计协议 + 两代冒烟轮 + 一套 CI 变异电池 + 完整的字节层账目**。能力落点是计算机（形式化验证）与统计（多重检验/实验设计）；金融只到接口层，贡献问题形状，未被验证成结论。

## 目录

```
seal/       D4 封板件：d4_crosscheck v3.1 + 电池 v3 / v3.1
smoke/      冒烟轮：eval_smoke v1 / v1.1 + 两份 stdout 存档
audit/      本侧独立复现与回套脚本（9 构造扫描、变异、2×2 必要性矩阵）
src_axis/   源轴 T1/T2、五梯级 hash_ladder、金丝雀变体
protocol.md 协议定稿：四冻结字段 / 注1→注5补3 / 五站两门 / 七笔账
MANIFEST.md 逐文件哈希、归属、状态、字节层账目
```

## 怎么跑（本包内已验，rc=0）

```bash
cd seal
python3 d4_crosscheck.py          # 门禁 main 7/7 + tie 6/6 + 夹具全绿
python3 mutation_battery.py       # 电池 v3：3 变异全灭 + 刺客隔离击杀
python3 mutation_battery_v31.py   # 电池 v3.1：证词层补丁，读数保持

cd ../smoke
python3 eval_smoke_v11.py         # ALL GREEN (21/21)

cd ../src_axis
python3 hash_ladder.py ../smoke/eval_smoke_v11.py   # R0..R4 五梯级
```

依赖：`numpy`、`pandas`（其余仅标准库）。全部 RNG 种子化（`MASTER=20261203`），numpy 版本入 ledger。

## 这份包最值钱的部分不是代码

是 MANIFEST 里那张**字节层账目**，以及 protocol.md 里的判定纪律：

- 只冻口径，不冻构造性质；数字进 ledger，口径进 protocol。
- 一致性覆盖必须构造、不能观察。
- 公布的指纹是**主张**，不是依据。
- print 只许陈述已断言过的命题；审计发现也是命题，先复现后签字。
- 每类错都有门：工件内哨兵 → CI 电池 → 对方复跑 → 字节交换，外加 F 门 / D 门。

七笔账从「没送达」记到「我公布的哈希自己不对」，⑦ 是新类首案（发布完整性级）、处置预注册、零协商。协议线双签闭线：无悬账、无未披露、无未归因异常（字节层留白为已入账项）。

## 边界（照旧，不粉饰）

- **F 门未开**：F1–F6 逐符号对一手原文（PSR / SR₀ / CSCV λ / RC / SPA / bootstrap 块长）未销案。本包一切读数只作**行为证据**，不作公式正确性证据。
- **D 门未开**：D1 六项 + exception schema v2 未跑；未碰真数据、未核实 universe 退市股、未对 eval_time.unit。
- **不产生**：买卖信号、实盘接口、收益、可投稿结论。
- **字节层**：三笔哈希异常按 MANIFEST 归档。本包是本侧落盘件，**不宣称与你侧公布值字节等同**；源轴已语义级结案（T1≡T2、R4 相等）。

## 下一步不是写代码

按最后一轮定下的动作：先做 2–3 天**覆盖度盘点**（`purgedcv` 1.0.4 / `rliable` / PRUDEX / FinRL-Meta + Contests / e-BH 2009.02824 / CS 1810.08240 / betting 2010.09686 / E-Backtesting 2609.05089 / sequential resetting 2610.09339），产出一页 `coverage.md`，逐格标「用 / 补 / 空」，每格挂一手锚点。

判定规则已预注册：有空位且能写成可证伪主张 → 开工；只剩胶水 → 降级为 B 的评估工具；只有整合 → 交 benchmark 复判表，不宣称新估计量。

**协议已经教完怎么不骗自己，现在该让外部世界告诉你值不值得做。**
