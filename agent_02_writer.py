"""
Agent 02: 编剧主程序
扫描飞书表格 -> 生成短视频脚本 -> 创建云文档 -> 回填状态
"""
import json
import sys
from pathlib import Path

# 添加当前目录到 path
sys.path.insert(0, str(Path(__file__).parent))

from feishu_client import FeishuClient

# 配置
CONFIG_PATH = "~/SiliconLegion/config/feishu_config.json"

# LLM 配置（可以从环境变量读取）
LLM_API_URL = "https://api.openai.com/v1/chat/completions"
LLM_MODEL = "gpt-4"
LLM_API_KEY = ""  # 从环境变量 OPENAI_API_KEY 读取

def call_llm(prompt):
    """调用 LLM 生成内容"""
    import os
    api_key = os.environ.get("OPENAI_API_KEY") or LLM_API_KEY
    
    if not api_key:
        # 测试模式：返回模拟脚本
        return f"""【测试脚本】演示视频

开场白：
Hello大家好，今天要分享一个超实用的小技巧！

正文：
这个技巧可以帮助你快速提升工作效率。
只需要三步：
1. 打开飞书
2. 创建任务
3. 自动化执行

结尾：
好了，这就是今天的分享，有问题评论区见！"""
    
    import requests
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": LLM_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "你是一个短视频脚本专家，擅长写抖音/小红书风格的脚本。脚本要口语化、有节奏感、有开场钩子。"
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.7
    }
    
    resp = requests.post(LLM_API_URL, json=data, headers=headers)
    result = resp.json()
    
    if result.get("choices"):
        return result["choices"][0]["message"]["content"]
    else:
        raise Exception(f"LLM 调用失败: {result}")


def generate_script(task_fields):
    """根据任务字段生成脚本"""
    # 提取任务信息（使用正确的字段名）
    topic = task_fields.get("选题标题", "未知主题")
    style = task_fields.get("栏目分类", "科普")
    duration = task_fields.get("时长", "1分钟")
    notes = task_fields.get("情报摘要", "")  # 用情报摘要代替备注
    attachment = task_fields.get("老板口述", [])  # 检查是否有老板口述附件
    
    prompt = f"""请为一个短视频生成脚本：
- 主题：{topic}
- 风格：{style}
- 时长：{duration}
- 备注：{notes}

要求：
1. 脚本分为【开场白】、【正文】、【结尾】三部分
2. 语言口语化，适合口播
3. 有互动钩子（提问、悬念等）
4. 直接输出脚本内容，不需要额外解释

开始写脚本："""
    
    return call_llm(prompt)


def process_task(client, task):
    """处理单个任务"""
    task_id = task["id"]
    fields = task["fields"]
    
    print(f"\n📝 处理任务: {task_id}")
    print(f"   主题: {fields.get('选题标题', '未知')}")
    
    # 1. 生成脚本
    print("   🧠 调用 LLM 生成脚本...")
    script_content = generate_script(fields)
    print(f"   ✍️ 脚本长度: {len(script_content)} 字符")
    
    # 2. 创建云文档
    doc_title = f"脚本 - {fields.get('选题标题', '未知主题')}"
    print(f"   📄 创建云文档: {doc_title}")
    
    doc_url = client.create_cloud_doc(doc_title, script_content)
    print(f"   ✅ 文档创建成功: {doc_url}")
    
    # 3. 更新状态
    print("   🔄 更新任务状态...")
    client.update_task_status(task_id, doc_url, new_status="👮 待审核")
    print("   ✅ 任务完成")
    
    return True


def main():
    """主程序入口"""
    print("=" * 50)
    print("🤖 Agent 02 编剧开始工作")
    print("=" * 50)
    
    # 初始化飞书客户端
    client = FeishuClient(CONFIG_PATH)
    
    # 扫描待写稿任务
    print("\n🔍 扫描飞书表格...")
    tasks = client.get_pending_tasks()
    
    if not tasks:
        print("✅ 没有待写稿的任务")
        return
    
    print(f"📋 发现 {len(tasks)} 个待写稿任务")
    
    # 逐个处理
    success_count = 0
    for task in tasks:
        try:
            if process_task(client, task):
                success_count += 1
        except Exception as e:
            print(f"   ❌ 处理失败: {e}")
    
    print("\n" + "=" * 50)
    print(f"🎉 完成！成功处理 {success_count}/{len(tasks)} 个任务")
    print("=" * 50)


if __name__ == "__main__":
    main()
