#!/bin/bash
# Claude 自动同步脚本
# 位置: ~/SiliconLegion/scripts/claude_sync.sh
# 用途: 每次 Claude 完成文件修改后，自动同步到 GitHub

set -e

# 参数
FILE_PATH="$1"
COMMIT_MSG="$2"

if [ -z "$FILE_PATH" ]; then
    echo "用法: ./claude_sync.sh <文件路径> [commit消息]"
    exit 1
fi

# 判断文件属于哪个仓库
if [[ "$FILE_PATH" == ~/.openclaw/workspace/* ]] || [[ "$FILE_PATH" == /Users/*/\.openclaw/workspace/* ]]; then
    REPO_DIR="$HOME/.openclaw/workspace"
    REPO_NAME="Darwin-"
elif [[ "$FILE_PATH" == ~/SiliconLegion/* ]] || [[ "$FILE_PATH" == /Users/*/SiliconLegion/* ]]; then
    REPO_DIR="$HOME/SiliconLegion"
    REPO_NAME="SiliconLegion"
else
    echo "⚠️  文件不在 Git 仓库中: $FILE_PATH"
    exit 1
fi

# 提取相对路径
REL_PATH="${FILE_PATH#$REPO_DIR/}"

# 默认 commit 消息
if [ -z "$COMMIT_MSG" ]; then
    COMMIT_MSG="Update $REL_PATH"
fi

echo "📦 同步到 GitHub: $REPO_NAME/$REL_PATH"

cd "$REPO_DIR"

# 检查文件是否存在
if [ ! -e "$FILE_PATH" ]; then
    echo "⚠️  文件不存在: $FILE_PATH"
    exit 1
fi

# 添加文件
git add "$REL_PATH"

# 检查是否有变更
if git diff --cached --quiet; then
    echo "✅ 没有变更，跳过 commit"
    exit 0
fi

# Commit
git commit -m "$COMMIT_MSG

Co-Authored-By: Claude (Darwin's Architect) <noreply@anthropic.com>"

# Push
git push origin main

COMMIT_HASH=$(git rev-parse --short HEAD)
echo "✅ 已同步到 GitHub: $COMMIT_HASH"
