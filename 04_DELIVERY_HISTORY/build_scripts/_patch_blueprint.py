# -*- coding: utf-8 -*-
import re,os,hashlib,shutil
SRC='/data/inputs/fin_audit 从 0.1.0 到 1.0.0 的完整工程演进蓝图.html'
DST='/data/workspace/FINAL_DELIVERY/fin_audit_blueprint_rev1.html'
t=open(SRC,encoding='utf-8').read()
orig=hashlib.sha256(t.encode()).hexdigest()[:16]
P=[]
def rep(tag,old,new,cnt=1):
    global t
    n=t.count(old)
    assert n==cnt, f'{tag}: 命中 {n} 次, 期望 {cnt} | {old[:70]}'
    t=t.replace(old,new)
    P.append(tag)

# ① hero 109/109 读数错 + 把两类证据压成一个分数
rep('① 109/109 → 109+1 与 15 次复跑分列',
'''<div class="metric-val">109 / 109</div>
          <div class="metric-desc">v2 交付包全量哈希与跨目录复跑已验证</div>''',
'''<div class="metric-val">109 + 1</div>
          <div class="metric-desc">109 文件哈希 + 1 MANIFEST = 110 条目；另有 3 CWD × 5 脚本 = 15 次复跑全绿</div>''')

# ② O(T log T) 是 v0.2.0 目标，不是 0.1.0 既成事实
rep('② O(T log T) 标注未实现',
'''<div class="metric-val">O(T log T)</div>
          <div class="metric-desc">以 searchsorted 替代原 O(T²) 索引扫描</div>''',
'''<div class="metric-val">O(T log T)</div>
          <div class="metric-desc">v0.2.0 目标；当前 0.1.0 未实现（封板件仍有 4 处 .index）</div>''')

# ③ 最重：对齐另一个实现 ≠ 逐符号对一手原文销案
rep('③a 小节标题去越权',
'<h3>metrics.py 与 F1–F6 逐符号销案</h3>',
'<h3>metrics.py 与实现口径对齐（F 门不提前开）</h3>')
rep('③b 补证词边界声明',
'''<p>新建 <code>DSRReport(psr, dsr_p_value, sr0, n_naive, n_effective, skew, kurt)</code> 数据类，强制同时暴露 <code>psr</code> 与 <code>dsr_p_value</code>。同时对齐三处公式细节：统一 <code>skew_kurt</code> 与 <code>sharpe</code> 的自由度口径；在 <code>cscv_pbo</code> 中检测 <code>T % S != 0</code> 截断并输出警告；对 SPA 直接包装 <code>arch.bootstrap.SPA</code> 输出 <code>lower / consistent / upper</code> 三档结果。</p>''',
'''<p>新建 <code>DSRReport(psr, dsr_p_value, sr0, n_naive, n_effective, cscv_rows, skew, kurt)</code> 数据类，强制同时暴露 <code>psr</code> 与 <code>dsr_p_value</code>。同时对齐三处实现细节：统一 <code>skew_kurt</code> 与 <code>sharpe</code> 的自由度口径；在 <code>cscv_pbo</code> 中检测 <code>T % S != 0</code> 截断并输出警告；对 SPA 直接包装 <code>arch.bootstrap.SPA</code> 输出 <code>lower / consistent / upper</code> 三档结果。<strong>边界：</strong>与 <code>purgedcv</code> / <code>arch</code> 对齐是「实现对齐另一个实现」，产出的是<strong>实现差异声明表</strong>；F1–F6 逐符号销案必须逐符号对一手原文，仍按排期独立触发，不因摸过开源包提前开门。</p>''')
rep('③c 行动清单 03 任务描述',
'''<td>编写 <code>fin_audit/metrics.py</code>，拆分 <code>psr / dsr_p_value</code>，接入 <code>effective_n_trials</code> 与 <code>arch.SPA</code> 三口径</td>
            <td>逐符号对照 F1–F6 形成定稿对照表；<code>S8</code> 哨兵与单调性测试全绿</td>''',
'''<td>编写 <code>fin_audit/metrics.py</code>，拆分 <code>psr / dsr_p_value</code>，并列暴露 <code>n_naive / n_effective / cscv_rows</code> 并接 <code>arch.SPA</code> 三口径</td>
            <td>与 <code>purgedcv</code> / <code>arch</code> 形成实现差异声明表；<code>S8</code> 哨兵与单调性测试全绿；<strong>F1–F6 逐符号销案仍待一手原文，不在本版关闭</strong></td>''')

# ④ effective_n_trials 不能单值替换注册口径
rep('④ SVG 处置行三值并列',
'处置：F-C 在 metrics.py 同时返回双字段；F-D 默认接入 effective_n_trials；F-A 在 splitter.py 参数化契约',
'处置：F-C 同时返回双字段；F-D 三值并列报（naive / effective / cscv_rows）＋可比性脚注；F-A 在 splitter.py 参数化契约')
rep('④ 正文补 N 口径边界',
'''<p class="measure">F 门对拍已经精准定位了现有实现与 <code>purgedcv 1.0.4</code> / <code>arch 9.0.0</code> 之间的差异。v0.2.0 不需要发明任何新公式，只需要在 <code>fin_audit/metrics.py</code> 与 <code>fin_audit/splitter.py</code> 里把这三处对齐并加上自动化回归测试。</p>''',
'''<p class="measure">F 门对拍已经精准定位了现有实现与 <code>purgedcv 1.0.4</code> / <code>arch 9.0.0</code> 之间的差异。v0.2.0 不需要发明任何新公式，只需要在 <code>fin_audit/metrics.py</code> 与 <code>fin_audit/splitter.py</code> 里把这三处对齐并加上自动化回归测试。<strong>N 口径边界：</strong><code>dsr_N=12</code>（含废弃条目）与 <code>cscv_rows=10</code>（完整覆盖）是 S1 已落码的注册双视图；<code>effective_n_trials</code> 是包文档自认的启发式估计，且输入要求按运行顺序的 trial 性能序列（废弃条目无 returns）。因此三值并列报出、保留可比性脚注，<strong>不得用单一值覆盖注册口径</strong>。</p>''')

# ⑤ pytest 门禁必须继承封板件子进程例外
rep('⑤ 行动清单 01 补子进程例外',
'''<td>创建 <code>tests/</code>，把现有 <code>d4_crosscheck</code>、<code>eval_smoke_v11</code>、跨 CWD 复跑和 <code>mutation_battery_v31</code> 封装进 <code>pytest</code></td>
            <td>包根执行 <code>pytest -q</code> 全部通过，且 <code>01_SEALED_PROTOCOL</code> 哈希不变</td>''',
'''<td>创建 <code>tests/</code>，把现有 <code>d4_crosscheck</code>、<code>eval_smoke_v11</code>、跨 CWD 复跑和 <code>mutation_battery_v31</code> 封装进 <code>pytest</code>；<code>guards.py</code> 对电池类封板件一律以 <code>cwd=seal 目录</code> 的<strong>子进程</strong>调用</td>
            <td>包根执行 <code>pytest -q</code> 全部通过，且 <code>01_SEALED_PROTOCOL</code> 哈希不变；<strong>不得原地 import 电池件</strong>（其 <code>Path("d4_crosscheck.py")</code> 与历史绝对路径依赖 CWD）</td>''')

# ⑥ 阈值预注册
rep('⑥ 覆盖率阈值入预注册配置',
'''低于阈值（如 0.5）的资产自动进入废弃视图并记录进 <code>kill_ledger</code>''',
'''低于<strong>预注册阈值</strong>（初值 0.5，写死在冻结配置内、改动走对拍协议）的资产自动进入废弃视图；<code>kill_ledger</code> 由运行期程序 append-only 写入，不手抄''')

# ⑦ env_commit_hash 不拿本机 git 冒充
rep('⑦ D1 字段留空 / UNKNOWN',
'''一旦发现不一致，自动截取代码/配置来源并填入 <code>observed</code> 与当前 <code>git rev-parse HEAD</code> 哈希。''',
'''一旦发现不一致，自动填入能从离线输入契约元数据读到的 <code>observed</code>；<code>source</code> / <code>env_commit_hash</code> 读不到时记 <code>UNKNOWN</code> 并触发例外。<strong>D1 回传字段一律留空待真数据、不填假值，不拿本机 <code>git rev-parse HEAD</code> 冒充环境指纹</strong>（指纹必须来自交付本体）。''')

# ⑧ 架构图 confseq 措辞
rep('⑧ 架构图不宣称 filtration 安全性',
'arch 9.0.0（SPA 三口径）· rliable · confseq',
'arch 9.0.0（SPA 三口径）· rliable · e-BH 决策通道')

# 追加修订记录小节（在行动清单 section 之后、</main> 之前）
record='''  <section class="sec">
    <h2>修订记录 rev1（8 处，按「先跑再签」对表后落地）</h2>
    <p class="measure">本稿对原蓝图做了 8 处收窄，全部属证词域与口径边界，<strong>不改变四里程碑结构、不新增 GAP、不升版</strong>。原文件 SHA-256[:16] = <code>%s</code>。</p>
    <div class="table-wrap"><table><thead><tr><th>编号</th><th>原表述问题</th><th>rev1 处置</th></tr></thead><tbody>
      <tr><td class="num">01</td><td><code>109 / 109</code> 读数错且把静态哈希与跨 CWD 复跑压成一个分数</td><td>改为 109 哈希 + 1 MANIFEST = 110 条目；15 次复跑单列</td></tr>
      <tr><td class="num">02</td><td>hero 的 <code>O(T log T)</code> 会被读成已完成</td><td>标注 v0.2.0 目标，当前 0.1.0 封板件仍有 4 处 <code>.index</code></td></tr>
      <tr><td class="num">03</td><td>「F1–F6 逐符号销案」越权：对齐开源实现 ≠ 对一手原文</td><td>改为「实现差异声明表」，F 门维持按排期独立触发</td></tr>
      <tr><td class="num">04</td><td><code>effective_n_trials</code> 单值替换会抹掉 S1 双视图与可比性脚注</td><td>三值并列 <code>n_naive / n_effective / cscv_rows</code></td></tr>
      <tr><td class="num">05</td><td>行动清单 01 的「包根 pytest 全绿」按现状会炸</td><td>补 <code>guards.py</code> 以 <code>cwd=seal</code> 子进程调用，不原地 import</td></tr>
      <tr><td class="num">06</td><td>覆盖率阈值「如 0.5」散落在实现里</td><td>预注册配置 + 改动走对拍；ledger 运行期 append-only</td></tr>
      <tr><td class="num">07</td><td><code>git rev-parse HEAD</code> 冒充 <code>env_commit_hash</code></td><td>D1 字段留空 / <code>UNKNOWN</code> 触发例外，不填假值</td></tr>
      <tr><td class="num">08</td><td>架构图 <code>confseq</code> 易被读成 filtration 安全性已解决</td><td>改为「e-BH 决策通道」，与 H1 强证伪后的口径一致</td></tr>
    </tbody></table></div>
    <p class="measure"><strong>状态：</strong>本稿是<strong>修订后的升级计划</strong>，不是已实现清单。当前 <code>pyproject</code> 仍为 <code>0.1.0</code>；行动清单 01 与 02 已按本稿开工（见 <code>PATCH_NOTES_v3.md</code>），03 以后未动。</p>
  </section>

'''%orig
t=t.replace('</main>',record+'</main>')
open(DST,'w',encoding='utf-8').write(t)
new=hashlib.sha256(t.encode()).hexdigest()[:16]
print('原 sha16 =',orig,'| 修订稿 sha16 =',new)
print('修订处数 =',len(P),'| 各处置:'); [print('  ',x) for x in P]
print('bytes =',len(t.encode()),'| lines =',len(t.splitlines()))
print('含 </html> =','</html>' in t,'| 小节数 =',t.count('<section'))
