# hash_ladder.py — 源轴归因梯子 — 2026-12-03
# 用法: python hash_ladder.py <file>   五梯级, 逐级抹一层自由度:
#   R0 字节层(全文件)  R1 Unicode归一化(NFC)  R2 非ASCII串→"?"骨架  R3 非ASCII全删
#   R4 语义层(AST dump; 注释与排版不进AST) —— R4相等 ⟺ 两文本是同一个程序
# 注意: R4 须同 Python 版本比(AST表示随版本变); 版本异则只比 R2/R3。
import sys, hashlib, ast, re, unicodedata
path = sys.argv[1] if len(sys.argv) > 1 else "eval_smoke_v11.py"
raw = open(path, "rb").read(); txt = raw.decode("utf-8")
print(f"file={path} bytes={len(raw)} lines={txt.count(chr(10))} python={sys.version.split()[0]}")
print("R0", hashlib.sha256(raw).hexdigest()[:16])
print("R1", hashlib.sha256(unicodedata.normalize("NFC", txt).encode()).hexdigest()[:16])
print("R2", hashlib.sha256(re.sub(r"[^\x00-\x7f]+", "?", txt).encode()).hexdigest()[:16])
print("R3", hashlib.sha256(re.sub(r"[^\x00-\x7f]", "", txt).encode()).hexdigest()[:16])
print("R4", hashlib.sha256(ast.dump(ast.parse(txt), annotate_fields=False).encode()).hexdigest()[:16])
