#!/bin/bash
# 加密备份脚本 - 备份 ~/.openclaw 到加密的 GitHub 私人仓库
# 位置: ~/SiliconLegion/scripts/encrypted-backup.sh

set -e

OPENCLAW_DIR="$HOME/.openclaw"
BACKUP_DIR="$HOME/.openclaw-backup-temp"
KEY_FILE="$HOME/SiliconLegion/keys/backup-public-key.txt"
REPO_DIR="$HOME/.openclaw-backup-repo"
REMOTE="git@github.com:ybw18879795817-dev/Darwin-.git"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
ARCHIVE_NAME="openclaw_$TIMESTAMP.tar.gz.age"

echo "[$(date '+%Y-%m-%d %H:%M:%S')] 开始加密备份..."

# 检查密钥
if [ ! -f "$KEY_FILE" ]; then
    echo "❌ 错误: 找不到公钥文件 $KEY_FILE"
    exit 1
fi

RECIPIENT=$(cat "$KEY_FILE" | tr -d '\n')

# 清理并创建临时目录
rm -rf "$BACKUP_DIR"
mkdir -p "$BACKUP_DIR"

# 排除不需要备份的文件
tar -czf "$BACKUP_DIR/openclaw.tar.gz" \
    --exclude='.git' \
    --exclude='node_modules' \
    -C "$HOME" .openclaw

# 用 age 加密
age -r "$RECIPIENT" -o "$BACKUP_DIR/$ARCHIVE_NAME" "$BACKUP_DIR/openclaw.tar.gz"

# 初始化或更新备份仓库
if [ ! -d "$REPO_DIR/.git" ]; then
    git clone "$REMOTE" "$REPO_DIR" 2>/dev/null || git init "$REPO_DIR"
fi

cd "$REPO_DIR"
cp "$BACKUP_DIR/$ARCHIVE_NAME" .
git add .
git commit -m "Encrypted backup: $TIMESTAMP" 2>/dev/null || echo "没有新变更"
git push origin main

# 清理临时文件
rm -rf "$BACKUP_DIR"

echo "✅ 加密备份完成: $ARCHIVE_NAME"
