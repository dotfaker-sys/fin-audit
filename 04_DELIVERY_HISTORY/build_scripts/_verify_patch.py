import os,subprocess,sys,hashlib
D='/data/workspace/FINAL_DELIVERY'
E=D+'/03_EXPERIMENTS'
scripts={
 'h1/h1_samplesize.py':'h1/h1_samplesize_result.txt',
 'h1/h1_montecarlo.py':'h1/h1_results.txt',
 'f_gate/f_gate_compare.py':'f_gate/f_gate_results.txt',
 'f_gate/f_gate_attribution.py':'f_gate/f_gate_attribution.txt',
 'd_gate/d_gate_adaptation.py':'d_gate/d_gate_adaptation.txt',
}
# 先存旧存档字节，供逐字对拍
old={k:open(os.path.join(E,v),'rb').read() for k,v in scripts.items()}
cwds={
 'A_包根':(D,lambda s:os.path.join('03_EXPERIMENTS',s)),
 'B_任意CWD':('/data/workspace',lambda s:os.path.join(D,'03_EXPERIMENTS',s)),
 'C_脚本同目录':(None,None),
}
allok=True
for tag,(cwd,fn) in cwds.items():
    print(f'=== {tag} ===')
    for s,res in scripts.items():
        if cwd is None:
            c=os.path.join(E,os.path.dirname(s)); cmd=[sys.executable,os.path.basename(s)]
        else:
            c=cwd; cmd=[sys.executable,fn(s)]
        r=subprocess.run(cmd,cwd=c,capture_output=True,text=True,timeout=180)
        ok = (r.returncode==0)
        same = (r.stdout.encode('utf-8')==old[s]) if ok else False
        allok &= ok and same
        flag='OK' if (ok and same) else 'FAIL'
        print(f'  [{flag}] {s:<36} rc={r.returncode} 读数保持={same}')
        if not ok: print('       stderr:',r.stderr.strip()[-400:])
        if ok and not same:
            print('       stdout head:',r.stdout.strip()[:150])
print()
print('=== 路径硬编码残留扫描（03_EXPERIMENTS） ===')
import re
pat=re.compile(r"_verify_unzip|/data/workspace/|open\(\s*['\"](?!.*out_path)")
hits=0
for base,dirs,fs in os.walk(E):
    for f in fs:
        if not f.endswith('.py'): continue
        p=os.path.join(base,f)
        for i,l in enumerate(open(p,encoding='utf-8'),1):
            if pat.search(l): hits+=1; print(f'  L{i} {p}: {l.rstrip()[:100]}')
print(f'残留命中 = {hits}')
print()
print('ALL_GREEN_AND_BYTE_IDENTICAL =',allok and hits==0)
