#!/bin/bash
# backup.sh — SQLite backup with integrity verification and remote sync
# Runs as aqnas user via cron (see backup-cron).
set -euo pipefail
umask 077

DB_PATH="/opt/aqnas/data/app.db"
BACKUP_DIR="/opt/aqnas/backups"
BACKUP_FILE="$BACKUP_DIR/app-$(date +%Y%m%d%H%M).db"
REMOTE="remote:aqnas-backups"
RETENTION_DAYS=7

# --------------------------------------------------------------------------
# 1. Ensure backup directory exists
# --------------------------------------------------------------------------
mkdir -p "$BACKUP_DIR"

# --------------------------------------------------------------------------
# 2. Check source database exists
# --------------------------------------------------------------------------
if [[ ! -f "$DB_PATH" ]]; then
    echo "Error: database not found at $DB_PATH"
    exit 1
fi

# --------------------------------------------------------------------------
# 3. Create backup using SQLite's .backup command (safe with WAL mode)
# --------------------------------------------------------------------------
echo "Backing up $DB_PATH to $BACKUP_FILE..."
sqlite3 "$DB_PATH" ".backup $BACKUP_FILE"

# --------------------------------------------------------------------------
# 4. Verify backup integrity
# --------------------------------------------------------------------------
echo "Verifying backup integrity..."
integrity_result=$(sqlite3 "$BACKUP_FILE" "PRAGMA integrity_check" 2>&1)

if ! echo "$integrity_result" | grep -q "ok"; then
    echo "Error: backup integrity check failed"
    echo "$integrity_result"
    rm -f "$BACKUP_FILE"
    exit 1
fi

echo "Integrity check passed."

# --------------------------------------------------------------------------
# 5. Sync recent backups to remote storage
# --------------------------------------------------------------------------
echo "Syncing backups to remote storage..."
if command -v rclone &> /dev/null; then
    rclone copy "$BACKUP_DIR" "$REMOTE" --max-age 48h
    echo "Remote sync complete."
else
    echo "Warning: rclone not installed, skipping remote sync."
fi

# --------------------------------------------------------------------------
# 6. Clean up local backups older than retention period
# --------------------------------------------------------------------------
echo "Cleaning local backups older than ${RETENTION_DAYS} days..."
deleted=$(find "$BACKUP_DIR" -name "app-*.db" -mtime +${RETENTION_DAYS} -delete -print | wc -l)
echo "Deleted $deleted old backup(s)."

echo "Backup complete: $BACKUP_FILE"
