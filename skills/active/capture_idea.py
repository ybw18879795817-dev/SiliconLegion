#!/usr/bin/env python3
"""
想法捕获器
用法: python capture_idea.py "你的想法"
"""

import os
import json
import sys
import re

# 添加 core 路径
sys.path.insert(0, os.path.expanduser("~/SiliconLegion/core"))
from llm_client import LLMClient, ModelTier

# ================= 配置区域 =================
# 飞书配置（选题专用表格）
FEISHU_CONFIG_PATH = os.path.expanduser("~/SiliconLegion/config/capture_idea_feishu.json")

def load_feishu_config():
    """读取飞书配置"""
    with open(FEISHU_CONFIG_PATH, 'r') as f:
        return json.load(f)

# =============================================================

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

def refine_idea_with_llm(raw_input):
    """调用 AI 大脑进行思考和整理（使用 Claude Code 写作模型）"""
    # 读取中文提示词
    prompt_path = os.path.expanduser("~/.openclaw/prompts/idea_refiner.md")
    with open(prompt_path, "r", encoding='utf-8') as f:
        system_prompt = f.read()
    
    # 调用 Claude Code（写作任务用高质量模型）
    client = LLMClient(expensive_provider="claude")
    response = client.call_ai(
        user_prompt=raw_input,
        system_prompt=system_prompt,
        model_tier=ModelTier.EXPENSIVE
    )
    
    # 清洗数据，确保是 JSON 格式
    try:
        # 寻找 ```json 和 ``` 中间的内容
        json_match = re.search(r"```json\s*([\s\S]*?)\s*```", response)
        if json_match:
            content = json_match.group(1)
        else:
            content = response
        
        return json.loads(content)
    except Exception as e:
        print(f"❌ AI 输出格式有误: {response}")
        return None

def push_to_feishu(data):
    """把整理好的数据填入飞书表格"""
    config = load_feishu_config()
    token = get_feishu_token()
    
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{config['app_token']}/tables/{config['table_id']}/records"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=utf-8"
    }
    
    # 把 AI 的结果和飞书的列名对应起来
    fields = {
        "主题": data.get("主题"),
        "原始想法": data.get("原始想法"),
        "黄金钩子": data.get("黄金钩子"),
        "受众画像": data.get("受众画像"),
        "AI指导意见": data.get("AI指导意见"),
        "标签": data.get("标签"),
        "状态": "待编写"
    }
    
    payload = {"fields": fields}
    resp = requests.post(url, headers=headers, json=payload)
    
    if resp.status_code == 200 and resp.json().get("code") == 0:
        print(f"✅ 成功！选题已入库：【{data.get('主题')}】")
        print(f" 👉 钩子预览：{data.get('黄金钩子')}")
    else:
        print(f"❌ 飞书写入失败: {resp.text}")

# --- 主程序入口 ---
if __name__ == "__main__":
    import requests  # 确保在这个位置导入，避免上面提前用
    
    # 接收命令行输入的文字
    if len(sys.argv) > 1:
        raw_idea = sys.argv[1]
        print(f"🧠 正在用 Claude Code 分析你的想法: '{raw_idea}' ...")
        
        # 1. Claude Code 思考（写作专用）
        structured_data = refine_idea_with_llm(raw_idea)
        
        # 2. 如果思考成功，就写入飞书
        if structured_data:
            structured_data["原始想法"] = raw_idea
            push_to_feishu(structured_data)
    else:
        print("请在命令后面加上你的想法，例如：")
        print("  python capture_idea.py '我想聊聊AI在电商中的应用'")
