# MANIFEST — FINAL_DELIVERY（全量，v7 / v1.0.0）

> 机器生成。哈希取自包内文件本体；自检件只作交叉索引，不替代对 Markdown 本体独立复算。
> 本 MANIFEST 自身不列入清单；清单 158 条 + 本文件 = 包内 159 条目（打包时等式断言已验）。
> 文本文件的哈希按 LF 归一后计算（见 `.gitattributes`），二进制按原字节。

## 规模

```
清单条目     158   (+ 本 MANIFEST = 包内 159)
唯一内容     115
同源组       39
清单总字节   2,505,553
```

> **v2**：`pyproject.toml` + `fin_audit/` 路径解耦；五脚本解除硬编码与 CWD 依赖。
> **v3**：蓝图 `rev1` HTML（8 处修订）+ `splitter.py` / `guards.py` + `tests/`（24 passed）。
> **v4 / v0.2.0**：行动清单 03 — `metrics.py`、`test_metrics_alignment.py`、
>   `implementation_alignment.md`、`blueprint_rev2.html`、`PATCH_NOTES_v4.md`（含 ⑧ 号账）。
> **v5 / v0.3.0**：行动清单 04 — `prereg.py`、`panel.py`、`d_gate.py`（零字面量守卫 +
>   自动 exception schema v2）、合成面板夹具、`test_panel_dgate.py`、`blueprint_rev3.html`。
> **v6 / v0.4.0**：行动清单 06 — `aggregate.py`（`rliable 1.2.0`）、`ebh.py`、
>   `test_aggregate_ebh.py`（16 条）、`blueprint_rev4.html`。
> **v7 / v1.0.0（工程线收口）**：行动清单 07 — `cli.py`（`fin-audit verify` 五站串行）、
>   `report.py`（22 项 SHA-256 账目 + 自检 0 偏差 + 自指边界 + 确定性报告）、
>   `03_EXPERIMENTS/cli_fixture/`、`test_cli_report.py`（15 条）、
>   `blueprint_rev5.html`、`PATCH_NOTES_v7.md`。
> **⑧ 发布治理层**：`LICENSE` / `NOTICE` / `CITATION.cff` / `SECURITY.md` / `README.md` /
>   `.gitignore` / `.gitattributes` / `REQUIREMENTS_LOCKED.txt`，为 GitHub 发布新增，不属交付本体。
> **`pyproject` 已升 `1.0.0`** 并注册 `[project.scripts] fin-audit`；
> `rev1` `425c2345` / `rev2` `3a5c8e5e` / `rev3` `78bc210f` / `rev4` `02ecf083` 四快照不回改。
> **R5 撤回「不可篡改审计报告」**：哈希只提供可独立复算的篡改检测，非伪造性归第四站复跑。
> **四个里程碑全部走完，但 F 门 / D 门一扇都没开**：05 真实行情 BLOCKED、
>   F1–F6 逐符号待一手原文、D1 六项 PENDING。工具链完工 ≠ 验收完成。
> `01_SEALED_PROTOCOL/` 17 个 .py 与历史 zip 逐字节对拍 **0 改动**。

## 逐文件清单

| 包内路径 | bytes | lines | sha256[:16] | 归属线 | 同源组 |
|---|---:|---:|---|---|---|
| `.gitattributes` | 85 | 6 | `6480b7f765461794` | ⑧ 发布治理 | — |
| `.gitignore` | 331 | 31 | `964a6600fafbe05f` | ⑧ 发布治理 | — |
| `00_START_HERE.md` | 9936 | 151 | `bd262dfa67619d76` | 总览/包根 | — |
| `01_SEALED_PROTOCOL/audit/d4_check.py` | 5674 | 115 | `42a42a3cff3ffc4f` | ① 协议封板 | G003 |
| `01_SEALED_PROTOCOL/audit/d4_v2.py` | 3203 | 66 | `1069d1c1dc2f0e1f` | ① 协议封板 | G004 |
| `01_SEALED_PROTOCOL/audit/d4_v2_mut.py` | 3176 | 66 | `428b99f47917ec88` | ① 协议封板 | G005 |
| `01_SEALED_PROTOCOL/audit/v3_seal.py` | 6621 | 128 | `c107dfda2ed0084e` | ① 协议封板 | G006 |
| `01_SEALED_PROTOCOL/MANIFEST.md` | 5537 | 84 | `ff57fd772df6ab11` | ① 协议封板 | — |
| `01_SEALED_PROTOCOL/protocol.md` | 9514 | 147 | `6c51f0a0b05b76bf` | ① 协议封板 | — |
| `01_SEALED_PROTOCOL/README.md` | 3729 | 62 | `af60dccd946eb61c` | ① 协议封板 | — |
| `01_SEALED_PROTOCOL/seal/d4_crosscheck.py` | 4316 | 92 | `eefad5866145c84d` | ① 协议封板 | G007 |
| `01_SEALED_PROTOCOL/seal/mutation_battery.py` | 5839 | 97 | `4f819a0daa1db6f3` | ① 协议封板 | G008 |
| `01_SEALED_PROTOCOL/seal/mutation_battery_v31.py` | 8454 | 123 | `70ddba6c886304c4` | ① 协议封板 | G009 |
| `01_SEALED_PROTOCOL/smoke/eval_smoke.py` | 15450 | 258 | `80b7618bfc4cf6a4` | ① 协议封板 | G010 |
| `01_SEALED_PROTOCOL/smoke/eval_smoke_stdout.txt` | 2734 | 49 | `c36058dd0850583c` | ① 协议封板 | G011 |
| `01_SEALED_PROTOCOL/smoke/eval_smoke_v11.py` | 18119 | 284 | `ed529148e942ec12` | ① 协议封板 | G001 |
| `01_SEALED_PROTOCOL/smoke/eval_smoke_v11_stdout.txt` | 2859 | 51 | `17af40bc9a7f0348` | ① 协议封板 | G012 |
| `01_SEALED_PROTOCOL/src_axis/C1.py` | 18148 | 285 | `f7a2a23f2937ffd0` | ① 协议封板 | G013 |
| `01_SEALED_PROTOCOL/src_axis/C1a.py` | 18148 | 285 | `f7a2a23f2937ffd0` | ① 协议封板 | G013 |
| `01_SEALED_PROTOCOL/src_axis/C1b.py` | 18107 | 284 | `d2417cff88ced564` | ① 协议封板 | — |
| `01_SEALED_PROTOCOL/src_axis/C2 .py` | 18119 | 284 | `661967c01a05f851` | ① 协议封板 | G014 |
| `01_SEALED_PROTOCOL/src_axis/C2.py` | 18119 | 284 | `661967c01a05f851` | ① 协议封板 | G014 |
| `01_SEALED_PROTOCOL/src_axis/hash_ladder.py` | 1106 | 14 | `5db9c016bae8c2a2` | ① 协议封板 | — |
| `01_SEALED_PROTOCOL/src_axis/T1.py` | 18119 | 284 | `ed529148e942ec12` | ① 协议封板 | G001 |
| `01_SEALED_PROTOCOL/src_axis/T2.py` | 18119 | 284 | `ed529148e942ec12` | ① 协议封板 | G001 |
| `02_COVERAGE_AUDIT/coverage.md` | 59818 | 391 | `210516ee8636b8e9` | ② 覆盖度审计 | G002 |
| `02_COVERAGE_AUDIT/coverage_v1_1.md` | 59818 | 391 | `210516ee8636b8e9` | ② 覆盖度审计 | G002 |
| `02_COVERAGE_AUDIT/coverage_v1_2.md` | 66150 | 474 | `5b3e95e70e825b91` | ② 覆盖度审计 | G015 |
| `02_COVERAGE_AUDIT/coverage_v1_3.md` | 73917 | 575 | `dcdf7c1c7139eba2` | ② 覆盖度审计 | G016 |
| `02_COVERAGE_AUDIT/coverage_v1_4.md` | 74901 | 592 | `0433292487c680b4` | ② 覆盖度审计 | G017 |
| `02_COVERAGE_AUDIT/coverage_v1_5.md` | 82035 | 664 | `be9d44cf87b8b346` | ② 覆盖度审计 | G018 |
| `02_COVERAGE_AUDIT/coverage_v1_6.md` | 88829 | 745 | `9f358c9deb673f65` | ② 覆盖度审计 | G019 |
| `02_COVERAGE_AUDIT/selfcheck/coverage_v1_1_selfcheck.txt` | 3217 | 58 | `366618bc3f5cdb16` | ② 覆盖度审计 | G020 |
| `02_COVERAGE_AUDIT/selfcheck/coverage_v1_2_selfcheck.txt` | 4380 | 88 | `37d6e68e53d53ca1` | ② 覆盖度审计 | G021 |
| `02_COVERAGE_AUDIT/selfcheck/coverage_v1_3_selfcheck.txt` | 4953 | 95 | `7de1c3b019478f3c` | ② 覆盖度审计 | G022 |
| `02_COVERAGE_AUDIT/selfcheck/coverage_v1_4_selfcheck.txt` | 4822 | 92 | `7379bd0fcbf15eac` | ② 覆盖度审计 | G023 |
| `02_COVERAGE_AUDIT/selfcheck/coverage_v1_5_selfcheck.txt` | 5509 | 107 | `1652c5bb4d02833b` | ② 覆盖度审计 | G024 |
| `02_COVERAGE_AUDIT/selfcheck/coverage_v1_6_selfcheck.txt` | 6306 | 121 | `120782601b3685d2` | ② 覆盖度审计 | G025 |
| `02_COVERAGE_AUDIT/source_research/result.md` | 53861 | 380 | `f753b8533b6fbb0f` | ② 覆盖度审计 | — |
| `03_EXPERIMENTS/cli_fixture/README.md` | 2128 | 41 | `392453b4e2c35503` | ③ 验证实验 | — |
| `03_EXPERIMENTS/cli_fixture/verify_config.json` | 241 | 18 | `4d074dd350f46152` | ③ 验证实验 | — |
| `03_EXPERIMENTS/d_gate/d_gate_adaptation.py` | 4499 | 72 | `be7be4d004aba7d9` | ③ 验证实验 | G027 |
| `03_EXPERIMENTS/d_gate/d_gate_adaptation.txt` | 2654 | 41 | `a4b9e1052002d4d8` | ③ 验证实验 | G028 |
| `03_EXPERIMENTS/d_gate/d_gate_status.md` | 4374 | 78 | `0436682c5703e9d8` | ③ 验证实验 | G029 |
| `03_EXPERIMENTS/d_gate/finrl_meta_readme_raw.md` | 15107 | 202 | `1c23f322c615980c` | ③ 验证实验 | G030 |
| `03_EXPERIMENTS/f_gate/f_gate_attribution.py` | 4106 | 62 | `87504a2a247a833b` | ③ 验证实验 | G031 |
| `03_EXPERIMENTS/f_gate/f_gate_attribution.txt` | 2159 | 27 | `bb5687554bc77e29` | ③ 验证实验 | G032 |
| `03_EXPERIMENTS/f_gate/f_gate_compare.py` | 7171 | 112 | `c9bf8c233692b287` | ③ 验证实验 | G033 |
| `03_EXPERIMENTS/f_gate/f_gate_results.txt` | 3562 | 52 | `ae6956205f2f610e` | ③ 验证实验 | — |
| `03_EXPERIMENTS/f_gate/implementation_alignment.md` | 5022 | 72 | `162960a759b776de` | ③ 验证实验 | — |
| `03_EXPERIMENTS/h1/h1_config.json` | 529 | 26 | `9ec13c11b39110f2` | ③ 验证实验 | — |
| `03_EXPERIMENTS/h1/h1_findings.md` | 3556 | 52 | `155effb93720c61e` | ③ 验证实验 | G035 |
| `03_EXPERIMENTS/h1/h1_montecarlo.py` | 6375 | 125 | `eb80a2a4db19392d` | ③ 验证实验 | G036 |
| `03_EXPERIMENTS/h1/h1_prereg.md` | 5299 | 98 | `fd36c4c86aeecac3` | ③ 验证实验 | G037 |
| `03_EXPERIMENTS/h1/h1_results.txt` | 1765 | 28 | `521c3dc58ccba68e` | ③ 验证实验 | G038 |
| `03_EXPERIMENTS/h1/h1_samplesize.py` | 3314 | 83 | `0d7dc7daa2ac3bff` | ③ 验证实验 | G039 |
| `03_EXPERIMENTS/h1/h1_samplesize_result.txt` | 815 | 19 | `425cf9de5680db91` | ③ 验证实验 | G040 |
| `03_EXPERIMENTS/panel_fixture/asset_meta.csv` | 514 | 6 | `d8d5f07a3aabb2a3` | ③ 验证实验 | — |
| `03_EXPERIMENTS/panel_fixture/build_fixture.py` | 3512 | 66 | `e358bc94adad354f` | ③ 验证实验 | — |
| `03_EXPERIMENTS/panel_fixture/env_manifest.json` | 323 | 11 | `5ad6d6248756c267` | ③ 验证实验 | — |
| `03_EXPERIMENTS/panel_fixture/env_manifest_conflict.json` | 332 | 11 | `86afe0adb8cf1b06` | ③ 验证实验 | — |
| `03_EXPERIMENTS/panel_fixture/env_manifest_nohash.json` | 286 | 10 | `92527f25f2bce9d6` | ③ 验证实验 | — |
| `03_EXPERIMENTS/panel_fixture/README.md` | 3172 | 49 | `e14f6326933ecbb2` | ③ 验证实验 | — |
| `03_EXPERIMENTS/panel_fixture/returns.csv` | 9621 | 173 | `a913d7ec57458cf4` | ③ 验证实验 | — |
| `03_EXPERIMENTS/panel_fixture/trading_calendar.csv` | 665 | 61 | `0021f4eae0d5c71a` | ③ 验证实验 | — |
| `03_EXPERIMENTS/STEP2_REPORT.md` | 7400 | 86 | `71be7c37d3c979f7` | ③ 验证实验 | G026 |
| `04_DELIVERY_HISTORY/build_scripts/_build_v12.py` | 14590 | 149 | `c5f71526cc28cf14` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/build_scripts/_build_v13.py` | 19649 | 226 | `11cae8fe36f1baaf` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/build_scripts/_build_v14.py` | 17343 | 215 | `9bf47525549f7af5` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/build_scripts/_build_v15.py` | 17069 | 245 | `b6155ed4a54012a6` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/build_scripts/_build_v16.py` | 17957 | 273 | `c5c31b49a316d8ef` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/build_scripts/_patch_blueprint.py` | 10118 | 96 | `8b5efae41868320a` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/build_scripts/_verify_patch.py` | 1976 | 48 | `2dcbd78de2eb4ff4` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/coverage_audit_bundle.zip` | 290720 | (binary) | `23032a3d4f58aaa4` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/DELIVERY_NOTE_v3.md` | 4128 | 66 | `ad841647b1e70381` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/PATCH_NOTES_v2.md` | 4564 | 69 | `fe0dd8045f9b7bf9` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/PATCH_NOTES_v3.md` | 7208 | 101 | `225bc29269117843` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/PATCH_NOTES_v4.md` | 9109 | 130 | `385685ab4450e570` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/PATCH_NOTES_v5.md` | 7651 | 118 | `40d061ca6760a50e` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/PATCH_NOTES_v6.md` | 6290 | 107 | `337fd7e56c9a5bad` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/PATCH_NOTES_v7.md` | 8362 | 131 | `75b2e815a9171c3d` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/rl_finance_audit_archive.zip` | 101754 | (binary) | `1430ad7aaacb63c9` | ④ 交付史/可复算 | — |
| `04_DELIVERY_HISTORY/step2_evidence_bundle.zip` | 41362 | (binary) | `8cdc32cd7c506222` | ④ 交付史/可复算 | — |
| `05_FLAT_WORKING_COPIES/coverage.md` | 59818 | 391 | `210516ee8636b8e9` | ⑤ 工作副本(同源) | G002 |
| `05_FLAT_WORKING_COPIES/coverage_v1_1.md` | 59818 | 391 | `210516ee8636b8e9` | ⑤ 工作副本(同源) | G002 |
| `05_FLAT_WORKING_COPIES/coverage_v1_1_selfcheck.txt` | 3217 | 58 | `366618bc3f5cdb16` | ⑤ 工作副本(同源) | G020 |
| `05_FLAT_WORKING_COPIES/coverage_v1_2.md` | 66150 | 474 | `5b3e95e70e825b91` | ⑤ 工作副本(同源) | G015 |
| `05_FLAT_WORKING_COPIES/coverage_v1_2_selfcheck.txt` | 4380 | 88 | `37d6e68e53d53ca1` | ⑤ 工作副本(同源) | G021 |
| `05_FLAT_WORKING_COPIES/coverage_v1_3.md` | 73917 | 575 | `dcdf7c1c7139eba2` | ⑤ 工作副本(同源) | G016 |
| `05_FLAT_WORKING_COPIES/coverage_v1_3_selfcheck.txt` | 4953 | 95 | `7de1c3b019478f3c` | ⑤ 工作副本(同源) | G022 |
| `05_FLAT_WORKING_COPIES/coverage_v1_4.md` | 74901 | 592 | `0433292487c680b4` | ⑤ 工作副本(同源) | G017 |
| `05_FLAT_WORKING_COPIES/coverage_v1_4_selfcheck.txt` | 4822 | 92 | `7379bd0fcbf15eac` | ⑤ 工作副本(同源) | G023 |
| `05_FLAT_WORKING_COPIES/coverage_v1_5.md` | 82035 | 664 | `be9d44cf87b8b346` | ⑤ 工作副本(同源) | G018 |
| `05_FLAT_WORKING_COPIES/coverage_v1_5_selfcheck.txt` | 5509 | 107 | `1652c5bb4d02833b` | ⑤ 工作副本(同源) | G024 |
| `05_FLAT_WORKING_COPIES/coverage_v1_6.md` | 88829 | 745 | `9f358c9deb673f65` | ⑤ 工作副本(同源) | G019 |
| `05_FLAT_WORKING_COPIES/coverage_v1_6_selfcheck.txt` | 6306 | 121 | `120782601b3685d2` | ⑤ 工作副本(同源) | G025 |
| `05_FLAT_WORKING_COPIES/d4_check.py` | 5674 | 115 | `42a42a3cff3ffc4f` | ⑤ 工作副本(同源) | G003 |
| `05_FLAT_WORKING_COPIES/d4_crosscheck.py` | 4316 | 92 | `eefad5866145c84d` | ⑤ 工作副本(同源) | G007 |
| `05_FLAT_WORKING_COPIES/d4_v2.py` | 3203 | 66 | `1069d1c1dc2f0e1f` | ⑤ 工作副本(同源) | G004 |
| `05_FLAT_WORKING_COPIES/d4_v2_mut.py` | 3176 | 66 | `428b99f47917ec88` | ⑤ 工作副本(同源) | G005 |
| `05_FLAT_WORKING_COPIES/d_gate_adaptation.py` | 4499 | 72 | `be7be4d004aba7d9` | ⑤ 工作副本(同源) | G027 |
| `05_FLAT_WORKING_COPIES/d_gate_adaptation.txt` | 2654 | 41 | `a4b9e1052002d4d8` | ⑤ 工作副本(同源) | G028 |
| `05_FLAT_WORKING_COPIES/d_gate_status.md` | 4374 | 78 | `0436682c5703e9d8` | ⑤ 工作副本(同源) | G029 |
| `05_FLAT_WORKING_COPIES/eval_smoke.py` | 15450 | 258 | `80b7618bfc4cf6a4` | ⑤ 工作副本(同源) | G010 |
| `05_FLAT_WORKING_COPIES/eval_smoke_stdout.txt` | 2734 | 49 | `c36058dd0850583c` | ⑤ 工作副本(同源) | G011 |
| `05_FLAT_WORKING_COPIES/eval_smoke_v11.py` | 18119 | 284 | `ed529148e942ec12` | ⑤ 工作副本(同源) | G001 |
| `05_FLAT_WORKING_COPIES/eval_smoke_v11_stdout.txt` | 2859 | 51 | `17af40bc9a7f0348` | ⑤ 工作副本(同源) | G012 |
| `05_FLAT_WORKING_COPIES/f_gate_attribution.py` | 4106 | 62 | `87504a2a247a833b` | ⑤ 工作副本(同源) | G031 |
| `05_FLAT_WORKING_COPIES/f_gate_attribution.txt` | 2159 | 27 | `bb5687554bc77e29` | ⑤ 工作副本(同源) | G032 |
| `05_FLAT_WORKING_COPIES/f_gate_compare.py` | 7171 | 112 | `c9bf8c233692b287` | ⑤ 工作副本(同源) | G033 |
| `05_FLAT_WORKING_COPIES/f_gate_results.txt` | 3562 | 52 | `00fbfa80940d6756` | ⑤ 工作副本(同源) | — |
| `05_FLAT_WORKING_COPIES/finrl_meta_readme_raw.md` | 15107 | 202 | `1c23f322c615980c` | ⑤ 工作副本(同源) | G030 |
| `05_FLAT_WORKING_COPIES/h1_config.json` | 528 | 26 | `8b6fe71a5456a662` | ⑤ 工作副本(同源) | — |
| `05_FLAT_WORKING_COPIES/h1_findings.md` | 3556 | 52 | `155effb93720c61e` | ⑤ 工作副本(同源) | G035 |
| `05_FLAT_WORKING_COPIES/h1_montecarlo.py` | 6375 | 125 | `eb80a2a4db19392d` | ⑤ 工作副本(同源) | G036 |
| `05_FLAT_WORKING_COPIES/h1_prereg.md` | 5299 | 98 | `fd36c4c86aeecac3` | ⑤ 工作副本(同源) | G037 |
| `05_FLAT_WORKING_COPIES/h1_results.txt` | 1765 | 28 | `521c3dc58ccba68e` | ⑤ 工作副本(同源) | G038 |
| `05_FLAT_WORKING_COPIES/h1_samplesize.py` | 3314 | 83 | `0d7dc7daa2ac3bff` | ⑤ 工作副本(同源) | G039 |
| `05_FLAT_WORKING_COPIES/h1_samplesize_result.txt` | 815 | 19 | `425cf9de5680db91` | ⑤ 工作副本(同源) | G040 |
| `05_FLAT_WORKING_COPIES/mutation_battery.py` | 5839 | 97 | `4f819a0daa1db6f3` | ⑤ 工作副本(同源) | G008 |
| `05_FLAT_WORKING_COPIES/mutation_battery_v31.py` | 8454 | 123 | `70ddba6c886304c4` | ⑤ 工作副本(同源) | G009 |
| `05_FLAT_WORKING_COPIES/pyproject.toml` | 497 | 22 | `a3fb59f895139b2e` | ⑤ 工作副本(同源) | — |
| `05_FLAT_WORKING_COPIES/STEP2_REPORT.md` | 7400 | 86 | `71be7c37d3c979f7` | ⑤ 工作副本(同源) | G026 |
| `05_FLAT_WORKING_COPIES/v3_seal.py` | 6621 | 128 | `c107dfda2ed0084e` | ⑤ 工作副本(同源) | G006 |
| `CITATION.cff` | 786 | 21 | `86b18fdbfc466e4e` | ⑧ 发布治理 | — |
| `fin_audit/__init__.py` | 382 | 9 | `4c201e2f23b9fd33` | ⑦ 适配层(v1.0.0) | — |
| `fin_audit/_paths.py` | 2208 | 53 | `6d51c48838e3abcf` | ⑦ 适配层(v1.0.0) | — |
| `fin_audit/aggregate.py` | 8312 | 185 | `a667fb0004364eb2` | ⑦ 适配层(v1.0.0) | — |
| `fin_audit/cli.py` | 12248 | 266 | `d2a7b7f09419e35f` | ⑦ 适配层(v1.0.0) | — |
| `fin_audit/d_gate.py` | 8680 | 198 | `b7e467d9089c7e79` | ⑦ 适配层(v1.0.0) | — |
| `fin_audit/ebh.py` | 5427 | 119 | `c752b92842464c74` | ⑦ 适配层(v1.0.0) | — |
| `fin_audit/guards.py` | 2244 | 47 | `9e000f6f291fbfef` | ⑦ 适配层(v1.0.0) | — |
| `fin_audit/metrics.py` | 11628 | 273 | `05036b4efb9f7753` | ⑦ 适配层(v1.0.0) | — |
| `fin_audit/panel.py` | 12436 | 279 | `823a544f3415ebc1` | ⑦ 适配层(v1.0.0) | — |
| `fin_audit/prereg.py` | 2649 | 51 | `1005a0d05b11eaf7` | ⑦ 适配层(v1.0.0) | — |
| `fin_audit/report.py` | 12938 | 290 | `dbbbed5c5be11603` | ⑦ 适配层(v1.0.0) | — |
| `fin_audit/splitter.py` | 6856 | 157 | `1d971d32ff188ecc` | ⑦ 适配层(v1.0.0) | — |
| `fin_audit_blueprint_rev1.html` | 28575 | 576 | `425c234571c773ac` | 总览/包根 | — |
| `fin_audit_blueprint_rev2.html` | 29123 | 577 | `3a5c8e5e06ca5b02` | 总览/包根 | — |
| `fin_audit_blueprint_rev3.html` | 29890 | 578 | `78bc210f184962fc` | 总览/包根 | — |
| `fin_audit_blueprint_rev4.html` | 30751 | 579 | `02ecf083c1d63956` | 总览/包根 | — |
| `fin_audit_blueprint_rev5.html` | 32111 | 580 | `73d8514f9c460255` | 总览/包根 | — |
| `LICENSE` | 11352 | 201 | `78c1db8ff101f4b0` | ⑧ 发布治理 | — |
| `NOTICE` | 2077 | 46 | `9d799a9d07dda886` | ⑧ 发布治理 | — |
| `pyproject.toml` | 675 | 32 | `eb8589bacee828ed` | 总览/包根 | — |
| `README.md` | 2785 | 48 | `ddcc89d13cdb1957` | ⑧ 发布治理 | — |
| `REPRODUCE.md` | 6654 | 131 | `003197ab8b8f610d` | 总览/包根 | — |
| `REQUIREMENTS_LOCKED.txt` | 290 | 10 | `0cc7bb39cbf77c19` | ⑧ 发布治理 | — |
| `SECURITY.md` | 1013 | 31 | `bc6be29bb8c9b169` | ⑧ 发布治理 | — |
| `STATUS.md` | 8418 | 59 | `517f56f0daa7c0aa` | 总览/包根 | — |
| `tests/conftest.py` | 1008 | 28 | `a034bca277313498` | ⑥ pytest 门禁(v1.0.0) | — |
| `tests/test_aggregate_ebh.py` | 8470 | 186 | `e70596de896d9b7d` | ⑥ pytest 门禁(v1.0.0) | — |
| `tests/test_blueprint_claims.py` | 6836 | 136 | `629a5defdb2c866a` | ⑥ pytest 门禁(v1.0.0) | — |
| `tests/test_cli_report.py` | 9081 | 193 | `b1f584f416470959` | ⑥ pytest 门禁(v1.0.0) | — |
| `tests/test_metrics_alignment.py` | 7602 | 171 | `d712c41defbd556b` | ⑥ pytest 门禁(v1.0.0) | — |
| `tests/test_panel_dgate.py` | 7927 | 170 | `f90659dcbbd17c5b` | ⑥ pytest 门禁(v1.0.0) | — |
| `tests/test_sealed_artifacts.py` | 3802 | 81 | `4da0f8bd288bcfcf` | ⑥ pytest 门禁(v1.0.0) | — |
| `tests/test_splitter_equivalence.py` | 5609 | 113 | `b21bfdbb2e3e9e5c` | ⑥ pytest 门禁(v1.0.0) | — |

## 同源分组

> 重复不是遗漏，是同一交付件在不同线的副本；编号与上表一致。

**G001** · `ed529148e942ec12` · 4 个路径
  - `01_SEALED_PROTOCOL/smoke/eval_smoke_v11.py`
  - `01_SEALED_PROTOCOL/src_axis/T1.py`
  - `01_SEALED_PROTOCOL/src_axis/T2.py`
  - `05_FLAT_WORKING_COPIES/eval_smoke_v11.py`

**G002** · `210516ee8636b8e9` · 4 个路径
  - `02_COVERAGE_AUDIT/coverage.md`
  - `02_COVERAGE_AUDIT/coverage_v1_1.md`
  - `05_FLAT_WORKING_COPIES/coverage.md`
  - `05_FLAT_WORKING_COPIES/coverage_v1_1.md`

**G003** · `42a42a3cff3ffc4f` · 2 个路径
  - `01_SEALED_PROTOCOL/audit/d4_check.py`
  - `05_FLAT_WORKING_COPIES/d4_check.py`

**G004** · `1069d1c1dc2f0e1f` · 2 个路径
  - `01_SEALED_PROTOCOL/audit/d4_v2.py`
  - `05_FLAT_WORKING_COPIES/d4_v2.py`

**G005** · `428b99f47917ec88` · 2 个路径
  - `01_SEALED_PROTOCOL/audit/d4_v2_mut.py`
  - `05_FLAT_WORKING_COPIES/d4_v2_mut.py`

**G006** · `c107dfda2ed0084e` · 2 个路径
  - `01_SEALED_PROTOCOL/audit/v3_seal.py`
  - `05_FLAT_WORKING_COPIES/v3_seal.py`

**G007** · `eefad5866145c84d` · 2 个路径
  - `01_SEALED_PROTOCOL/seal/d4_crosscheck.py`
  - `05_FLAT_WORKING_COPIES/d4_crosscheck.py`

**G008** · `4f819a0daa1db6f3` · 2 个路径
  - `01_SEALED_PROTOCOL/seal/mutation_battery.py`
  - `05_FLAT_WORKING_COPIES/mutation_battery.py`

**G009** · `70ddba6c886304c4` · 2 个路径
  - `01_SEALED_PROTOCOL/seal/mutation_battery_v31.py`
  - `05_FLAT_WORKING_COPIES/mutation_battery_v31.py`

**G010** · `80b7618bfc4cf6a4` · 2 个路径
  - `01_SEALED_PROTOCOL/smoke/eval_smoke.py`
  - `05_FLAT_WORKING_COPIES/eval_smoke.py`

**G011** · `c36058dd0850583c` · 2 个路径
  - `01_SEALED_PROTOCOL/smoke/eval_smoke_stdout.txt`
  - `05_FLAT_WORKING_COPIES/eval_smoke_stdout.txt`

**G012** · `17af40bc9a7f0348` · 2 个路径
  - `01_SEALED_PROTOCOL/smoke/eval_smoke_v11_stdout.txt`
  - `05_FLAT_WORKING_COPIES/eval_smoke_v11_stdout.txt`

**G013** · `f7a2a23f2937ffd0` · 2 个路径
  - `01_SEALED_PROTOCOL/src_axis/C1.py`
  - `01_SEALED_PROTOCOL/src_axis/C1a.py`

**G014** · `661967c01a05f851` · 2 个路径
  - `01_SEALED_PROTOCOL/src_axis/C2 .py`
  - `01_SEALED_PROTOCOL/src_axis/C2.py`

**G015** · `5b3e95e70e825b91` · 2 个路径
  - `02_COVERAGE_AUDIT/coverage_v1_2.md`
  - `05_FLAT_WORKING_COPIES/coverage_v1_2.md`

**G016** · `dcdf7c1c7139eba2` · 2 个路径
  - `02_COVERAGE_AUDIT/coverage_v1_3.md`
  - `05_FLAT_WORKING_COPIES/coverage_v1_3.md`

**G017** · `0433292487c680b4` · 2 个路径
  - `02_COVERAGE_AUDIT/coverage_v1_4.md`
  - `05_FLAT_WORKING_COPIES/coverage_v1_4.md`

**G018** · `be9d44cf87b8b346` · 2 个路径
  - `02_COVERAGE_AUDIT/coverage_v1_5.md`
  - `05_FLAT_WORKING_COPIES/coverage_v1_5.md`

**G019** · `9f358c9deb673f65` · 2 个路径
  - `02_COVERAGE_AUDIT/coverage_v1_6.md`
  - `05_FLAT_WORKING_COPIES/coverage_v1_6.md`

**G020** · `366618bc3f5cdb16` · 2 个路径
  - `02_COVERAGE_AUDIT/selfcheck/coverage_v1_1_selfcheck.txt`
  - `05_FLAT_WORKING_COPIES/coverage_v1_1_selfcheck.txt`

**G021** · `37d6e68e53d53ca1` · 2 个路径
  - `02_COVERAGE_AUDIT/selfcheck/coverage_v1_2_selfcheck.txt`
  - `05_FLAT_WORKING_COPIES/coverage_v1_2_selfcheck.txt`

**G022** · `7de1c3b019478f3c` · 2 个路径
  - `02_COVERAGE_AUDIT/selfcheck/coverage_v1_3_selfcheck.txt`
  - `05_FLAT_WORKING_COPIES/coverage_v1_3_selfcheck.txt`

**G023** · `7379bd0fcbf15eac` · 2 个路径
  - `02_COVERAGE_AUDIT/selfcheck/coverage_v1_4_selfcheck.txt`
  - `05_FLAT_WORKING_COPIES/coverage_v1_4_selfcheck.txt`

**G024** · `1652c5bb4d02833b` · 2 个路径
  - `02_COVERAGE_AUDIT/selfcheck/coverage_v1_5_selfcheck.txt`
  - `05_FLAT_WORKING_COPIES/coverage_v1_5_selfcheck.txt`

**G025** · `120782601b3685d2` · 2 个路径
  - `02_COVERAGE_AUDIT/selfcheck/coverage_v1_6_selfcheck.txt`
  - `05_FLAT_WORKING_COPIES/coverage_v1_6_selfcheck.txt`

**G026** · `71be7c37d3c979f7` · 2 个路径
  - `03_EXPERIMENTS/STEP2_REPORT.md`
  - `05_FLAT_WORKING_COPIES/STEP2_REPORT.md`

**G027** · `be7be4d004aba7d9` · 2 个路径
  - `03_EXPERIMENTS/d_gate/d_gate_adaptation.py`
  - `05_FLAT_WORKING_COPIES/d_gate_adaptation.py`

**G028** · `a4b9e1052002d4d8` · 2 个路径
  - `03_EXPERIMENTS/d_gate/d_gate_adaptation.txt`
  - `05_FLAT_WORKING_COPIES/d_gate_adaptation.txt`

**G029** · `0436682c5703e9d8` · 2 个路径
  - `03_EXPERIMENTS/d_gate/d_gate_status.md`
  - `05_FLAT_WORKING_COPIES/d_gate_status.md`

**G030** · `1c23f322c615980c` · 2 个路径
  - `03_EXPERIMENTS/d_gate/finrl_meta_readme_raw.md`
  - `05_FLAT_WORKING_COPIES/finrl_meta_readme_raw.md`

**G031** · `87504a2a247a833b` · 2 个路径
  - `03_EXPERIMENTS/f_gate/f_gate_attribution.py`
  - `05_FLAT_WORKING_COPIES/f_gate_attribution.py`

**G032** · `bb5687554bc77e29` · 2 个路径
  - `03_EXPERIMENTS/f_gate/f_gate_attribution.txt`
  - `05_FLAT_WORKING_COPIES/f_gate_attribution.txt`

**G033** · `c9bf8c233692b287` · 2 个路径
  - `03_EXPERIMENTS/f_gate/f_gate_compare.py`
  - `05_FLAT_WORKING_COPIES/f_gate_compare.py`

**G035** · `155effb93720c61e` · 2 个路径
  - `03_EXPERIMENTS/h1/h1_findings.md`
  - `05_FLAT_WORKING_COPIES/h1_findings.md`

**G036** · `eb80a2a4db19392d` · 2 个路径
  - `03_EXPERIMENTS/h1/h1_montecarlo.py`
  - `05_FLAT_WORKING_COPIES/h1_montecarlo.py`

**G037** · `fd36c4c86aeecac3` · 2 个路径
  - `03_EXPERIMENTS/h1/h1_prereg.md`
  - `05_FLAT_WORKING_COPIES/h1_prereg.md`

**G038** · `521c3dc58ccba68e` · 2 个路径
  - `03_EXPERIMENTS/h1/h1_results.txt`
  - `05_FLAT_WORKING_COPIES/h1_results.txt`

**G039** · `0d7dc7daa2ac3bff` · 2 个路径
  - `03_EXPERIMENTS/h1/h1_samplesize.py`
  - `05_FLAT_WORKING_COPIES/h1_samplesize.py`

**G040** · `425cf9de5680db91` · 2 个路径
  - `03_EXPERIMENTS/h1/h1_samplesize_result.txt`
  - `05_FLAT_WORKING_COPIES/h1_samplesize_result.txt`

## 完整 SHA-256

- `.gitattributes` — `6480b7f765461794953744128327996df82757967aed15eb2861974d5619410f`
- `.gitignore` — `964a6600fafbe05fbc8a088d61d65184a6407e02f0dd155d563e81ef6e36f30f`
- `00_START_HERE.md` — `bd262dfa67619d763c5fb81933fa1430d6a968e5d81a78213cd805bce2ad7c77`
- `01_SEALED_PROTOCOL/audit/d4_check.py` — `42a42a3cff3ffc4f1284ed93976eed3b489c7d9aa3708754616a484dcb7394ca`
- `01_SEALED_PROTOCOL/audit/d4_v2.py` — `1069d1c1dc2f0e1fb937730a29700490051f22079a18f067e6451d222846b5d7`
- `01_SEALED_PROTOCOL/audit/d4_v2_mut.py` — `428b99f47917ec8854f34ebd54c28d8ceda55b9aedcbf5ed51b479188a18571c`
- `01_SEALED_PROTOCOL/audit/v3_seal.py` — `c107dfda2ed0084e0a5832574fa891e02ce7f187ea2d2a76a2b102cd0c849020`
- `01_SEALED_PROTOCOL/MANIFEST.md` — `ff57fd772df6ab114d12c87466b7378c606b8ca2bec47dfce2f5c55615ae0fc8`
- `01_SEALED_PROTOCOL/protocol.md` — `6c51f0a0b05b76bfe99caa488ea40ff1826998d2f86e06e39a17b4cc743ff223`
- `01_SEALED_PROTOCOL/README.md` — `af60dccd946eb61ce473e3de5ecf0d68c621e386811f7c3caf719f3d6e871d60`
- `01_SEALED_PROTOCOL/seal/d4_crosscheck.py` — `eefad5866145c84da6b1d46af46780b4946ab87fa79b49f2956bd0413df7ed12`
- `01_SEALED_PROTOCOL/seal/mutation_battery.py` — `4f819a0daa1db6f3fd68be1dcf2d1334cbb54fa2ed97fb69114111f7e14364d7`
- `01_SEALED_PROTOCOL/seal/mutation_battery_v31.py` — `70ddba6c886304c41b0ccfa3d3c715aa8036b62460f7c4f72418bc170d54ad1d`
- `01_SEALED_PROTOCOL/smoke/eval_smoke.py` — `80b7618bfc4cf6a4e2e2eea283b15b0701cb41f2bbd9c45ae4c82df1c2b08143`
- `01_SEALED_PROTOCOL/smoke/eval_smoke_stdout.txt` — `c36058dd0850583c6be13fb5eea9a014b2520dcd7456eecde834846f46c83aae`
- `01_SEALED_PROTOCOL/smoke/eval_smoke_v11.py` — `ed529148e942ec1282d601ac8f8c9b6dbc91938c09c0e6a6c1d236f5430f6ef4`
- `01_SEALED_PROTOCOL/smoke/eval_smoke_v11_stdout.txt` — `17af40bc9a7f03483968778fc4bc906857d3fecfc564eb7e55676a2d98138b24`
- `01_SEALED_PROTOCOL/src_axis/C1.py` — `f7a2a23f2937ffd09ad4e4fc2c5b267f21a4d0baceeda7b76cf5cad1751e1b82`
- `01_SEALED_PROTOCOL/src_axis/C1a.py` — `f7a2a23f2937ffd09ad4e4fc2c5b267f21a4d0baceeda7b76cf5cad1751e1b82`
- `01_SEALED_PROTOCOL/src_axis/C1b.py` — `d2417cff88ced56457edb8d71aff286045d42f094773b244a93b7606c313abe6`
- `01_SEALED_PROTOCOL/src_axis/C2 .py` — `661967c01a05f8516a0e800143c6ceee10eb6885eadea880a0560ffc52d7a8d7`
- `01_SEALED_PROTOCOL/src_axis/C2.py` — `661967c01a05f8516a0e800143c6ceee10eb6885eadea880a0560ffc52d7a8d7`
- `01_SEALED_PROTOCOL/src_axis/hash_ladder.py` — `5db9c016bae8c2a2cd67e2b11227f6c40bcd5e5970580789c3d1521707a007d5`
- `01_SEALED_PROTOCOL/src_axis/T1.py` — `ed529148e942ec1282d601ac8f8c9b6dbc91938c09c0e6a6c1d236f5430f6ef4`
- `01_SEALED_PROTOCOL/src_axis/T2.py` — `ed529148e942ec1282d601ac8f8c9b6dbc91938c09c0e6a6c1d236f5430f6ef4`
- `02_COVERAGE_AUDIT/coverage.md` — `210516ee8636b8e9994002d8654419898667be84f6e5a8e941cc2ee8315ee7a3`
- `02_COVERAGE_AUDIT/coverage_v1_1.md` — `210516ee8636b8e9994002d8654419898667be84f6e5a8e941cc2ee8315ee7a3`
- `02_COVERAGE_AUDIT/coverage_v1_2.md` — `5b3e95e70e825b91741b5a4903e7af0fc4101eca1cb8cedeaab012fa1bfe0e0e`
- `02_COVERAGE_AUDIT/coverage_v1_3.md` — `dcdf7c1c7139eba2fdc15be60e02730bc03d6277027f92c66423b5b17cb4be98`
- `02_COVERAGE_AUDIT/coverage_v1_4.md` — `0433292487c680b422b23e284b17563e72076457ace51d19b393afa66681d827`
- `02_COVERAGE_AUDIT/coverage_v1_5.md` — `be9d44cf87b8b3461e73059d5bf96f9aaff5adbd31033262184d2666b5137e40`
- `02_COVERAGE_AUDIT/coverage_v1_6.md` — `9f358c9deb673f65e7fd1ccb03964dc64d5bfdb9ecc40b57e15e8ff5cc511d96`
- `02_COVERAGE_AUDIT/selfcheck/coverage_v1_1_selfcheck.txt` — `366618bc3f5cdb161d05cd6f75d65724ccc133a60a8351812c70f4117b45bd6c`
- `02_COVERAGE_AUDIT/selfcheck/coverage_v1_2_selfcheck.txt` — `37d6e68e53d53ca13aabe7dfa1bb3c01a3590f05600bbb8218f167cbde268e79`
- `02_COVERAGE_AUDIT/selfcheck/coverage_v1_3_selfcheck.txt` — `7de1c3b019478f3cc9d79ee5a735bc09422da844b158112f31128361968e0a16`
- `02_COVERAGE_AUDIT/selfcheck/coverage_v1_4_selfcheck.txt` — `7379bd0fcbf15eac865ec004ad5677c7093fa70b917773166bd6219d7ae59a91`
- `02_COVERAGE_AUDIT/selfcheck/coverage_v1_5_selfcheck.txt` — `1652c5bb4d02833b98a53835e6ef7d96326bfca77128e024efa8c9971205f304`
- `02_COVERAGE_AUDIT/selfcheck/coverage_v1_6_selfcheck.txt` — `120782601b3685d24b5902f5a767ab91c6d7486d16b0d6bee37ad3333420cab5`
- `02_COVERAGE_AUDIT/source_research/result.md` — `f753b8533b6fbb0f38a0e6bfd226e76b016ee5f0ae35645314b00398798279b7`
- `03_EXPERIMENTS/cli_fixture/README.md` — `392453b4e2c355033ca4e83f51fba5139d6a73d71a1cc26490fff9dbce6bea3d`
- `03_EXPERIMENTS/cli_fixture/verify_config.json` — `4d074dd350f461520cf749c09cfdda8a4737830225e31f49897767fd4d344f5b`
- `03_EXPERIMENTS/d_gate/d_gate_adaptation.py` — `be7be4d004aba7d9dec35212a448f013c8435a941156745a96013484652b0a37`
- `03_EXPERIMENTS/d_gate/d_gate_adaptation.txt` — `a4b9e1052002d4d88b63254e0976237f426223eb366c6ad0750c109594dd12e2`
- `03_EXPERIMENTS/d_gate/d_gate_status.md` — `0436682c5703e9d8a6c63342378c68eea273e54bd001b0e03098a79133012e6e`
- `03_EXPERIMENTS/d_gate/finrl_meta_readme_raw.md` — `1c23f322c615980c8bc630cce5438bf14f2d768e171b92b3e95145471c35ae43`
- `03_EXPERIMENTS/f_gate/f_gate_attribution.py` — `87504a2a247a833b7f682712426a08a51a05708541522b2363df64d21a3a8dc8`
- `03_EXPERIMENTS/f_gate/f_gate_attribution.txt` — `bb5687554bc77e293630bc06981abc665022f36872ef65f8d65f1c501758a711`
- `03_EXPERIMENTS/f_gate/f_gate_compare.py` — `c9bf8c233692b287f22a838b25560874f610fb92288e0a7f6580616d69997685`
- `03_EXPERIMENTS/f_gate/f_gate_results.txt` — `ae6956205f2f610eba300d39cec56588049d896658cf3b05135f8b4f8540ff4a`
- `03_EXPERIMENTS/f_gate/implementation_alignment.md` — `162960a759b776deeef2d149a94517d54eae5194d130ee00a70da23f1460a8ba`
- `03_EXPERIMENTS/h1/h1_config.json` — `9ec13c11b39110f2a3bfdc3833731dbefc69989f16d7679665e3038b7c3f519b`
- `03_EXPERIMENTS/h1/h1_findings.md` — `155effb93720c61e4715b2db19188204cd38f7802512bddebc5d3ac353ea2344`
- `03_EXPERIMENTS/h1/h1_montecarlo.py` — `eb80a2a4db19392d23e94fa64840ea0e99942158526bb75fc9b7c218ba5bc3ae`
- `03_EXPERIMENTS/h1/h1_prereg.md` — `fd36c4c86aeecac3189b0c83139b05da046a36ea8539666008eb5c035053ed01`
- `03_EXPERIMENTS/h1/h1_results.txt` — `521c3dc58ccba68e53824aba7103ba2b378474bbbc2654ccce10873488a40931`
- `03_EXPERIMENTS/h1/h1_samplesize.py` — `0d7dc7daa2ac3bff59f61b36194694f1c8b75a449311544f6ec78258f4f7a895`
- `03_EXPERIMENTS/h1/h1_samplesize_result.txt` — `425cf9de5680db912f76b5fd5cf31629fd0d73971d33cfe41ecee4733d647a53`
- `03_EXPERIMENTS/panel_fixture/asset_meta.csv` — `d8d5f07a3aabb2a3316242e224fc236453752e5e500313a0b8d02d4d0a902303`
- `03_EXPERIMENTS/panel_fixture/build_fixture.py` — `e358bc94adad354fb52fb8641feca8abe4806426265a2317fdbd3bcc59071d70`
- `03_EXPERIMENTS/panel_fixture/env_manifest.json` — `5ad6d6248756c26753d947a66c4fd56eda325a6db9484f2ace09b6592a27596d`
- `03_EXPERIMENTS/panel_fixture/env_manifest_conflict.json` — `86afe0adb8cf1b06390e324a7a05f330f6b188cb035af81ff6c23f23f66bd03f`
- `03_EXPERIMENTS/panel_fixture/env_manifest_nohash.json` — `92527f25f2bce9d65079a5015c7e9af581766f865c4b3caafb14745cf4faed97`
- `03_EXPERIMENTS/panel_fixture/README.md` — `e14f6326933ecbb2f147998e1c2abfb76cbe31559972a3b8b6bf0812ef70104a`
- `03_EXPERIMENTS/panel_fixture/returns.csv` — `a913d7ec57458cf4329ecbeca2cf26551003cd942093ef6a7ec079bfaaa9fab2`
- `03_EXPERIMENTS/panel_fixture/trading_calendar.csv` — `0021f4eae0d5c71ab11a09bea52c559933f9a2c29691b8bc0b31b12cd7eb374a`
- `03_EXPERIMENTS/STEP2_REPORT.md` — `71be7c37d3c979f763f5f2296419cb2d58a2b3c5d1e1afb1972652713883feb9`
- `04_DELIVERY_HISTORY/build_scripts/_build_v12.py` — `c5f71526cc28cf147fd60fbc1d3eef0f7899954d8f6ed13471cb305bc66358aa`
- `04_DELIVERY_HISTORY/build_scripts/_build_v13.py` — `11cae8fe36f1baaf7e4fe106396fae31f0bc28b4e524cc2aad7be716ea3699ac`
- `04_DELIVERY_HISTORY/build_scripts/_build_v14.py` — `9bf47525549f7af564a36e7e00504f7e6f84aabe0726bac73d358495fa893732`
- `04_DELIVERY_HISTORY/build_scripts/_build_v15.py` — `b6155ed4a54012a6a6def321c94dddc3b4dfa93c016eba7670aed42d6d7a65c8`
- `04_DELIVERY_HISTORY/build_scripts/_build_v16.py` — `c5c31b49a316d8efb2c5551024cafe40cee7256f0bf24c0ccb539b472a8704ae`
- `04_DELIVERY_HISTORY/build_scripts/_patch_blueprint.py` — `8b5efae41868320ae9982cdc0f2de94a2daf2fb1e745d62414c4823d35bf73d9`
- `04_DELIVERY_HISTORY/build_scripts/_verify_patch.py` — `2dcbd78de2eb4ff475356ea3657db4fac13927edfeebd112ee21b345e655b720`
- `04_DELIVERY_HISTORY/coverage_audit_bundle.zip` — `23032a3d4f58aaa4e2181066b4fe00165cdf9fbe58a503926e60b723f9147a76`
- `04_DELIVERY_HISTORY/DELIVERY_NOTE_v3.md` — `ad841647b1e70381e1b3c3be95de010de7011b7e1c615a6a934557fb3fee146a`
- `04_DELIVERY_HISTORY/PATCH_NOTES_v2.md` — `fe0dd8045f9b7bf92def323b2b7c5c9466f46d31dd6e73774b66aa947283bda6`
- `04_DELIVERY_HISTORY/PATCH_NOTES_v3.md` — `225bc29269117843761fa9835b4469b0fb0c2ca4dfaaaaf8c99a8bb46e7632cc`
- `04_DELIVERY_HISTORY/PATCH_NOTES_v4.md` — `385685ab4450e570660209b133a70510ca78fd4ed2e39c28711f40ffce88206e`
- `04_DELIVERY_HISTORY/PATCH_NOTES_v5.md` — `40d061ca6760a50e93cd649d138a7dcba1ebb71dd9ec92c9d8776918bf75cfc2`
- `04_DELIVERY_HISTORY/PATCH_NOTES_v6.md` — `337fd7e56c9a5bad9714a1e6d3bc147d904019c4db96d121c02a9cfc99056e68`
- `04_DELIVERY_HISTORY/PATCH_NOTES_v7.md` — `75b2e815a9171c3d7c920e9a1d7a5e31016600e8fc48aa958e1e3667da5ca129`
- `04_DELIVERY_HISTORY/rl_finance_audit_archive.zip` — `1430ad7aaacb63c9ca41ce64ef99e20f6a398efaea59786b21183c4546aa3555`
- `04_DELIVERY_HISTORY/step2_evidence_bundle.zip` — `8cdc32cd7c506222ba07af40c12826700c89a6b980b0a526ea1d20835aac5587`
- `05_FLAT_WORKING_COPIES/coverage.md` — `210516ee8636b8e9994002d8654419898667be84f6e5a8e941cc2ee8315ee7a3`
- `05_FLAT_WORKING_COPIES/coverage_v1_1.md` — `210516ee8636b8e9994002d8654419898667be84f6e5a8e941cc2ee8315ee7a3`
- `05_FLAT_WORKING_COPIES/coverage_v1_1_selfcheck.txt` — `366618bc3f5cdb161d05cd6f75d65724ccc133a60a8351812c70f4117b45bd6c`
- `05_FLAT_WORKING_COPIES/coverage_v1_2.md` — `5b3e95e70e825b91741b5a4903e7af0fc4101eca1cb8cedeaab012fa1bfe0e0e`
- `05_FLAT_WORKING_COPIES/coverage_v1_2_selfcheck.txt` — `37d6e68e53d53ca13aabe7dfa1bb3c01a3590f05600bbb8218f167cbde268e79`
- `05_FLAT_WORKING_COPIES/coverage_v1_3.md` — `dcdf7c1c7139eba2fdc15be60e02730bc03d6277027f92c66423b5b17cb4be98`
- `05_FLAT_WORKING_COPIES/coverage_v1_3_selfcheck.txt` — `7de1c3b019478f3cc9d79ee5a735bc09422da844b158112f31128361968e0a16`
- `05_FLAT_WORKING_COPIES/coverage_v1_4.md` — `0433292487c680b422b23e284b17563e72076457ace51d19b393afa66681d827`
- `05_FLAT_WORKING_COPIES/coverage_v1_4_selfcheck.txt` — `7379bd0fcbf15eac865ec004ad5677c7093fa70b917773166bd6219d7ae59a91`
- `05_FLAT_WORKING_COPIES/coverage_v1_5.md` — `be9d44cf87b8b3461e73059d5bf96f9aaff5adbd31033262184d2666b5137e40`
- `05_FLAT_WORKING_COPIES/coverage_v1_5_selfcheck.txt` — `1652c5bb4d02833b98a53835e6ef7d96326bfca77128e024efa8c9971205f304`
- `05_FLAT_WORKING_COPIES/coverage_v1_6.md` — `9f358c9deb673f65e7fd1ccb03964dc64d5bfdb9ecc40b57e15e8ff5cc511d96`
- `05_FLAT_WORKING_COPIES/coverage_v1_6_selfcheck.txt` — `120782601b3685d24b5902f5a767ab91c6d7486d16b0d6bee37ad3333420cab5`
- `05_FLAT_WORKING_COPIES/d4_check.py` — `42a42a3cff3ffc4f1284ed93976eed3b489c7d9aa3708754616a484dcb7394ca`
- `05_FLAT_WORKING_COPIES/d4_crosscheck.py` — `eefad5866145c84da6b1d46af46780b4946ab87fa79b49f2956bd0413df7ed12`
- `05_FLAT_WORKING_COPIES/d4_v2.py` — `1069d1c1dc2f0e1fb937730a29700490051f22079a18f067e6451d222846b5d7`
- `05_FLAT_WORKING_COPIES/d4_v2_mut.py` — `428b99f47917ec8854f34ebd54c28d8ceda55b9aedcbf5ed51b479188a18571c`
- `05_FLAT_WORKING_COPIES/d_gate_adaptation.py` — `be7be4d004aba7d9dec35212a448f013c8435a941156745a96013484652b0a37`
- `05_FLAT_WORKING_COPIES/d_gate_adaptation.txt` — `a4b9e1052002d4d88b63254e0976237f426223eb366c6ad0750c109594dd12e2`
- `05_FLAT_WORKING_COPIES/d_gate_status.md` — `0436682c5703e9d8a6c63342378c68eea273e54bd001b0e03098a79133012e6e`
- `05_FLAT_WORKING_COPIES/eval_smoke.py` — `80b7618bfc4cf6a4e2e2eea283b15b0701cb41f2bbd9c45ae4c82df1c2b08143`
- `05_FLAT_WORKING_COPIES/eval_smoke_stdout.txt` — `c36058dd0850583c6be13fb5eea9a014b2520dcd7456eecde834846f46c83aae`
- `05_FLAT_WORKING_COPIES/eval_smoke_v11.py` — `ed529148e942ec1282d601ac8f8c9b6dbc91938c09c0e6a6c1d236f5430f6ef4`
- `05_FLAT_WORKING_COPIES/eval_smoke_v11_stdout.txt` — `17af40bc9a7f03483968778fc4bc906857d3fecfc564eb7e55676a2d98138b24`
- `05_FLAT_WORKING_COPIES/f_gate_attribution.py` — `87504a2a247a833b7f682712426a08a51a05708541522b2363df64d21a3a8dc8`
- `05_FLAT_WORKING_COPIES/f_gate_attribution.txt` — `bb5687554bc77e293630bc06981abc665022f36872ef65f8d65f1c501758a711`
- `05_FLAT_WORKING_COPIES/f_gate_compare.py` — `c9bf8c233692b287f22a838b25560874f610fb92288e0a7f6580616d69997685`
- `05_FLAT_WORKING_COPIES/f_gate_results.txt` — `00fbfa80940d6756648c9570374f0bf818ba99b3906dcc75ec64f8669401a702`
- `05_FLAT_WORKING_COPIES/finrl_meta_readme_raw.md` — `1c23f322c615980c8bc630cce5438bf14f2d768e171b92b3e95145471c35ae43`
- `05_FLAT_WORKING_COPIES/h1_config.json` — `8b6fe71a5456a66272bef499eb2b1b72dfeeb6768e1950e280b4c39140dedd9f`
- `05_FLAT_WORKING_COPIES/h1_findings.md` — `155effb93720c61e4715b2db19188204cd38f7802512bddebc5d3ac353ea2344`
- `05_FLAT_WORKING_COPIES/h1_montecarlo.py` — `eb80a2a4db19392d23e94fa64840ea0e99942158526bb75fc9b7c218ba5bc3ae`
- `05_FLAT_WORKING_COPIES/h1_prereg.md` — `fd36c4c86aeecac3189b0c83139b05da046a36ea8539666008eb5c035053ed01`
- `05_FLAT_WORKING_COPIES/h1_results.txt` — `521c3dc58ccba68e53824aba7103ba2b378474bbbc2654ccce10873488a40931`
- `05_FLAT_WORKING_COPIES/h1_samplesize.py` — `0d7dc7daa2ac3bff59f61b36194694f1c8b75a449311544f6ec78258f4f7a895`
- `05_FLAT_WORKING_COPIES/h1_samplesize_result.txt` — `425cf9de5680db912f76b5fd5cf31629fd0d73971d33cfe41ecee4733d647a53`
- `05_FLAT_WORKING_COPIES/mutation_battery.py` — `4f819a0daa1db6f3fd68be1dcf2d1334cbb54fa2ed97fb69114111f7e14364d7`
- `05_FLAT_WORKING_COPIES/mutation_battery_v31.py` — `70ddba6c886304c41b0ccfa3d3c715aa8036b62460f7c4f72418bc170d54ad1d`
- `05_FLAT_WORKING_COPIES/pyproject.toml` — `a3fb59f895139b2ed930dab5bc2e886789673d7185a40ed095ce745469d7e064`
- `05_FLAT_WORKING_COPIES/STEP2_REPORT.md` — `71be7c37d3c979f763f5f2296419cb2d58a2b3c5d1e1afb1972652713883feb9`
- `05_FLAT_WORKING_COPIES/v3_seal.py` — `c107dfda2ed0084e0a5832574fa891e02ce7f187ea2d2a76a2b102cd0c849020`
- `CITATION.cff` — `86b18fdbfc466e4e719711fb9c85ca6bd259fb9433a30b04ea2e3bead04abc7f`
- `fin_audit/__init__.py` — `4c201e2f23b9fd33f9e3b7d6bfaa9e1af617437f0a00e8db5f4f3164ec10fb25`
- `fin_audit/_paths.py` — `6d51c48838e3abcf81ea52190606d5ac506942b24ee677ceaf38a57487955847`
- `fin_audit/aggregate.py` — `a667fb0004364eb2fde673a7efe39ff21d96cdef9e846bc21253832375dd51a0`
- `fin_audit/cli.py` — `d2a7b7f09419e35fc5916c024502c818801beb94ae4b0da35d27216de4ae912b`
- `fin_audit/d_gate.py` — `b7e467d9089c7e798e6c9adbcdd81524e5846b2166e040cb1dd6bffbdb925021`
- `fin_audit/ebh.py` — `c752b92842464c74c04ce933b0a11698b6c182f1959a84d537695a97b9c6e2a8`
- `fin_audit/guards.py` — `9e000f6f291fbfefe626a9d8b2d4ee5c5a633bf287435f8109faf32bfa3e7b78`
- `fin_audit/metrics.py` — `05036b4efb9f7753213c509804169db31614c62f9cdf8833d932f6215d9afead`
- `fin_audit/panel.py` — `823a544f3415ebc1a41c9c4a7a231fffc32e7103b60d443cdbea70b5b67771dd`
- `fin_audit/prereg.py` — `1005a0d05b11eaf791e50800b96b9b5b0f043630c36f277736381ffd98595602`
- `fin_audit/report.py` — `dbbbed5c5be11603b366dd9f1f4874a09451621d3c34baecb07c09cf1428b2db`
- `fin_audit/splitter.py` — `1d971d32ff188ecca0567cc6a96798dfc185d97632c0f9753d84afdffc470615`
- `fin_audit_blueprint_rev1.html` — `425c234571c773ac99046d6b1bc5045788a91c79f2108be3d8cbf01a21efe398`
- `fin_audit_blueprint_rev2.html` — `3a5c8e5e06ca5b02d8d4376b25eed933ded351a29da41ec8a71881a9ed9c829b`
- `fin_audit_blueprint_rev3.html` — `78bc210f184962fc66e83995c990517bb7da50278e71c1f7168e7b769c0cc10e`
- `fin_audit_blueprint_rev4.html` — `02ecf083c1d6395600d33d28cc55d4a0de40771025fb8bd5a6e8692bdcdb296a`
- `fin_audit_blueprint_rev5.html` — `73d8514f9c460255e60eb46267991a146876e42b6de7436b9e18a99d063daf59`
- `LICENSE` — `78c1db8ff101f4b0babbd07f351c19c3b1cbddb6497c92707603fe190d66b5e1`
- `NOTICE` — `9d799a9d07dda8860c410e2a7fc5a74732cc3835ac171aff05ea04814944a171`
- `pyproject.toml` — `eb8589bacee828ed9069268ba34b774c7aae6b240bb9d2d3f3d11926a2902791`
- `README.md` — `ddcc89d13cdb195705833fc9bb77761a90687c1166a6a2bea847f5744c97c615`
- `REPRODUCE.md` — `003197ab8b8f610da865860427fba6c6a9d417a26ca97ffda546145937b8f18d`
- `REQUIREMENTS_LOCKED.txt` — `0cc7bb39cbf77c194af6993eb7074ee4f0f0496f8490f169396daf396c7e97ff`
- `SECURITY.md` — `bc6be29bb8c9b169114f51b5553809cdd9d9a3083d4a7107204122f632b224de`
- `STATUS.md` — `517f56f0daa7c0aafa52a8085703eb90ca7a2bdc2ca94bfa404906b8ec925515`
- `tests/conftest.py` — `a034bca277313498596fa68d4290d1534f2ce4c2dba26b71ce22a92edf15c4c2`
- `tests/test_aggregate_ebh.py` — `e70596de896d9b7d5d77fab57b803cce9efcb0f148422669a8634379a13f7370`
- `tests/test_blueprint_claims.py` — `629a5defdb2c866a0a7b878c2fd237cee4c52ef1d488dd4bd2831686299a1a86`
- `tests/test_cli_report.py` — `b1f584f416470959f410853fd3fb4d8458ddfe4531ab6ec4abeff9ff582b7299`
- `tests/test_metrics_alignment.py` — `d712c41defbd556b037b53a4a8f9bc97c2d67819f03919a94789475dc9307b8c`
- `tests/test_panel_dgate.py` — `f90659dcbbd17c5b3872f7c0b16401f299375926f66234f02b0e9fab0d34c671`
- `tests/test_sealed_artifacts.py` — `4da0f8bd288bcfcfc6e1293ecd7380fc360f1d3a6f8586fa91fc4cd2110aff25`
- `tests/test_splitter_equivalence.py` — `b21bfdbb2e3e9e5cf122f8d227d5746c73efee68416a0b037695f4c5b5816c37`

## 状态与边界

- `coverage_v1_6.md` 的 H1 仍是 **UNCERTAIN / 整份暂不签字**；打包不是盖章。
- ⑦ 号账（公布 `0b5d902c…` ≠ 送达 `ed529148…`）在案未销；
  **⑧ 号账（送达代际）已入册 `PATCH_NOTES_v4.md`**，四条流程约束生效；本包带代际后缀。
- 首交 `coverage v1.0`（338 行）不在我侧，本包从 `v1.1` 起；`408=408` 仍仅单方证据。
- **交付代际**：`04_DELIVERY_HISTORY/` 三个历史 zip 是当时状态的字节留档（脚本仍含旧硬编码），
  以 `03_EXPERIMENTS/` v2 修后版为准；交付件按 ⑧ 号约束带后缀（本包 `FINAL_DELIVERY_v7.zip`）。
- **升级计划 ≠ 已实现清单**：`rev1`–`rev4` 是不可变快照，`rev5` 是 1.0.0 当前状态；
  `tests/test_blueprint_claims.py` 把「计划不冒充实现」「四快照指纹不可变」与
  「05 真实 D 门不得冒充完成 / 两扇门一扇都没开」铸成机器断言。
- **F 门未开**：F1–F6 逐符号对一手原文仍按排期；Bailey 主页全文只列两篇系列论文、
  无 SR₀/PSR 公式，仅作作者与系列工作锚点，不因工具链完工而顺手开。
- **D 门未开**：行动清单 05 真实含退市股行情 BLOCKED；夹具记录带 `fixture=True`，
  `env_commit_hash` 读不到记 `UNKNOWN` 并阻塞，不填假值。
- **H1 维持强证伪**：方法创新叙事已收口；`ebh.py` 只是已发表规则的实现。
- **CLI 报告不宣称防篡改保证 / 不可伪造**：SHA-256 只提供可独立复算的篡改检测；
  报告不记录自身哈希（避免自指），不含 wall-clock，同环境同输入逐字节一致。
- 无真实行情、无模型训练、无 API、无 GPU、无前端、无可投稿结论。
- **字节层更正（本次发布）**：`03_EXPERIMENTS/h1/h1_config.json` 原清单记 528 字节 /
  `8b6fe71a`，与本包本体（529 字节 / `9ec13c11`）差 1 字节；现按本体更正，
  历史 528 值仍保存在 `05_FLAT_WORKING_COPIES/h1_config.json`，两件不再标为同源。
