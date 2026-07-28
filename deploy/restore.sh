#!/bin/bash
set -e

if [ -z "$1" ]; then
    echo "用法：$0 backups/salmon_db_YYYYMMDD_HHMMSS.sql.gz"
    echo ""
    ls -1 backups/*.sql.gz 2>/dev/null || echo "（无备份文件）"
    exit 1
fi

echo "⚠️  即将从备份 $1 恢复数据库，这将覆盖当前数据！"
read -p "确认恢复？(yes/no) " confirm
if [ "$confirm" != "yes" ]; then
    echo "已取消"
    exit 0
fi

echo "🔄 恢复中..."
gunzip -c "$1" | docker compose -f docker-compose.prod.yml exec -T postgres \
    psql -U "${POSTGRES_USER:-postgres}" -d "${POSTGRES_DB:-salmon_feeding}"

echo "✅ 恢复完成"