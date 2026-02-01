#!/usr/bin/env python3
# ==========================================
# 每日自检脚本 (入队模式)
# 路径: ~/SiliconLegion/scripts/daily-self-check.py
# 原逻辑已移至 worker.py 处理
# ==========================================
import os
import sys

# 添加 SiliconLegion 到路径
sys.path.insert(0, os.path.expanduser("~/SiliconLegion/src/infrastructure"))

from task_queue import JobQueue, Priority

def main():
    """将任务加入队列后立即退出"""
    print(f"=== 🛡️ 每日自检任务入队 ({__import__('datetime').datetime.now()}) ===")
    
    # 入队（低优先级）
    queue = JobQueue()
    queue.enqueue(
        task_type='daily_self_check',
        payload={'timestamp': str(__import__('datetime').datetime.now())},
        priority=Priority.LOW
    )
    
    print("✅ 复盘任务已加入队列，即刻退出。")
    print("   实际执行由后台 worker.py 处理")

if __name__ == "__main__":
    main()
