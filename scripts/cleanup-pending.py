#!/usr/bin/env python3
"""
待办项自检与清理脚本
功能：自动检查待办项是否已完成，清理已完成的任务
"""

import json
import os
from pathlib import Path

PENDING_FILE = Path(os.path.expanduser("~/.openclaw/workspace/memory/pending_evolution.json"))

def check_task_completion(task_name: str) -> bool:
    """检查任务是否已完成"""
    
    if task_name == "daily-reflection修复":
        script_path = Path(os.path.expanduser("~/SiliconLegion/scripts/daily-reflection.py"))
        if script_path.exists():
            with open(script_path, 'r') as f:
                content = f.read()
                if 'def main()' in content or 'if __name__ == "__main__"' in content:
                    return True
                    
    elif task_name == "EVOLUTION_REPORT创建":
        report_path = Path(os.path.expanduser("~/.openclaw/workspace/memory/EVOLUTION_REPORT.md"))
        if report_path.exists():
            return True
            
    elif task_name == "cron任务验证":
        cron_path = Path(os.path.expanduser("~/.openclaw/cron/jobs.json"))
        if cron_path.exists():
            with open(cron_path, 'r') as f:
                try:
                    data = json.load(f)
                    if data.get('jobs'):
                        return True
                except:
                    pass
    
    return False

def cleanup_completed_tasks():
    """清理已完成的待办项"""
    
    if not PENDING_FILE.exists():
        print("✅ 无待办项需要清理")
        return
    
    with open(PENDING_FILE, 'r') as f:
        pending = json.load(f)
    
    if not pending:
        print("✅ 待办项为空，无需清理")
        return
    
    completed = []
    remaining = {}
    
    for timestamp, task_json in pending.items():
        try:
            tasks = json.loads(task_json)
            
            if isinstance(tasks, dict):
                for task_name, description in tasks.items():
                    if check_task_completion(task_name):
                        completed.append(task_name)
                    else:
                        remaining[timestamp] = json.dumps({task_name: description}, ensure_ascii=False)
            else:
                task_name = description = tasks
                if check_task_completion(task_name):
                    completed.append(task_name)
                else:
                    remaining[timestamp] = task_json
                    
        except json.JSONDecodeError:
            remaining[timestamp] = task_json
    
    with open(PENDING_FILE, 'w') as f:
        json.dump(remaining, f, ensure_ascii=False, indent=2)
    
    if completed:
        print(f"✅ 已清理 {len(completed)} 个已完成任务: {', '.join(completed)}")
    else:
        print("✅ 无已完成任务需要清理")

if __name__ == "__main__":
    cleanup_completed_tasks()
