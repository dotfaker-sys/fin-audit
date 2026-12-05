# eval_smoke.py v1.1 — 合成冒烟版 — 2026-12-03
# v1.1 修订(回套第七发, F3 行为面; 契约: 非 PBO 族读数逐字不变, PBO 族读数随实现更正而变):
#   1) cscv_pbo pos 行索引空间错位: v1.0 把冠军【策略 id】误用作 argsort 的【名次行】索引 —
#      两空间值域同宽(0..N−1)故恒合法、静默存活。索引错位两型: 域异宽必崩(v1.0 首崩溃即此类),
#      域同宽恒活静默(本行)。修正: order==best 反演, 取冠军 OOS 名次。
#   2) 新增 S8 哨兵夹具(D4 边界夹具模式移植): 手算期望 PBO=0.0, v1.0 错位版读 1.0 —
#      夹具迫使策略 id 空间与 OOS 名次空间显式分叉, 域同宽静默错位在该夹具上变响。
#   3) 分位带判定一律含边(≤/≥): 离散支撑(k/6)下读数可恰好落在带边; S3(pp_≤lo)、C2(mut≥hi)、
#      dec(≤lo) 同类一并改 — 含边判定在两代实现的带上均判阳性。
#   4) S2 带口径对齐实现: "经验分位带"(400 重抽样 5%/95% 分位); 预注册原词"精确零分布"作废。
#   5) λ 注释对齐公式: λ=(N−pos)/(N+1), 高=冠军 OOS 靠前; fail=λ≤0.5⟺冠军落 OOS 下半区。
#      λ 方向与 F3 全部符号仍待逐符号对一手原文销案。
# 注册范围: 验证行为路径——阴/阳控制组、金丝雀(方向变异+隔离)、ledger→读数通道贯通。
#   不验证公式保真度: 公式待核清单 F1–F6 见下; 未销案前本件读数不作公式正确性证据。
# 公式待核清单(逐符号对一手原文):
#   F1 PSR  z=(SR−SR*)√(n−1)/√(1−γ3·SR+(γ4−1)/4·SR²)  γ3符号/(γ4−1)/4/n−1 — Bailey & López de Prado 2014, JPM 40(5):94–107
#   F2 SR₀  √V[SR]·[(1−γ)Z⁻¹(1−1/N)+γZ⁻¹(1−1/(N·e))]  整式/N·e记法/V估计量(ddof=1) — 同上; N≤1 特判 0(注册)
#   F3 CSCV λ=(N−pos)/(N+1), PBO=P(λ≤0.5), pos=冠军OOS名次(0=最好); 分块Sharpe聚合 — Bailey et al. 2017, JCF 20(4), DOI 10.21314/JCF.2016.322
#   F4 RC   全中心化重采样 V=max_j√T·d̄_j — White 2000, Econometrica 68(5):1097–1126
#   F5 SPA  重中心化 c_j=d̄_j·1{d̄_j>0}+逐模型studentize — Hansen 2005, JBES 23(4):365–380
#   F6 stationary bootstrap 几何块长 — Politis & Romano 1994 / AFML ch.7
# 判定纪律:
#   阴性对照判定=分布级(K 次独立重抽样, 二项容差); 单次读数只记录不设断言——防种子挖掘。
#   边界夹具(C1)按构造定义: 真DSR不检出 ∧ N=1变异检出; 漂移在注册网格上搜索, 取值入 ledger。
#   金丝雀=检验代码方向变异, 不打在数据上; 隔离=恰好翻转对应检验, 其余读数逐位不变。
#   一致性覆盖必须构造、不能观察: 点值夹具读数一致(排列巧合)≠语义一致 — 区分性夹具(S8)钉死。
# 双轨钉死: 期望(判定带/金丝雀目标)活在工件内; ledger=运行期 append-only, 只被程序读取;
#   两者只在断言处相遇。
# 种子: 全部 RNG=default_rng([MASTER,k]), k∈SEEDS(预注册); MASTER=20261203; numpy 版本入 ledger。
# 修订记录: v1.0 首跑响亮崩溃于 cscv_pbo —— 补集组合的组合表索引被误用作块索引
#   (comp 字典值域 0..C−1, 被索引 S 列, 域异宽型) → 改为直接取补集块元组。修复先于任何读数产出。
import numpy as np
from itertools import combinations
from math import sqrt, comb
from statistics import NormalDist
ND = NormalDist()
MASTER = 20261203
SEEDS = {"S1":10,"S2_band":11,"S2_null_head":12,"S2_dsr_cal":13,"S2_rc_cal":14,
         "S2_pbo_check":15,"S3_pos":21,"S4_norm":31,"S4_fat":32,"S5_null":41,
         "S5_pos":42,"S6":51,"S7":71,"C1":61,"C2":62,"C4":64}
def rng_for(k): return np.random.default_rng([MASTER, SEEDS[k]])
RESULTS=[]
def check(cid, ok, note=""):
    RESULTS.append((cid,bool(ok),note))
    print(f"[{'PASS' if ok else 'FAIL'}] {cid} {note}")
    return bool(ok)
# ---------- 统计核心(公式=F1..F6, 全部待核; 本件只断言行为) ----------
def skew_kurt(x):
    x=np.asarray(x,float); m=x-x.mean(); m2=(m**2).mean()
    return (m**3).mean()/m2**1.5, (m**4).mean()/m2**2
def sharpe(x):
    x=np.asarray(x,float); return float(x.mean()/x.std(ddof=1))
def psr_z(sr, sr_star, n, g3, g4):                       # F1
    den=sqrt(max(1e-12,1.0-g3*sr+(g4-1.0)/4.0*sr*sr))
    return (sr-sr_star)*sqrt(n-1)/den
def sr0(sr_list, N):                                    # F2
    if N<=1 or len(sr_list)<2: return 0.0
    v=float(np.var(sr_list,ddof=1))
    if v<=0: return 0.0
    g=0.5772156649015329
    return sqrt(v)*((1-g)*ND.inv_cdf(1-1.0/N)+g*ND.inv_cdf(1-1.0/(N*np.e)))
def dsr_p(matrix, N=None, force_N=None):
    R=np.asarray(matrix,float)
    srs=[sharpe(R[j]) for j in range(R.shape[0])]
    j=int(np.argmax(srs)); n=R.shape[1]; g3,g4=skew_kurt(R[j])
    N_eff=(R.shape[0] if N is None else N) if force_N is None else force_N
    return 1.0-ND.cdf(psr_z(srs[j], sr0(srs,N_eff), n, g3, g4))
def cscv_pbo(matrix, S, rank_flip=False, swap_roles=False):   # F3; M2b=rank_flip, M2a=swap_roles
    R=np.asarray(matrix,float); Ntr,T=R.shape; b=T//S
    Blk=R[:, :S*b].reshape(Ntr,S,b)
    bs=Blk.mean(2)/Blk.std(axis=2,ddof=1)
    combos=np.array(list(combinations(range(S),S//2)))
    oos=np.array([tuple(sorted(set(range(S))-set(c))) for c in map(tuple,combos)])
    A,B_=(combos,oos) if not swap_roles else (oos,combos)   # M2a: IS/OOS 角色互换
    is_s=bs[:,A].mean(axis=2); oos_s=bs[:,B_].mean(axis=2)
    best=is_s.argmax(axis=0)                           # IS 冠军策略 id(逐组合)
    order=np.argsort(-oos_s,axis=0)                    # 行=OOS名次, 列=组合: 该名次的策略id
    pos=(order==best[None,:]).argmax(axis=0)            # v1.1: 冠军 OOS 名次(0=最好); v1.0 错位版(冠军id作名次行索引, 值域同宽故静默)由 S8 哨兵钉死
    lam=(Ntr-pos)/(Ntr+1.0)                            # 相对分: 高=冠军OOS靠前 — F3 逐符号待核
    fails=(lam>0.5) if rank_flip else (lam<=0.5)       # fail ⟺ 冠军落 OOS 下半区; M2b: rank 方向
    return float(fails.mean()), len(combos)
def stat_boot_idx(T,B,ell,rng):                         # F6
    if ell<=1: return rng.integers(0,T,size=(B,T))
    newb=rng.random((B,T))<1.0/ell; newb[:,0]=True
    starts=rng.integers(0,T,size=(B,T))
    idx=np.empty((B,T),dtype=np.int64)
    st=starts[:,0].copy(); run=np.zeros(B,dtype=np.int64)
    for t in range(T):
        nb=newb[:,t]
        st=np.where(nb,starts[:,t],st); run=np.where(nb,0,run+1)
        idx[:,t]=(st+run)%T
    return idx
def rc_spa_p(D, ell=20, B=400, rng=None, stat="rc", iid=False, sign_flip=False):  # F4/F5
    D=np.asarray(D,float); J,T=D.shape
    if sign_flip: D=-D                                  # M3: 统计量符号
    db=D.mean(1)
    if stat=="rc":
        Dc=D-db[:,None]; w=np.full(J,np.sqrt(T))        # F4 全中心化
    else:
        c=np.where(db>0,db,0.0); Dc=D-c[:,None]          # F5 重中心化
        w=np.sqrt(T)/(D.std(1,ddof=1)+1e-12)
    V=float(np.max(w*db))
    idx=stat_boot_idx(T,B,(1 if iid else ell),rng)      # M4: iid
    Vb=np.max(Dc[:,idx].mean(2)*w[:,None],axis=0)
    return float((Vb>=V).mean())
# ---------- 夹具 ----------
T_MAT,J_MAT,T_AR,J_AR,RHO,B_BOOT = 240,10,600,10,0.85,400
def null_matrix(rng): return rng.standard_normal((J_MAT,T_MAT))
def pos_matrix(rng):
    R=rng.standard_normal((J_MAT,T_MAT)); R[0]+=0.45; return R
def fat_noise(rng):
    z=rng.standard_normal((J_MAT,T_MAT))
    x=np.where(rng.random((J_MAT,T_MAT))<0.1, 4.0*z, z)
    return x/x.std()
def ar1(T,J,rho,rng,drift=None):
    e=rng.standard_normal((J,T)); x=np.empty((J,T)); x[:,0]=e[:,0]
    for t in range(1,T): x[:,t]=rho*x[:,t-1]+e[:,t]
    if drift is not None: x[0]=x[0]+drift
    return x
def ar_null(rng): return ar1(T_AR,J_AR,RHO,rng)
def ar_pos(rng):  return ar1(T_AR,J_AR,RHO,rng,drift=0.6)
# ---------- S1 kill-ledger 假数据 + 双视图 ----------
def s1():
    rng=rng_for("S1")
    R=rng.standard_normal((J_MAT,T_MAT)); R[0]+=0.45
    ledger=[dict(id=f"trial_{j+1:03d}",status="done",coverage=1.0,returns=R[j])
            for j in range(J_MAT)]
    ledger+= [dict(id="trial_011",status="abandoned",coverage=0.4,returns=None),
              dict(id="trial_012",status="abandoned",coverage=0.7,returns=None)]
    dsr_N=len(ledger)                                    # 12: 多重检验层全量(注册: N 含废弃)
    cscv_rows=[r for r in ledger if r["coverage"]==1.0]  # 10: 完整覆盖
    sets_equal=(dsr_N==len(cscv_rows))
    print(f"S1 ledger: 条目={len(ledger)} | dsr_N={dsr_N} | cscv_rows={len(cscv_rows)} | sets_equal={sets_equal}")
    if not sets_equal:
        print("  可比性脚注: DSR(N=12)与CSCV(10行)建立在不同 trial set, 两 N 并列报, 可比性受限")
    check("S1_dual_view", dsr_N==12 and len(cscv_rows)==10 and not sets_equal)
# ---------- S2 阴性(分布级) + 经验分位带 ----------
def s2():
    rng=rng_for("S2_dsr_cal"); cnt=sum(dsr_p(null_matrix(rng))<0.05 for _ in range(20))
    check("S2_dsr_cal", cnt<=5, f"20次中p<0.05={cnt}(容差≤5)")
    rng=rng_for("S2_band"); nulls=[cscv_pbo(null_matrix(rng),4)[0] for _ in range(400)]
    band=(float(np.quantile(nulls,0.05)),float(np.quantile(nulls,0.95)))
    print(f"S2 PBO 经验分位带(S=4, 400重抽样×组合枚举, 离散支撑 k/6, 5%/95%): [{band[0]:.3f}, {band[1]:.3f}]")
    rng=rng_for("S2_pbo_check")
    inb=sum(band[0]<=cscv_pbo(null_matrix(rng),4)[0]<=band[1] for _ in range(40))
    check("S2_pbo_cal", inb>=30, f"40次新鲜落带={inb}(容差≥30)")
    rng=rng_for("S2_rc_cal"); cr=cs=0
    for _ in range(20):
        D=ar_null(rng)
        if rc_spa_p(D,rng=rng,stat="rc")<0.05: cr+=1
        if rc_spa_p(D,rng=rng,stat="spa")<0.05: cs+=1
    check("S2_rcspa_cal", cr<=5 and cs<=5, f"RC={cr}/20, SPA={cs}/20(容差≤5)")
    rng=rng_for("S2_null_head"); M0=null_matrix(rng); D0=ar_null(rng)
    print(f"S2 阴性单次读数(只记录不判定): DSR p={dsr_p(M0):.3f} | PBO={cscv_pbo(M0,4)[0]:.3f} "
          f"| RC p={rc_spa_p(D0,rng=rng,stat='rc'):.3f} | SPA p={rc_spa_p(D0,rng=rng,stat='spa'):.3f}")
    return band
# ---------- S3 阳性: 四类全检出 ----------
def s3(band):
    rng=rng_for("S3_pos"); M=pos_matrix(rng); D=ar_pos(rng)
    pd_,pp_=dsr_p(M,N=J_MAT),cscv_pbo(M,4)[0]
    pr=rc_spa_p(D,rng=rng,stat="rc"); ps=rc_spa_p(D,rng=rng,stat="spa")
    print(f"S3 阳性: DSR p={pd_:.4f} | PBO={pp_:.3f}(带下沿{band[0]:.3f}, 技能存续) | RC p={pr:.4f} | SPA p={ps:.4f}")
    check("S3_pos", pd_<0.05 and pp_<=band[0] and pr<0.05 and ps<0.05)   # v1.1 含边: 离散支撑读数可恰落带边
# ---------- S4 双因子 2×2 ----------
def s4():
    rng=rng_for("S4_norm"); Mn=rng.standard_normal((J_MAT,T_MAT))
    rng=rng_for("S4_fat"); Mf=fat_noise(rng); Mf[0]+=0.6
    out={}
    for tag,M,N in (("norm_N1",Mn[:1],1),("norm_N10",Mn,J_MAT),
                     ("fat_N1",Mf[:1],1),("fat_N10",Mf,J_MAT)):
        srs=[sharpe(M[j]) for j in range(M.shape[0])]
        j=int(np.argmax(srs)); n=M.shape[1]; g3,g4=skew_kurt(M[j])
        s0=sr0(srs,N)
        gap1=psr_z(srs[j],0.0,n,g3,g4)-psr_z(srs[j],s0,n,g3,g4)
        gap2=psr_z(srs[j],s0,n,0.0,3.0)-psr_z(srs[j],s0,n,g3,g4)
        out[tag]=(srs[j],s0,g3,g4,gap1,gap2)
        print(f"S4 {tag}: SR={srs[j]:.3f} SR0={s0:.3f} g3={g3:.2f} g4={g4:.2f} Gap1={gap1:.3f} Gap2={gap2:.3f}")
    check("S4_sr0_N1_is0", out["norm_N1"][1]==0.0 and out["fat_N1"][1]==0.0)
    check("S4_gap1_N1_zero", abs(out["norm_N1"][4])<1e-12 and abs(out["fat_N1"][4])<1e-12)
    check("S4_gap1_N10_pos", out["norm_N10"][4]>0 and out["fat_N10"][4]>0)
    check("S4_gap2_axis", out["fat_N10"][5]>out["norm_N10"][5]+0.10
          and out["fat_N1"][5]>0.10 and abs(out["norm_N1"][5])<0.05)
    M1=Mn[:1]; sr=sharpe(M1[0]); g3,g4=skew_kurt(M1[0])
    check("S4_dsr_eq_psr_N1",
          abs(dsr_p(M1,force_N=1)-(1-ND.cdf(psr_z(sr,0.0,T_MAT,g3,g4))))<1e-12)
# ---------- S5 CSCV 两档 ----------
def s5():
    rng=rng_for("S5_null"); p4s=[]; p16s=[]
    for _ in range(20):
        M0=null_matrix(rng)
        p4s.append(cscv_pbo(M0,4)[0]); p16s.append(cscv_pbo(M0,16)[0])
    m4,m16=float(np.mean(p4s)),float(np.mean(p16s))
    print(f"S5 零假设(20矩阵): mean PBO(S=4)={m4:.3f} | mean PBO(S=16)={m16:.3f}")
    check("S5_null_center", 0.35<=m4<=0.65 and 0.42<=m16<=0.58)
    rng=rng_for("S5_pos"); M=pos_matrix(rng)
    q4,_=cscv_pbo(M,4); q16,c16=cscv_pbo(M,16)
    print(f"S5 阳性: PBO(S=4)={q4:.3f} | PBO(S=16)={q16:.4f} | 组合数 6→{c16}")
    check("S5_combo_counts", cscv_pbo(M,4)[1]==6 and c16==comb(16,8)==12870)
    check("S5_pos_consistency", q4<=1/6 and q16<=1/6)
# ---------- S6 块长网格 ----------
def s6():
    rng=rng_for("S6"); rows=[]
    for tag,D in (("null",ar_null(rng)),("pos",ar_pos(rng))):
        for ell in (1,2,5,10,20):
            pr=rc_spa_p(D,ell=ell,B=B_BOOT,rng=rng,stat="rc")
            ps=rc_spa_p(D,ell=ell,B=B_BOOT,rng=rng,stat="spa")
            rows.append((tag,ell,pr,ps))
            print(f"S6 ledger | {tag} | ℓ={ell:>2} | RC p={pr:.4f} | SPA p={ps:.4f}")
    d={(t,e):(r,s) for t,e,r,s in rows}
    check("S6_null_iid_deviation", d[("null",1)][0]<0.05 and d[("null",1)][1]<0.05)
    check("S6_block_stability", d[("null",10)][0]>d[("null",1)][0])
    check("S6_pos_all_reject", all(r<0.05 and s<0.05 for t,e,r,s in rows if t=="pos"))
# ---------- S7 金丝雀×4(代码级方向变异+隔离) ----------
def s7(band):
    def suite(M,D,N=None,sk=0):
        r=np.random.default_rng([MASTER,SEEDS["S7"],sk])
        return {"DSR":dsr_p(M,N=N), "PBO":cscv_pbo(M,4)[0],
                "RC":rc_spa_p(D,rng=r,stat="rc"), "SPA":rc_spa_p(D,rng=r,stat="spa")}
    dec=lambda k,v: (v<0.05) if k!="PBO" else (v<=band[0])   # v1.1 含边: 离散支撑可恰落带边
    # C1 DSR 喂 N=1 — 边界夹具按构造定义: 真DSR不检出 ∧ N=1变异检出
    rng=rng_for("C1"); Mc=None; drift=None
    for dc in (0.15,0.17,0.13,0.19,0.16,0.14,0.18,0.12):
        C=rng.standard_normal((J_MAT,T_MAT)); C[0]+=dc
        srs=[sharpe(C[j]) for j in range(J_MAT)]
        if int(np.argmax(srs))==0 and dsr_p(C,N=J_MAT)>0.05 and dsr_p(C,force_N=1)<0.05:
            Mc,drift=C,dc; break
    assert Mc is not None, "边界夹具未落窗(注册网格尽) — 扩网格走对拍"
    Dc1=ar_null(np.random.default_rng([MASTER,SEEDS["C1"],1]))
    pre=suite(Mc,Dc1,N=J_MAT,sk=1); mut=suite(Mc,Dc1,N=1,sk=1)
    fl=[k for k in pre if dec(k,pre[k])!=dec(k,mut[k])]
    same=all(mut[k]==pre[k] for k in pre if k not in fl)
    print(f"S7 C1(DSR喂N=1): drift={drift} champSR={sharpe(Mc[0]):.3f} | "
          f"DSR p {pre['DSR']:.3f}→{mut['DSR']:.3f} | 翻转={fl} | 其余逐位不变={same}")
    check("S7_C1", fl==["DSR"] and same and pre["DSR"]>0.05 and mut["DSR"]<0.05)
    # C2 PBO rank 方向(λ↔1−λ; 早前注册口径)。先记档 M2a(角色互换)=决策不变异(空转金丝雀)
    rng=rng_for("C2"); M=pos_matrix(rng); D=ar_pos(rng)
    pre=suite(M,D,N=J_MAT,sk=2)
    mut_swap=cscv_pbo(M,4,swap_roles=True)[0]
    vac=(dec("PBO",mut_swap)==dec("PBO",pre["PBO"]))
    print(f"S7 C2 前置: M2a(角色互换) PBO {pre['PBO']:.3f}→{mut_swap:.3f} | 决策不变={vac}(空转金丝雀, 记档不采)")
    mut_pbo=cscv_pbo(M,4,rank_flip=True)[0]
    fl=["PBO"] if dec("PBO",pre["PBO"])!=dec("PBO",mut_pbo) else []
    print(f"S7 C2(PBO rank方向): PBO {pre['PBO']:.3f}→{mut_pbo:.3f} | 翻转={fl}")
    check("S7_C2", fl==["PBO"] and pre["PBO"]<=band[0] and mut_pbo>=band[1] and vac)   # v1.1 含边
    # C3 RC-SPA 统计量符号
    pre=suite(M,D,N=J_MAT,sk=3)
    r=np.random.default_rng([MASTER,SEEDS["S7"],3])
    mrc=rc_spa_p(D,rng=r,stat="rc",sign_flip=True)
    mspa=rc_spa_p(D,rng=r,stat="spa",sign_flip=True)
    fl=[k for k,v in (("RC",mrc),("SPA",mspa)) if (pre[k]<0.05)!=(v<0.05)]
    same=all(suite(M,D,N=J_MAT,sk=3)[k]==pre[k] for k in ("DSR","PBO"))
    print(f"S7 C3(RC-SPA符号): RC {pre['RC']:.4f}→{mrc:.3f} | SPA {pre['SPA']:.4f}→{mspa:.3f} | 翻转={fl} | DSR/PBO不变={same}")
    check("S7_C3", sorted(fl)==["RC","SPA"] and mrc>0.05 and mspa>0.05 and same)
    # C4 bootstrap 改 iid — 机制级判定: p 塌缩且穿 0.05
    rng=rng_for("C4"); Mz=null_matrix(rng); Dz=ar_null(rng)
    pre=suite(Mz,Dz,N=J_MAT,sk=4)
    r=np.random.default_rng([MASTER,SEEDS["S7"],4])
    mrc=rc_spa_p(Dz,rng=r,stat="rc",iid=True)
    mspa=rc_spa_p(Dz,rng=r,stat="spa",iid=True)
    re_=suite(Mz,Dz,N=J_MAT,sk=4)
    others=re_["DSR"]==pre["DSR"] and re_["PBO"]==pre["PBO"]
    print(f"S7 C4(bootstrap iid): RC {pre['RC']:.3f}→{mrc:.4f} | SPA {pre['SPA']:.3f}→{mspa:.4f} | DSR/PBO不变={others}")
    check("S7_C4", mrc<0.05 and mspa<0.05 and mrc<pre["RC"] and mspa<pre["SPA"] and others)
# ---------- S8 CSCV 哨兵夹具(回套第七发; D4 边界夹具模式移植) ----------
def s8():
    """手算夹具: 3 策略 × T=4, S=2(b=2)。策略1 每块 Sharpe 最高 → 双组合 IS 冠军均=策略1;
    且其 OOS 每块榜首 → 冠军 OOS 名次恒 0 → 双组合零失败 → PBO=0.0(手算期望)。
    v1.0 错位版 pos=argsort[best,...] 把冠军 id=1 用作名次行 → 取"名次1的策略id"=2 →
    λ=(3−2)/4≤0.5 双失败 → 读 1.0。哨兵迫使策略 id 空间与名次空间显式分叉 —
    值域同宽(0..2)的静默错位在该夹具上变响。"""
    SENT=np.array([[-0.9,-1.1,-0.9,-1.1],
                   [ 1.1, 0.9, 1.1, 0.9],
                   [ 0.1,-0.1, 0.1,-0.1]])
    p,ncomb=cscv_pbo(SENT,2)
    print(f"S8 哨兵: PBO={p:.3f} | 组合数={ncomb} | 手算期望=0.0(冠军双组合 OOS 榜首)")
    check("S8_sentinel", p==0.0 and ncomb==2)
if __name__=="__main__":
    print(f"SMOKE LEDGER | numpy {np.__version__} | MASTER={MASTER} | SEEDS={SEEDS}")
    print(f"SMOKE LEDGER | T_MAT={T_MAT} J_MAT={J_MAT} T_AR={T_AR} RHO={RHO} B_BOOT={B_BOOT}")
    s1(); band=s2(); s3(band); s4(); s5(); s6(); s7(band); s8()
    fails=[c for c,ok,_ in RESULTS if not ok]
    print("eval_smoke v1.1: "+(f"ALL GREEN ({len(RESULTS)-len(fails)}/{len(RESULTS)})"
          if not fails else f"RED {fails}"))
    assert not fails
# canary ascii comment drift
