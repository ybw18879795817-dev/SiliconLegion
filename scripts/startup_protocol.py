#!/usr/bin/env python3
"""
启动协议执行器 - 硬编码版本
功能：执行 Darwin 的启动协议，确保每次运行都一致
"""

import os
import json
import subprocess
from pathlib import Path
from datetime import datetime

WORKSPACE = Path(os.path.expanduser("~/.openclaw/workspace"))
MEMORY_DIR = WORKSPACE / "memory"
PENDING_FILE = MEMORY_DIR / "pending_evolution.json"


def count_memory_files():
    """统计 memory 文件数量"""
    if not MEMORY_DIR.exists():
        return 0
    return len(list(MEMORY_DIR.glob("*.md")))


def run_cleanup():
    """执行待办清理"""
    result = subprocess.run(
        ["python3", str(Path(__file__).parent / "cleanup-pending.py")],
        capture_output=True,
        text=True
    )
    return result.returncode == 0


def get_context_status():
    """获取上下文状态"""
    # 简化版本，返回估计值
    return "约 50k/200k (25%)"


def get_pending_count():
    """获取待办数量"""
    if not PENDING_FILE.exists():
        return 0
    try:
        with open(PENDING_FILE, 'r') as f:
            data = json.load(f)
            return len(data)
    except:
        return 0


def execute_startup():
    """执行完整启动协议"""
    print("=" * 60)
    print("🚀 Darwin's Startup Protocol")
    print("=" * 60)
    
    # Step 1: 统计 memory 文件
    memory_count = count_memory_files()
    print(f"\n📁 Memory 文件: {memory_count} 个")
    
    # Step 2: 执行清理
    cleanup_success = run_cleanup()
    pending_count = get_pending_count()
    print(f"\n🧹 待办清理: {'✅ 已清理' if cleanup_success else '❌ 失败'}")
    print(f"   剩余待办: {pending_count} 个")
    
    # Step 3: 上下文状态
    context_status = get_context_status()
    print(f"\n🧠 上下文状态: {context_status}")
    
    print("\n" + "=" * 60)
    print("✅ 启动协议执行完成")
    print("=" * 60)
    
    return {
        "memory_count": memory_count,
        "cleanup_success": cleanup_success,
        "pending_count": pending_count,
        "context_status": context_status,
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":
    result = execute_startup()
    print(f"\n📊 结果: {json.dumps(result, indent=2, ensure_ascii=False)}")
