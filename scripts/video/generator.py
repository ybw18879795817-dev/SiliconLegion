"""
调用 LLM 生成脚本
"""
import os
import sys
import json
import re

# 添加 core 路径
sys.path.insert(0, os.path.expanduser("~/SiliconLegion/core"))
from llm_client import LLMClient, ModelTier

CONFIG_PATH = os.path.expanduser("~/SiliconLegion/config/script_workflow.json")
PROMPT_PATH = os.path.expanduser("~/SiliconLegion/prompts/darwin_script_master.md")

def load_config():
    with open(CONFIG_PATH, 'r') as f:
        return json.load(f)

def load_prompt_template():
    """加载提示词模板"""
    with open(PROMPT_PATH, 'r', encoding='utf-8') as f:
        return f.read()

def generate_script(user_content):
    """
    调用 MiniMax 生成脚本
    输入: 用户口述内容
    输出: 生成的脚本 Markdown
    """
    config = load_config()
    
    # 加载提示词模板
    prompt_template = load_prompt_template()
    
    # 调用 LLM - 内容放 user_prompt，模板放 system_prompt
    client = LLMClient()
    response = client.call_ai(
        user_prompt=user_content,  # 用户内容放这里
        system_prompt=prompt_template,  # 提示词模板放这里
        model_tier=ModelTier.WRITING
    )
    
    # 解析 Markdown 格式的响应
    script_content = extract_script_content(response)
    
    return script_content

def extract_script_content(response):
    """从 LLM 响应中提取脚本内容"""
    if not response:
        return None
    
    # 尝试找 ```json ... ``` 或直接返回
    json_match = re.search(r"```json\s*([\s\S]*?)\s*```", response)
    if json_match:
        try:
            json_data = json.loads(json_match.group(1))
            return json_data
        except:
            pass
    
    # 尝试找 ```markdown ... ```
    md_match = re.search(r"```markdown\s*([\s\S]*?)\s*```", response)
    if md_match:
        return md_match.group(1).strip()
    
    # 直接返回（假设本身就是 Markdown）
    return response.strip()

def generate_script_markdown(data):
    """
    将 JSON 数据转换为 Markdown 格式脚本
    """
    if isinstance(data, dict):
        # 已经是 JSON 结构
        title = data.get("主题", "未命名脚本")
        hook = data.get("黄金钩子", "")
        body = data.get("脚本正文", "")
        duration = data.get("视频时长", "")
        guidance = data.get("画面建议", "")
        
        markdown = f"""# {title}

**时长**: {duration}

---

## 🎯 黄金钩子
{hook}

---

## 📝 脚本正文
{body}

---

## 🎬 画面建议
{guidance}
"""
        return markdown
    elif isinstance(data, str):
        # 已经是 Markdown 字符串
        return data
    
    return str(data)

if __name__ == "__main__":
    # 测试
    test_content = "今天想拍一个关于退货率的视频，就是说如果退货率超过20%就要停掉付费投流。"
    result = generate_script(test_content)
    print(result[:500] if result else "生成失败")
