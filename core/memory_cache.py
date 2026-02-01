# memory_cache.py - 记忆缓存层
# 优化：首次加载后缓存，后续对话直接用内存中的数据

import os
import json
import time
import hashlib

CACHE_DIR = os.path.expanduser("~/.openclaw/workspace/memory/.cache/")
CACHE_TTL = 3600  # 缓存 1 小时

# 关键文件（只缓存这些）
KEY_FILES = [
    "user_preferences.md",
    "pending_evolution.json"
]

def get_cache_path(filename):
    return os.path.join(CACHE_DIR, f"{filename}.json")

def is_cache_valid(cache_path):
    if not os.path.exists(cache_path):
        return False
    # 检查 TTL
    mtime = os.path.getmtime(cache_path)
    if time.time() - mtime > CACHE_TTL:
        return False
    return True

def get_cached(filename, original_path):
    """获取缓存，若无效则回退到原始文件"""
    cache_path = get_cache_path(filename)
    
    if is_cache_valid(cache_path):
        with open(cache_path, 'r') as f:
            return json.load(f)
    
    # 缓存无效，读取原始文件
    if os.path.exists(original_path):
        with open(original_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 更新缓存
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(cache_path, 'w') as f:
            json.dump({
                "content": content,
                "mtime": time.time()
            }, f)
        
        return content
    
    return None

def invalidate_cache(filename):
    """主动失效缓存"""
    cache_path = get_cache_path(filename)
    if os.path.exists(cache_path):
        os.remove(cache_path)

# 快速获取 preferences（缓存版）
def get_preferences():
    path = os.path.expanduser("~/.openclaw/workspace/memory/user_preferences.md")
    return get_cached("user_preferences", path)

# 快速获取 pending（缓存版）
def get_pending():
    path = os.path.expanduser("~/.openclaw/workspace/memory/pending_evolution.json")
    data = get_cached("pending_evolution", path)
    if data:
        try:
            return json.loads(data) if isinstance(data, str) else data
        except:
            return data
    return None

if __name__ == "__main__":
    # 测试
    print("=== Memory Cache Test ===")
    print(f"Preferences: {len(get_preferences() or '')} chars")
    print(f"Pending: {get_pending()}")
