# -*- coding: utf-8 -*-
"""provenance_hash_basis_fix.py — round-11 哈希基准更正（CI run #19 检出态缺陷修复）。

缺陷（tests/test_caliber_crosscheck.py 在全新检出态首次暴露）：
  data_provenance.json 的 file_sha256 按 **CRLF 工作副本**字节记录——开发机上
  校验自洽（preflight/validate 全过），但 .gitattributes `* text=auto eol=lf`
  使 git blob 与一切全新检出（含 CI）为 **LF 字节** → 16/16 记录哈希在检出态
  全部失配（CI run #19 红；此前 #15–#18 绿是因无测试在检出态验证真实 provenance）。

修复原则：
  1. **数据内容零变化**——工作副本与 blob 仅换行基准不同（text=auto 清洗）；
  2. 哈希基准统一为 **检出/git blob 字节（LF）**，与 tools/build_manifest.py 的
     LF 口径一致（第三方 clone 后可独立复算）；
  3. 工作副本重写为 LF，使开发机与检出态一致；
  4. 逐资产 notes 追加勘误注记（含更正前记录），transform_steps 追加 hash_verify
     步骤留痕——不静默改写。
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
PROV = REPO / "03_EXPERIMENTS" / "d_gate" / "data_provenance.json"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    prov = json.loads(PROV.read_text(encoding="utf-8"))
    corrected = 0
    for a in prov["assets"]:
        rel = a["file"].replace("\\", "/")
        blob = subprocess.run(["git", "show", "HEAD:" + rel],
                              capture_output=True, check=True).stdout
        p = REPO / rel
        old = a["file_sha256"]
        p.write_bytes(blob)                      # 工作副本 = 检出字节（LF）
        new = sha(blob)
        if old != new:
            note_add = (f" round-11 哈希基准更正：原 file_sha256 {old[:16]}… 按 CRLF "
                        f"工作副本字节记录（开发机校验自洽、全新检出失配，CI run #19 暴露）；"
                        f"现按检出/git blob 字节（LF）记录，数据内容零变化（仅换行基准）。")
            a["notes"] = (a.get("notes", "") + note_add).strip()
            a["file_sha256"] = new
            corrected += 1
    prov["dataset"]["transform_steps"].append({
        "step": len(prov["dataset"]["transform_steps"]) + 1,
        "operation": "hash_verify",
        "input": "realdata_snapshot/*.csv 工作副本（CRLF）与 git blob（LF，检出字节）",
        "output": "file_sha256 统一按检出字节（LF）重算；16 个工作副本重写为 LF 与检出一致",
        "params": {"basis": "checkout_bytes_lf",
                   "reason": "CI fresh-checkout hash mismatch (run #19); content unchanged",
                   "convention_alignment": "tools/build_manifest.py text-files LF 口径",
                   "corrected_count": corrected},
        "script": "03_EXPERIMENTS/d_gate/provenance_hash_basis_fix.py"})
    PROV.write_text(json.dumps(prov, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8", newline="\n")
    print(f"corrected {corrected}/16 asset hashes to checkout basis (LF)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
