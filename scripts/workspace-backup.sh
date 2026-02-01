#!/bin/bash
# Workspace 自动备份脚本
# 位置: ~/SiliconLegion/scripts/workspace-backup.sh

set -e

WORKSPACE_DIR="$HOME/.openclaw/workspace"
TIMESTAMP=$(date +"%Y-%m-%d %H:%M:%S")

echo "[$TIMESTAMP] 开始备份 workspace..."

cd "$WORKSPACE_DIR"

# 检查是否有变更
if git diff --quiet && git diff --cached --quiet; then
    echo "✅ 没有变更，跳过 commit"
    exit 0
fi

# 添加所有变更
git add .

# commit（带时间戳）
git commit -m "Workspace backup: $(date +"%Y-%m-%d %H:%M")"

# push 到远程
git push origin main

echo "✅ 备份完成: $(git rev-parse --short HEAD)"
