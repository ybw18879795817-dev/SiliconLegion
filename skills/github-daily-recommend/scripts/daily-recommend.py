#!/usr/bin/env python3
# GitHub 每日推荐脚本（AI 翻译版）
# 定时: 每天 6:00
# 架构: 配置分离，模块化设计

import json
import os
import sys
from datetime import datetime
import requests

# 添加 core 路径
sys.path.insert(0, os.path.expanduser("~/SiliconLegion/core"))
from llm_client import LLMClient, ModelTier

# 路径配置（整洁架构）
CONFIG_DIR = os.path.expanduser("~/SiliconLegion/config")
PROMPT_DIR = os.path.expanduser("~/SiliconLegion/prompts")
LOG_FILE = os.path.expanduser("~/SiliconLegion/logs/daily-recommend.log")

def log(msg):
    with open(LOG_FILE, "a") as f:
        f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")

def load_config():
    """从配置文件加载设置"""
    config_path = os.path.join(CONFIG_DIR, "daily-recommend.json")
    with open(config_path, "r") as f:
        return json.load(f)

def load_prompt():
    """从提示词文件加载翻译指令"""
    prompt_path = os.path.join(PROMPT_DIR, "daily-recommend.md")
    with open(prompt_path, "r") as f:
        return f.read()

def translate_description(desc: str) -> str:
    """用 AI 翻译描述为中文"""
    try:
        client = LLMClient()
        system_prompt = load_prompt()
        user_prompt = f"翻译以下 GitHub 仓库描述为中文（简洁专业，80字符内）：\n\n{desc}"
        
        result = client.call_ai(
            user_prompt=user_prompt,
            system_prompt=system_prompt,
            model_tier=ModelTier.CHEAP
        )
        return result.strip()
    except Exception as e:
        log(f"翻译失败: {e}")
        return desc  # 失败返回原文

def search_github(query, max_desc=50):
    """搜索 GitHub"""
    config = load_config()
    encoded = query.replace(" ", "%20")
    url = f"https://api.github.com/search/repositories?q={encoded}&sort=stars&order=desc&per_page={config['search']['per_keyword']}"
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        items = []
        for item in data.get("items", []):
            # 翻译描述
            original_desc = item.get("description", "N/A")[:max_desc].replace("\n", " ")
            translated_desc = translate_description(original_desc)
            
            items.append({
                "name": item["full_name"],
                "desc": translated_desc,
                "url": item["html_url"],
                "stars": item["stargazers_count"]
            })
        return items
    except Exception as e:
        log(f"搜索失败: {e}")
        return []

def build_message():
    """构建消息"""
    config = load_config()
    date = datetime.now().strftime("%Y-%m-%d")
    lines = [f"【{date}】每日 GitHub 工具推荐", ""]
    
    for kw in config["keywords"]:
        lines.append(f"--- {kw} ---")
        items = search_github(kw, config["search"]["max_desc_length"])
        for item in items:
            lines.append(f"• {item['name']} ⭐{item['stars']}")
            lines.append(f"  {item['desc']}")
            lines.append(f"  链接: {item['url']}")
            lines.append("")
        lines.append("")
    
    return "\n".join(lines)

def send():
    """发送飞书消息"""
    config = load_config()
    text = build_message()
    payload = {"msg_type": "text", "content": json.dumps({"text": text})}
    resp = requests.post(config["feishu"]["webhook_url"], json=payload)
    log(f"发送结果: {resp.status_code} - {resp.text}")
    return resp.json()

if __name__ == "__main__":
    log("开始执行...")
    result = send()
    log(f"完成: {result}")
