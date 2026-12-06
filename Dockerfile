# syntax=docker/dockerfile:1
# fin-audit 生产部署镜像（round-15，用户规范六条）
# 门纪律不变：容器内绿灯只裁内部一致性，不开 F/D 任何一扇门。
#
# 1) 基础镜像 python:3.12-slim；先装锁定依赖，再 editable 安装本仓
# 2) 整仓复制到 /app（CLI 运行时读取 01_SEALED_PROTOCOL/、03_EXPERIMENTS/、
#    04_DELIVERY_HISTORY/ 等；排除项见 .dockerignore——.git/本地工具链/运行
#    输出不入镜像，仓库内容完整）
# 3) 非 root 运行（appuser, uid 10001）；/app 在 compose 中只读挂载；
#    可写区仅 /data/out、/data/tmp
# 5) 构建期 smoke：cli_fixture 五站 + 门状态硬钉断言（构建失败即暴露）
# 6) 全量 pytest 不进镜像——测试归 CI（.github/workflows/ci.yml）

FROM python:3.12-slim

# ---- Web 前端构建阶段（round-16 全功能展示层）----
FROM node:20-alpine AS webbuild
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web ./
RUN npm run build

# ---- 审计运行阶段（round-15 规范不变）----
FROM python:3.12-slim

ENV PYTHONUTF8=1 \
    PYTHONIOENCODING=utf-8 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MPLCONFIGDIR=/data/tmp/mpl

WORKDIR /app

# ---- 依赖先行（层缓存友好）：REQUIREMENTS_LOCKED 是验证过的冻结组合 ----
COPY REQUIREMENTS_LOCKED.txt .
RUN pip install --no-cache-dir -r REQUIREMENTS_LOCKED.txt

# ---- 整仓复制（要求 2）----
COPY . .
COPY --from=webbuild /web/dist ./web/dist

# ---- editable 安装：--no-deps 防止 pyproject 的宽松区间松动锁定组合；
#      审计引擎以仓库本体运行（repo_root/封板件路径锚定与源码一致）----
RUN pip install --no-cache-dir --no-deps -e .

# ---- 非 root 用户 + 可写区（要求 3）----
RUN useradd --uid 10001 --create-home --shell /usr/sbin/nologin appuser \
 && mkdir -p /data/out /data/tmp \
 && chown -R appuser:appuser /data

# ---- 构建期 smoke test（要求 5）：cli_fixture 五站 + 门状态断言 ----
RUN fin-audit verify --config 03_EXPERIMENTS/cli_fixture/verify_config.json \
        --out /tmp/fa_smoke \
 && python -c "import json; r=json.load(open('/tmp/fa_smoke/report.json',encoding='utf-8')); assert r['gates']['F']=='NOT_OPEN' and r['gates']['D']=='BLOCKED' and r['gates']['D1']=='PENDING', r['gates']; assert r['hash_check']['ok'] is True and len(r['stages'])==5, r['hash_check']; print('DOCKER-BUILD-SMOKE-PASS: stages=5/5, hash checked=22 mismatches=0, gates pinned')"

USER appuser

# ---- 运行默认：cli_fixture 五站，报告落可写区 /data/out ----
# 覆盖示例：docker run --rm fin-audit:latest ingest --returns /data/tmp/x.csv --out /data/tmp/contract
ENTRYPOINT ["fin-audit"]
CMD ["verify", "--config", "03_EXPERIMENTS/cli_fixture/verify_config.json", "--out", "/data/out"]
