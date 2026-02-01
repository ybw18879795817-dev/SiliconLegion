#!/bin/bash
# GitHub 每日推荐脚本
# 定时: 每天 6:00

set -e

WEBHOOK_URL="https://open.feishu.cn/open-apis/bot/v2/hook/3350a63d-b230-4d8e-ba99-39dbb19d204f"

# 英文关键词（搜索准确）
KEYWORDS=("ai agent automation" "autonomous coding agent" "video automation ffmpeg" "social media automation bot")

LOG_FILE="$HOME/SiliconLegion/logs/daily-recommend.log"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> "$LOG_FILE"
}

# 翻译描述（简易版）
translate() {
    echo "$1" | python3 -c "
import sys
text = sys.stdin.read()[:80]
# 简单处理：不翻译，直接返回
print(text)
"
}

# 搜索 GitHub
search_github() {
    local query=$1
    local encoded=$(echo "$query" | sed 's/ /%20/g')
    curl -s "https://api.github.com/search/repositories?q=$encoded&sort=stars&order=desc&per_page=3" | \
        python3 -c "
import sys, json
data = json.load(sys.stdin)
for item in data.get('items', [])[:3]:
    name = item['full_name']
    desc = item.get('description', 'N/A')[:70].replace('\"', '\\\"').replace('\n', ' ')
    url = item['html_url']
    stars = item['stargazers_count']
    print(f\"NAME:{name}|DESC:{desc}|URL:{url}|STARS:{stars}\")
"
}

# 构建飞书卡片
build_card() {
    local date=$(date '+%Y-%m-%d')
    local i=0
    local elements='[]'

    # 标题
    elements='[{"tag": "div", "text": {"type": "markdown", "content": "**🔔 每日 GitHub 工具推荐 - '"$date"'**"}},'

    for kw in "${KEYWORDS[@]}"; do
        # 关键词标题
        elements+=',{"tag": "div", "text": {"type": "markdown", "content": "**【'"$kw"'】**"}},'

        results=$(search_github "$kw")
        if [ -n "$results" ]; then
            while IFS='|' read -r field val; do
                case $field in
                    NAME:) name="$val" ;;
                    DESC:) desc="$val" ;;
                    URL:) url="$val" ;;
                    STARS:) stars="$val" ;;
                esac

                # 当读到 STARS 时，说明一行完整了，生成一个卡片区块
                if [ "$field" = "STARS:" ]; then
                    # 仓库信息
                    elements+='{"tag": "div", "text": {"type": "markdown", "content": "🔹 **'"$name"'** ⭐'"$stars"'
📝 '"${desc}"'
"}},'

                    # 查看按钮
                    elements+='{"tag": "action", "actions": [{"tag": "url", "text": {"type": "text", "content": "🔗 查看详情"}, "url": "'"$url"'"}]},'
                fi
            done <<< "$results"
        fi
        elements+=',{"tag": "div", "text": {"type": "markdown", "content": "---"}}'
    done

    # 移除最后一个逗号并闭合
    elements=${elements%,}
    elements+=']'

    # 输出 JSON
    echo "{\"msg_type\": \"interactive\", \"card\": {\"config\": {\"wide_screen_mode\": true}, \"elements\": $elements}}"
}

# 发送
send() {
    local payload=$(build_card)
    curl -s -X POST "$WEBHOOK_URL" \
        -H "Content-Type: application/json" \
        -d "$payload"
}

log "开始执行..."
send
log "完成"
