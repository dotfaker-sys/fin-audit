# STACK ADOPTION RULING — 外部组件选型裁定（round-34）

- 日期：2026-12-08
- 裁定人：用户（选型单 + "组件越多，越容易像玩具"警告）；执行裁定：助手按仓库纪律取证后落地
- 判据（用户原话）：**"不像玩具"的关键不在 UI 组件多不多，而在三件事：有真实的运行记录、有失败态展示、有可追溯的证据链。**
- 与 GPL 裁定（GPL_ENGINE_RULING.md）同构：借能力不搬负担；每进一个依赖多背一套版本锁定与 CI——fin-audit 已在 rliable/arch/statsmodels 冲突上付出过代价。

## 现状取证（2026-12-08，portable-python 实测）

锁定环境核心：numpy 2.5.5 / pandas 2.3.3 / scipy 1.18.1 / statsmodels 0.14.5 /
arch 7.2.0 / purgedcv 1.0.4 / rliable 1.2.0（REQUIREMENTS_LOCKED.txt）。
pydantic 2.14.4（FastAPI 拉入）已存在——pandera 的前置条件无冲突。

三判据现状：**结构性已达标**——真实运行记录（web_runs 目录+Runs 页）、失败态
展示（verdict chip/EXCEPTION 站/哈希 FAIL 红报/失败任务清屏）、可追溯证据链
（SHA-256 账目+复核包 zip+现场重算 diff+出生证）。缺口在**呈现成熟度**
（实验对比 UI / 数据质量文档 / 报告排版），不在存在性。

## 采纳（三件，均可随时摘）

### ① pandera 0.36.0（MIT，进锁定环境）
- 采纳理由：形式化数据契约 + 标准化质量报告工件；轻（新增 4 个传递依赖）。
- 兼容性证据：装入后 **250 tests 全绿**；numpy/pandas/scipy/statsmodels/pydantic pin 全部未动（pip check 仅存量遗留项）。
- 落地形态：`fin_audit/contracts.py` 双 schema（returns_long/1、contract_long/1，contract 含 (asset,bar) 唯一键）；手写行级可行动报错**原样保留**，pandera 是第二道（新增拦截：±inf）；`build_contract` 落 `data_quality_report.json`（schema 级声明+失败明细，进哈希账目白名单）；`/data-health` 读时校验随端点返回。
- 诚实边界：schema 校验只裁数据形态，不裁统计结论、不裁语义真实性。

### ② MLflow（Apache-2.0，可选依赖、懒加载、不进锁定文件）
- 采纳理由：成熟实验对比 UI 直接获得，不需要自写前端。
- 落地形态：`fin-audit mlflow-export --run <exec_dir>` 与 `fin-audit mlflow-ui`
  （默认 ./mlruns）；文件后端显式 opt-in（MLFLOW_ALLOW_FILE_STORE）——可移植
  目录证据模型是本项目的诚实选择；`MLFLOW_DISABLE_AGENT_HINT=1` 静音导入噪音。
- 纪律同 akshare：未安装时如实报错 rc=2，绝不静默降级。
- 门状态纪律：门状态只作 tags 记录，MLflow 层不可改写（mlflow_export.py 原有约定不变）。

### ③ Quarto（外部 CLI，零 Python 依赖）
- 采纳理由：Markdown → 带目录/交叉引用的 HTML/PDF；不进 pip、不进锁定环境。
- 落地形态：`fin_audit/render_quarto.py` 检测→调用→诚实降级；CLI 不在时返回
  None/退出码 2 并明说——内建 HTML 导出（/html-report）与 PDF 导出不受影响；
  绝不伪造 Quarto 产物。

## 缓议（有理由的拒绝，留观察口）

| 组件 | 缓议理由 | 重启条件 |
|---|---|---|
| SQLModel/Alembic/SQLite | run 目录+哈希账目**就是**证据模型（自包含、可 zip、可逐文件哈希）；DB 反而对抗它。"不再是内存字典"的批评对我们只有 Job 注册表成立（jobs 内存态，重启丢视图，产物不丢） | Job 丢失实际伤害用户时，只给 Job 注册表上 SQLite |
| DVC | 内容寻址 SHA-256 账目已覆盖"数据有版本、有 hash、可回滚"；DVC 的价值在大文件/多机同步 | 数据集到 GB 级或外部协作者需要 pull/push |
| Great Expectations | 重依赖（传递依赖量大）、锁冲突风险高；契约校验+pandera+data_health 已覆盖 | pandera 方案在真实使用中暴露不足 |
| Prefect/Dagster | 管线是线性五站+Job Center，引入编排器=多一个服务+DB，零审计增益 | 出现真实多阶段依赖调度需求 |
| shadcn/ui 全量替换 | antd 弹层僵尸实例已用原生 select 解决；全量重写=大重构零审计价值 | 仅新增页面可个别评估 |
| TanStack Table | Runs 密集网格够用 | 行数大到需要虚拟滚动 |
| DoWhy / EconML / pyfixest | 领域估计器属 D 门研究线（DID/CATE）；选型单自身亦裁定"不要接入，只调用" | D 门取证立项后按需引入，进额外 extras，不进核心锁定 |

## 反模式承诺

- 不用 Streamlit/Gradio 做正式前端（维持 React+Vite+TS+TanStack Query+ECharts）。
- 每进一个依赖先过"锁定环境兼容性证据"（全量测试绿 + 核心 pin 未动），再进
  pyproject/锁定文件；可选依赖一律懒加载+如实报错，不进锁定文件。
- 组件为三判据服务（真实记录/失败态/证据链），不为"看起来专业"服务。
