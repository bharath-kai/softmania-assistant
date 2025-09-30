#!/bin/bash

# SoftMania Assistant Restore Script

set -e

if [ $# -eq 0 ]; then
    echo "Usage: $0 <backup_file>"
    echo "Available backups:"
    ls -la backups/softmania_backup_*.tar.gz 2>/dev/null || echo "No backups found"
    exit 1
fi

BACKUP_FILE=$1

if [ ! -f "$BACKUP_FILE" ]; then
    echo "❌ Backup file not found: $BACKUP_FILE"
    exit 1
fi

echo "🔄 Restoring from backup: $BACKUP_FILE"

# Stop services
echo "⏹️  Stopping services..."
docker-compose down

# Extract backup
echo "📦 Extracting backup..."
tar xzf $BACKUP_FILE

# Restore data volume
if [ -f "data_*.tar.gz" ]; then
    echo "💾 Restoring data..."
    docker run --rm -v softmania-assistant_assistant_data:/data -v $(pwd):/backup alpine sh -c "cd /data && tar xzf /backup/data_*.tar.gz"
    rm -f data_*.tar.gz
fi

# Start services
echo "🚀 Starting services..."
docker-compose up -d

echo "✅ Restore completed successfully!"
