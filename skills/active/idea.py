#!/usr/bin/env python3
"""
想法捕获器 - 简化交互版
用法: python idea.py "你的想法"
"""

import os
import sys
import re

# 添加 core 路径
sys.path.insert(0, os.path.expanduser("~/SiliconLegion/core"))
from llm_client import LLMClient, ModelTier
import requests
import json


# ================= 配置区域 =================
FEISHU_CONFIG_PATH = os.path.expanduser("~/SiliconLegion/config/capture_idea_feishu.json")
IDEA_PROMPT_PATH = os.path.expanduser("~/.openclaw/workspace/prompts/idea_refiner.md")

# =============================================================

def load_feishu_config():
    """读取飞书配置"""
    with open(FEISHU_CONFIG_PATH, 'r') as f:
        return json.load(f)

def get_feishu_token():
    """获取飞书的访问凭证 (Token)"""
    config = load_feishu_config()
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    headers = {"Content-Type": "application/json; charset=utf-8"}
    payload = {
        "app_id": config["app_id"],
        "app_secret": config["app_secret"]
    }
    resp = requests.post(url, headers=headers, json=payload)
    return resp.json().get("tenant_access_token")

def is_idea_command(text):
    """识别是否是写脚本的意图"""
    keywords = ["写个", "写一", "脚本", "本子", "稿子", "拍个", "做个视频", "想拍"]
    return any(kw in text for kw in keywords)

def refine_idea(raw_input):
    """调用 Claude Code 提炼想法"""
    with open(IDEA_PROMPT_PATH, "r", encoding='utf-8') as f:
        system_prompt = f.read()
    
    client = LLMClient()
    response = client.call_ai(
        user_prompt=raw_input,
        system_prompt=system_prompt,
        model_tier=ModelTier.WRITING
    )
    
    # 增强的 JSON 解析（容错）
    try:
        # 1. 尝试找 ```json ... ```
        json_match = re.search(r"```json\s*([\s\S]*?)\s*```", response)
        if json_match:
            content = json_match.group(1)
            return json.loads(content)
        
        # 2. 尝试直接解析整个响应（如果它就是纯 JSON）
        # 去掉前后空白
        cleaned = response.strip()
        # 去掉 ``` 单独出现的情况
        cleaned = re.sub(r"^```[a-z]*\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        return json.loads(cleaned)
        
    except json.JSONDecodeError as e:
        print("DEBUG: JSON 解析失败")
        print("原始响应:")
        print(response[:500])
        return None

def push_to_feishu(data):
    """写入飞书"""
    config = load_feishu_config()
    token = get_feishu_token()
    
    url = "https://open.feishu.cn/open-apis/bitable/v1/apps/{}/tables/{}/records".format(
        config["app_token"], config["table_id"]
    )
    headers = {
        "Authorization": "Bearer {}".format(token),
        "Content-Type": "application/json; charset=utf-8"
    }
    
    fields = {
        "主题": data.get("主题"),
        "原始想法": data.get("原始想法"),
        "用户意图分析": data.get("用户意图分析"),
        "黄金钩子": data.get("黄金钩子"),
        "受众画像": data.get("受众画像"),
        "AI指导意见": data.get("AI指导意见"),
        "标签": data.get("标签"),
        "状态": "待编写"
    }
    
    resp = requests.post(url, headers=headers, json={"fields": fields})
    
    if resp.status_code == 200 and resp.json().get("code") == 0:
        return True, data.get("主题"), data.get("黄金钩子")
    return False, None, None

def main():
    """主入口"""
    if len(sys.argv) > 1:
        raw_idea = " ".join(sys.argv[1:])
        print("🧠 收到: '{}'".format(raw_idea))
    else:
        print("----- 想法捕获器 -----")
        print('输入 q 退出')
        raw_idea = input("你想拍什么？> ")
        if raw_idea.lower() == "q":
            return
    
    if not is_idea_command(raw_idea):
        print("提示：说「写个xx」或「拍个xx」会触发自动整理")
        confirm = input("是否继续？(y/n) > ")
        if confirm.lower() != "y":
            return
    
    print("\nClaude Code 正在提炼选题...")
    data = refine_idea(raw_idea)
    
    if data:
        data["原始想法"] = raw_idea
        success, topic, hook = push_to_feishu(data)
        if success:
            print("\n✅ 选题已入库！")
            print("主题: {}".format(topic))
            print("意图: {}".format(data.get("用户意图分析", "")[:50]))
            print("钩子: {}".format(hook))
        else:
            print("\n❌ 写入飞书失败")
    else:
        print("\n❌ AI 处理失败")

if __name__ == "__main__":
    main()
