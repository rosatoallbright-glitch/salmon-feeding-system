#!/bin/bash
set -e

BACKUP_DIR="./backups"
RETENTION_DAYS=30
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
FILENAME="salmon_db_${TIMESTAMP}.sql.gz"

mkdir -p "$BACKUP_DIR"

echo "📦 备份数据库..."
docker compose -f docker-compose.prod.yml exec -T postgres \
    pg_dump -U "${POSTGRES_USER:-postgres}" -d "${POSTGRES_DB:-salmon_feeding}" \
    | gzip > "${BACKUP_DIR}/${FILENAME}"

echo "✅ 备份完成：${BACKUP_DIR}/${FILENAME}"

# 清理超过 30 天的备份
find "$BACKUP_DIR" -name "salmon_db_*.sql.gz" -mtime +$RETENTION_DAYS -delete
echo "🧹 已清理 ${RETENTION_DAYS} 天前的旧备份"