#!/usr/bin/env python3
# builder_greeting.py - 新对话问候与记忆加载
# 每次新对话开始时运行，确保 Moltbot 记住 Darwin

import os
import json
from datetime import datetime

WORKSPACE_DIR = os.path.expanduser("~/.openclaw/workspace")
MEMORY_DIR = os.path.join(WORKSPACE_DIR, "memory")
PENDING_EVOLUTION_PATH = os.path.expanduser("~/.openclaw/memory/pending_evolution.json")

def read_memory_files():
    """读取所有 memory 文件"""
    memories = {}
    if not os.path.exists(MEMORY_DIR):
        return memories
    
    for filename in os.listdir(MEMORY_DIR):
        if filename.endswith(".md"):
            filepath = os.path.join(MEMORY_DIR, filename)
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    memories[filename] = f.read()
            except:
                pass
    return memories

def check_pending_evolution():
    """检查待执行的进化建议"""
    if not os.path.exists(PENDING_EVOLUTION_PATH):
        return None
    
    try:
        with open(PENDING_EVOLUTION_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            if data.get("status") == "waiting_for_user_approval":
                return data
    except:
        pass
    return None

def generate_greeting():
    """生成新对话问候"""
    memories = read_memory_files()
    pending = check_pending_evolution()
    
    messages = []
    date = datetime.now().strftime("%Y-%m-%d")
    
    # 1. 问候 + 称呼
    messages.append(f"早上好，Darwin！")
    messages.append(f"📅 日期: {date}")
    messages.append("")
    
    # 2. 加载的偏好
    if memories:
        pref_files = [f for f in memories.keys() if f.endswith(".md")]
        messages.append(f"✅ 已加载 {len(pref_files)} 个 memory 文件:")
        for pf in pref_files:
            messages.append(f"   - {pf}")
        messages.append("")
    
    # 3. 进化待办（如果有）
    if pending:
        items = pending.get("items", [])
        messages.append(f"🚀 进化待办 ({len(items)} 条)")
        for idx, item in enumerate(items, 1):
            desc = item.get("description", "N/A")
            msg = f"   {idx}. {desc}"
            if len(msg) > 80:
                msg = msg[:77] + "..."
            messages.append(msg)
        messages.append("")
        messages.append("要我现在执行吗？(y/n)")
    else:
        messages.append("✅ 无待处理进化建议")
        messages.append("")
        messages.append("请指示，Darwin。我们从哪件事开始？")
    
    return "\n".join(messages)

if __name__ == "__main__":
    print(generate_greeting())
