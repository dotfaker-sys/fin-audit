# -*- coding: utf-8 -*-
"""render_quarto.py — Quarto 报告渲染（round-34，可选外部工具，零 Python 依赖）。

选型裁定（STACK_ADOPTION_RULING.md）：Quarto 是**外部 CLI 二进制**，不进 pip 依赖、
不进锁定环境；本模块只做"检测 → 调用 → 诚实降级"：
* quarto CLI 可用：report.md → 自包含 HTML（带目录/交叉引用/排版），落
  ``report_quarto.html``，可随复核包发出。
* quarto CLI 不可用：返回 None 并如实说明——现有内建 HTML 导出
  （web.py /html-report）与 PDF 导出不受影响。
绝不伪造 Quarto 产物；渲染失败原样报错。
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

__all__ = ["quarto_available", "render_report_html"]

SCHEMA_NOTE = ("由 Quarto 渲染（pandoc 引擎）：目录与交叉引用由工具生成；"
               "内容 = report.md 原文，不新增读数、不改哈希账目。")


def quarto_available() -> str | None:
    """检测 quarto CLI；可用返回版本串，不可用返回 None。"""
    exe = shutil.which("quarto")
    if exe is None:
        return None
    try:
        r = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=30)
        return (r.stdout or r.stderr).strip().splitlines()[0] if (r.stdout or r.stderr) else "unknown"
    except Exception:
        return None


def render_report_html(md_path: str | Path, out_dir: str | Path) -> Path | None:
    """report.md → report_quarto.html（quarto CLI 可用时）；不可用 → None。"""
    version = quarto_available()
    if version is None:
        return None
    src = Path(md_path)
    if not src.is_file():
        raise FileNotFoundError(f"报告 Markdown 不存在: {src}")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    dst = out / "report_quarto.html"
    cmd = [shutil.which("quarto"), "render", str(src), "to", "html",
           "--output", dst.name, "--output-dir", str(out),
           "--metadata", f'title=fin-audit 审计报告 {src.parent.name}',
           "--metadata", f'note={SCHEMA_NOTE}']
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise RuntimeError(f"quarto render 失败（rc={r.returncode}）: "
                           f"{(r.stderr or r.stdout)[-800:]}")
    if not dst.is_file():
        raise RuntimeError(f"quarto render 未产出文件: {dst}")
    return dst


def main(argv: list[str] | None = None) -> int:
    """CLI 入口：fin-audit-quarto <report.md> [out_dir]。检测失败如实退出码 2。"""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: python -m fin_audit.render_quarto <report.md> [out_dir]",
              file=sys.stderr)
        return 2
    md = Path(argv[0])
    out = Path(argv[1]) if len(argv) > 1 else md.parent
    v = quarto_available()
    if v is None:
        print("quarto CLI 未安装（可选外部工具）——内建 HTML/PDF 导出不受影响；"
              "安装见 https://quarto.org/docs/get-started/", file=sys.stderr)
        return 2
    try:
        dst = render_report_html(md, out)
    except Exception as ex:
        print(f"fin-audit quarto: {ex}", file=sys.stderr)
        return 2
    print(f"fin-audit quarto: {v} → {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
