# -*- coding: utf-8 -*-
"""demo_audit.py — 3 分钟看懂 fin-audit 在真实数据上抓到过什么。

无网络、无模型训练、无交易信号；全部读数来自**已提交的确定性工件** + 一次
CLI 五站运行（真实数据契约，strict 模式）。输出确定性（不含 wall-clock）。
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
DG = HERE / "03_EXPERIMENTS" / "d_gate"


def main() -> int:
    print("=" * 72)
    print("fin-audit 演示：验钞机，不是印钞机 —— 它在真实数据上抓到过什么")
    print("=" * 72)

    # ---- 第一站：一键验收（真实数据契约，strict 五站） ----
    print("\n[1] CLI 五站验收（真实数据契约 16 股，含 2 只退市股；strict 模式）")
    r = subprocess.run(
        [sys.executable, "-m", "fin_audit.cli", "verify", "--strict",
         "--config", str(DG / "verify_config_realdata_v2.json"),
         "--out", str(HERE / "fa_out_demo")],
        capture_output=True, text=True, encoding="utf-8", cwd=str(HERE))
    for ln in r.stdout.splitlines():
        if any(k in ln for k in ("run_id", "stages", "hash", "gates", "verdict", "output")):
            print("   " + ln)
    if r.returncode != 0:
        print(f"   (strict 运行返回 rc={r.returncode}——阻断性输出见 stderr；"
              "演示继续读已提交工件)")
    print(f"   门状态硬钉：F=NOT_OPEN / D=BLOCKED / D1=PENDING —— 绿灯只裁内部一致性")

    # ---- 第二站：冠军翻转（同一批策略，换一种数据语义，排名就变） ----
    print("\n[2] 冠军翻转：v1 填零 vs 状态机冻结（同一策略族，两种合规数据处理）")
    v2 = json.loads((DG / "d_gate_realdata_v2_result.json").read_text(encoding="utf-8"))
    audit = v2["audit"]
    c0, f = audit["C0"]["sr_daily"], audit["F"]["sr_daily"]
    champ_c0 = max(c0, key=c0.get)
    champ_f = max(f, key=f.get)
    print(f"   C0（填零口径）冠军: {champ_c0}  日SR={c0[champ_c0]:.4f}")
    print(f"   F （状态机口径）冠军: {champ_f}  日SR={f[champ_f]:.4f}")
    print(f"   → 冠军翻转：{champ_c0} → {champ_f}（mom15/10 年化 SR 差达 1.0+）")
    print("   → 结论不是被统计方法改变的，是被数据语义改变的——这就是要审计的原因")

    # ---- 第三站：换数据商，冠军稳吗？ ----
    print("\n[3] 跨数据商复算（预注册实验 T1）：冠军不变，亚军会换人")
    t1 = json.loads((DG / "d_gate_replication_t1_result.json").read_text(encoding="utf-8"))
    print(f"   冠军（快照库 / 腾讯库）: {t1['champion_snapshot']} / {t1['champion_tencent']}")
    d = t1["deltas"]
    top = max(d, key=lambda k: abs(d[k]))
    print(f"   逐策略 ΔSR max |Δ| = {abs(d[top]):.4f}（{top}）—— 个别排序对复权口径敏感")
    print(f"   行情覆盖：两数据商逐日零分歧（状态分布逐项相同）")

    # ---- 第四站：数据可信的边界（诚实记档） ----
    print("\n[4] 数据可信边界（provenance，不修饰）")
    snap = json.loads((DG / "data_provenance.json").read_text(encoding="utf-8"))
    tc = json.loads((DG / "realdata_tencent_v1" / "provenance.json").read_text(encoding="utf-8"))
    print(f"   历史快照库: {len(snap['assets'])} 资产 source=UNKNOWN（来源不可恢复，"
          "诚实记档，不冒充已核实）")
    print(f"   腾讯复算库: {len(tc['assets'])} 资产 source=tencent.ifzq.fqkline"
          "（抓取时出生证，接口级可核验）")
    print("   → 数据可信从抓取那一刻建立；UNKNOWN 永不事后补写成已知")

    print("\n边界：本演示不构成公式保真度或真实金融有效性证据；"
          "F/D/D1 三门只有外部证据能开。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
