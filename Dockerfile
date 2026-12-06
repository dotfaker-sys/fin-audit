# fin-audit 可复现环境（采纳工程 round-13 L2）
# 两命令复跑：docker build -t fin-audit . && docker run --rm fin-audit
# 门纪律不变：容器内的绿灯只裁内部一致性，不开 F/D 任何一扇门。
FROM python:3.12-slim

WORKDIR /app

# 全仓复制（pytest 需要封板件/契约/工件；.dockerignore 排除 .git 与运行输出）
COPY . .

RUN pip install --no-cache-dir -r REQUIREMENTS_LOCKED.txt \
    && pip install --no-cache-dir -e .

# 全量测试 + CLI 五站冒烟（门状态断言内嵌于 ci.yml 同款流程）
CMD ["bash", "-lc", "pytest -q && fin-audit verify --config 03_EXPERIMENTS/cli_fixture/verify_config.json --out /tmp/fa_out && echo DOCKER-SMOKE-PASS"]
