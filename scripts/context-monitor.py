#!/usr/bin/env python3
# ==========================================
# 上下文监控脚本 (智能入队模式)
# 路径: ~/SiliconLegion/scripts/context-monitor.py
# ==========================================
import os
import sys
import json
import subprocess
from datetime import datetime

# 添加 SiliconLegion 到路径
sys.path.insert(0, os.path.expanduser("~/SiliconLegion/src/infrastructure"))

from task_queue import JobQueue, Priority

LOG_DIR = os.path.expanduser("~/SiliconLegion/logs")
STATUS_LOG = os.path.expanduser("~/SiliconLegion/logs/context-monitor.log")
WARNING_THRESHOLD = 0.80  # 80% 告警阈值
ALERT_THRESHOLD = 0.60    # 60% 警告阈值

CLAWDBOT_PATH = "/opt/homebrew/bin/clawdbot"

def log(msg):
    with open(STATUS_LOG, "a") as f:
        f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")

def get_session_status():
    """获取当前会话状态"""
    try:
        result = subprocess.run(
            [CLAWDBOT_PATH, "sessions", "list", "--json"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            data = json.loads(result.stdout)
            sessions = data.get("sessions", [])
            if sessions:
                return sessions[0]
    except Exception as e:
        log(f"获取状态失败: {e}")
    return None

def main():
    """智能入队：危急立即告警，正常入队异步处理"""
    print(f"=== 📊 上下文监控任务 ({datetime.now().strftime('%H:%M:%S')}) ===")
    
    status = get_session_status()
    
    if not status:
        print("❌ 无法获取会话数据")
        return
    
    total = status.get("totalTokens", 0)
    limit = status.get("contextTokens", 200000)
    percent = total / limit if limit > 0 else 0
    
    timestamp = datetime.now().strftime("%H:%M")
    
    if percent >= WARNING_THRESHOLD:
        # 危急：立即告警
        alert_msg = f"🚨 [{timestamp}] 上下文危急: {percent*100:.1f}% ({total/1000:.1f}k/{limit/1000:.0f}k)"
        log(alert_msg)
        print(alert_msg)
        print("⚠️ 危急情况不入队，立即告警！")
        
    elif percent >= ALERT_THRESHOLD:
        # 警告：入队处理
        print(f"⚠️ [{timestamp}] 上下文警告: {percent*100:.1f}%")
        
        queue = JobQueue()
        queue.enqueue(
            task_type='context_monitor',
            payload={'percent': percent, 'total': total, 'limit': limit},
            priority=Priority.MEDIUM
        )
        print("✅ 监控任务已入队")
        
    else:
        # 正常：简要记录
        print(f"✅ [{timestamp}] 上下文正常: {percent*100:.1f}% ({total/1000:.1f}k/{limit/1000:.0f}k)")

if __name__ == "__main__":
    main()
