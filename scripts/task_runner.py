#!/usr/bin/env python3
"""
硬编码任务执行器 - 替代 cron 的 systemEvent
功能：先执行启动协议，再执行具体任务
"""

import os
import sys
import json
import subprocess
import argparse
from pathlib import Path
from datetime import datetime

WORKSPACE = Path(os.path.expanduser("~/.openclaw/workspace"))
MEMORY_DIR = WORKSPACE / "memory"


def run_startup():
    """执行启动协议"""
    result = subprocess.run(
        ["python3", str(Path(__file__).parent / "startup_protocol.py")],
        capture_output=True,
        text=True
    )
    return result.returncode == 0, result.stdout, result.stderr


def run_memory_append():
    """执行记忆存档"""
    print("\n📝 执行记忆存档...")
    result = subprocess.run(
        ["python3", "~/SiliconLegion/core/memory_manager.py", "append_memory"],
        shell=True,
        capture_output=True,
        text=True
    )
    return result.returncode == 0, result.stdout, result.stderr


def run_daily_reflection():
    """执行每日复盘"""
    print("\n📊 执行每日复盘...")
    result = subprocess.run(
        ["python3", "~/SiliconLegion/scripts/daily-reflection.py"],
        shell=True,
        capture_output=True,
        text=True
    )
    return result.returncode == 0, result.stdout, result.stderr


def main():
    parser = argparse.ArgumentParser(description="硬编码任务执行器")
    parser.add_argument("--task", required=True, choices=["memory", "reflection", "all"],
                        help="要执行的任务")
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("🚀 硬编码任务执行器")
    print(f"⏰ 执行时间: {datetime.now().isoformat()}")
    print("=" * 60)
    
    # Step 1: 强制执行启动协议（硬编码，不依赖 AI）
    print("\n[1/3] 执行启动协议...")
    startup_ok, startup_out, startup_err = run_startup()
    if startup_ok:
        print("✅ 启动协议执行成功")
    else:
        print(f"⚠️ 启动协议有警告: {startup_err}")
    
    # Step 2: 执行具体任务
    print(f"\n[2/3] 执行任务: {args.task}")
    
    if args.task == "memory":
        task_ok, task_out, task_err = run_memory_append()
    elif args.task == "reflection":
        task_ok, task_out, task_err = run_daily_reflection()
    elif args.task == "all":
        mem_ok, mem_out, mem_err = run_memory_append()
        ref_ok, ref_out, ref_err = run_daily_reflection()
        task_ok = mem_ok and ref_ok
    
    if task_ok:
        print(f"✅ 任务执行成功")
    else:
        print(f"❌ 任务执行失败: {task_err}")
    
    # Step 3: 输出结果
    print("\n[3/3] 输出结果...")
    print("\n" + "=" * 60)
    print("✅ 任务完成")
    print("=" * 60)
    
    return 0 if (startup_ok and task_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
