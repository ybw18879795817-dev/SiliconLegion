import os
import json
import datetime

# === 配置路径 ===
MEMORY_DIR = os.path.expanduser("~/.openclaw/workspace/memory/")
FILES = {
    "preferences": os.path.join(MEMORY_DIR, "user_preferences.md"),
    "mistakes": os.path.join(MEMORY_DIR, "mistakes.md"),
    "pending": os.path.join(MEMORY_DIR, "pending_evolution.json"),
    "context": os.path.join(MEMORY_DIR, "important_context.md")
}

# === 初始化目录 ===
if not os.path.exists(MEMORY_DIR):
    os.makedirs(MEMORY_DIR)
    print(f"[Init] 创建记忆目录: {MEMORY_DIR}")

# === 功能 1: 开机加载 (Greeting) ===
def load_memory():
    print("正在加载核心记忆...")
    memory_content = ""
    for name, path in FILES.items():
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
                memory_content += f" === {name.upper()} === {content}\n"
        else:
            # 如果文件不存在，创建空文件
            with open(path, "w", encoding="utf-8") as f:
                if name == "pending":
                    f.write("{}")
                else:
                    f.write("")
    return f"记忆加载完成。当前已知信息：\n{memory_content}"

# === 功能 2: 自动扫描与保存 (Auto Save) ===
# 注意：这通常需要配合 LLM 的能力来提取信息，这里提供写入接口
def append_memory(category, content):
    """
    category: 'preferences', 'mistakes', 'pending', 'context'
    """
    file_path = FILES.get(category)
    if not file_path:
        return "错误：未知的记忆分类"
    
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    if category == "pending":
        # JSON 特殊处理
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except:
            data = {}
        
        # 简单追加逻辑，实际可由 Agent 优化
        data[timestamp] = content
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            
    else:
        # Markdown 追加
        with open(file_path, "a", encoding="utf-8") as f:
            f.write(f" - [{timestamp}] {content}\n")
    
    return f"✅ 已归档到 {category}"

if __name__ == "__main__":
    # 默认行为：打印当前记忆，供 Agent 读取
    print(load_memory())
