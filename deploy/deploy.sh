#!/bin/bash
set -e

echo "=== 三文鱼智能投喂管理系统 — 生产部署脚本 ==="
echo ""

# 检查 .env.production
if [ ! -f .env.production ]; then
    echo "❌ 缺少 .env.production，请从 .env.production.example 复制并填写"
    exit 1
fi

# 加载环境变量
set -a
source .env.production
set +a

# 检查必需变量
if [ "${POSTGRES_PASSWORD:0:8}" = "请生成" ] || [ ${#POSTGRES_PASSWORD} -lt 16 ]; then
    echo "❌ POSTGRES_PASSWORD 未设置或太短，请在 .env.production 中设置"
    exit 1
fi

if [ "${JWT_SECRET:0:8}" = "请生成" ] || [ ${#JWT_SECRET} -lt 32 ]; then
    echo "❌ JWT_SECRET 未设置或太短，请在 .env.production 中设置"
    exit 1
fi

if [ "${INITIAL_ADMIN_PASSWORD:0:8}" = "请设置" ] || [ ${#INITIAL_ADMIN_PASSWORD} -lt 6 ]; then
    echo "❌ INITIAL_ADMIN_PASSWORD 未设置，请在 .env.production 中设置"
    exit 1
fi

echo "✅ 环境变量检查通过"
echo ""

# 停止旧容器（如果有）
echo "🛑 停止旧容器..."
docker compose -f docker-compose.prod.yml down --remove-orphans 2>/dev/null || true

# 构建并启动
echo "🔨 构建镜像..."
docker compose -f docker-compose.prod.yml build --pull

echo "🚀 启动服务..."
docker compose -f docker-compose.prod.yml up -d

# 等待健康
echo "⏳ 等待服务就绪..."
for i in $(seq 1 30); do
    if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
        echo "✅ 后端健康检查通过"
        break
    fi
    sleep 2
done

echo ""
echo "=== 🎉 部署完成 ==="
echo "访问地址：https://hre.asia"
echo "管理后台：https://hre.asia/login"
echo ""
echo "管理员账号：${INITIAL_ADMIN_USERNAME}"
echo "查看日志：docker compose -f docker-compose.prod.yml logs -f"