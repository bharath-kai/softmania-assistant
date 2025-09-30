#!/bin/bash

# SoftMania Assistant Backup Script

set -e

BACKUP_DIR="backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/softmania_backup_${TIMESTAMP}.tar.gz"

echo "💾 Creating backup..."

# Create backup directory
mkdir -p $BACKUP_DIR

# Create backup
docker-compose exec -T backend sqlite3 /app/data/assistant.db ".backup /app/data/backup_${TIMESTAMP}.db"

# Copy data volume
docker run --rm -v softmania-assistant_assistant_data:/data -v $(pwd)/$BACKUP_DIR:/backup alpine tar czf /backup/data_${TIMESTAMP}.tar.gz -C /data .

# Backup configuration
tar czf ${BACKUP_FILE} \
    docker-compose.yml \
    .env \
    nginx/ \
    ${BACKUP_DIR}/data_${TIMESTAMP}.tar.gz

# Cleanup temporary files
rm -f ${BACKUP_DIR}/data_${TIMESTAMP}.tar.gz

echo "✅ Backup created: ${BACKUP_FILE}"
echo "📁 Backup size: $(du -h ${BACKUP_FILE} | cut -f1)"

# Keep only last 7 backups
find $BACKUP_DIR -name "softmania_backup_*.tar.gz" -type f -mtime +7 -delete
echo "🧹 Old backups cleaned up (kept last 7)"
