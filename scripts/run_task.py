#!/usr/bin/env python3
"""
硬编码任务 Wrapper
功能：每次执行任务前，先执行启动协议（零偏移）
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path
from datetime import datetime

SCRIPTS_DIR = Path(__file__).parent


def run_startup():
    """执行启动协议（硬编码，不依赖任何记忆）"""
    result = subprocess.run(
        ["python3", str(SCRIPTS_DIR / "startup_protocol.py")],
        capture_output=True,
        text=True
    )
    return result.returncode == 0


TASKS = {
    "startup": {
        "script": "startup_protocol.py",
        "log": "~/SiliconLegion/logs/startup.log",
        "desc": "启动协议"
    },
    "memory": {
        "script": "core/memory_manager.py",
        "args": ["append_memory"],
        "log": "~/SiliconLegion/logs/memory-append.log",
        "desc": "记忆存档"
    },
    "reflection": {
        "script": "scripts/daily-reflection.py",
        "log": "~/SiliconLegion/logs/daily-reflection.log",
        "desc": "每日复盘"
    },
    "self-check": {
        "script": "scripts/daily-self-check.py",
        "log": "~/SiliconLegion/logs/daily-self-check.log",
        "desc": "每日自检"
    },
    "context-monitor": {
        "script": "scripts/context-monitor.py",
        "log": "~/SiliconLegion/logs/context-monitor.log",
        "desc": "上下文监控"
    },
    "cleanup-pending": {
        "script": "scripts/cleanup-pending.py",
        "log": "~/SiliconLegion/logs/cleanup-pending.log",
        "desc": "待办清理"
    }
}


def main():
    parser = argparse.ArgumentParser(
        description="Darwin's Hardcoded Task Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"可用任务: {', '.join(TASKS.keys())}"
    )
    parser.add_argument("task", choices=TASKS.keys(), help="要执行的任务")
    parser.add_argument("--no-startup", action="store_true",
                        help="跳过启动协议（不推荐）")
    
    args = parser.parse_args()
    task_info = TASKS[args.task]
    
    print("=" * 60)
    print(f"🚀 硬编码任务执行: {task_info['desc']}")
    print(f"⏰ 时间: {datetime.now().isoformat()}")
    print("=" * 60)
    
    # Step 1: 强制执行启动协议（硬编码）
    if not args.no_startup:
        print("\n[1/2] 执行启动协议...")
        startup_ok = run_startup()
        if startup_ok:
            print("✅ 启动协议执行成功")
        else:
            print("⚠️ 启动协议有警告，继续执行...")
    
    # Step 2: 执行具体任务
    print(f"\n[2/2] 执行任务: {task_info['desc']}...")
    
    cmd = ["python3"]
    if "script" in task_info:
        if task_info["script"].startswith("scripts/"):
            cmd.append(str(SCRIPTS_DIR / task_info["script"]))
        elif task_info["script"].startswith("core/"):
            cmd.append(str(SCRIPTS_DIR / ".." / task_info["script"]))
        else:
            cmd.append(str(SCRIPTS_DIR / task_info["script"]))
    
    if "args" in task_info:
        cmd.extend(task_info["args"])
    
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=str(SCRIPTS_DIR)
    )
    
    log_file = os.path.expanduser(task_info["log"])
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    with open(log_file, "a") as f:
        f.write(f"\n{'='*60}\n")
        f.write(f"时间: {datetime.now().isoformat()}\n")
        f.write(f"任务: {args.task}\n")
        f.write(f"返回码: {result.returncode}\n")
        f.write(f"stdout:\n{result.stdout}\n")
        f.write(f"stderr:\n{result.stderr}\n")
    
    if result.returncode == 0:
        print(f"✅ {task_info['desc']} 完成")
    else:
        print(f"❌ {task_info['desc']} 失败")
        print(f"错误: {result.stderr}")
    
    print("\n" + "=" * 60)
    print("✅ 任务完成")
    print("=" * 60)
    
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
