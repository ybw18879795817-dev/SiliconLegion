#!/usr/bin/env python3
"""
auto_mem_sync.py - 一键记忆同步脚本

将信息增量归档到 ~/.openclaw/workspace/memory/

用法:
    # 交互式模式 (推荐)
    python3 auto_mem_sync.py -i

    # 命令行模式
    python3 auto_mem_sync.py -t preferences -c "用户的习惯/偏好"
    python3 auto_mem_sync.py -t mistakes -c "错误教训"
    python3 auto_mem_sync.py -t evolution -j '{"task": "xxx"}'
    python3 auto_mem_sync.py -t context -c "重要业务逻辑"

    # 查看当前 memory 状态
    python3 auto_mem_sync.py --status
"""

import os
import json
import argparse
from datetime import datetime
from pathlib import Path

MEMORY_DIR = Path.home() / ".openclaw" / "workspace" / "memory"

FILES = {
    "preferences": MEMORY_DIR / "user_preferences.md",
    "mistakes": MEMORY_DIR / "mistakes.md",
    "evolution": MEMORY_DIR / "pending_evolution.json",
    "context": MEMORY_DIR / "important_context.md",
}

DEFAULTS = {
    "preferences": """# 用户偏好与禁忌

> 最后更新: {timestamp}

## 习惯与偏好

## 明确不喜欢的点

## 特殊命名要求

## 工作流偏好

""",
    "mistakes": """# 错误与教训

> 最后更新: {timestamp}

## 运行失败的代码

## 逻辑漏洞

## 用户纠正的错误认知

## 复盘总结

""",
    "evolution": """{
  "status": "pending_review",
  "updated": "{timestamp}",
  "items": []
}
""",
    "context": """# 关键领域知识

> 最后更新: {timestamp}

## 项目背景

## 核心业务逻辑

## 架构决策

## 重要信息

""",
}


def ensure_dir():
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)


def ensure_file(file_type):
    filepath = FILES[file_type]
    if not filepath.exists():
        # 使用 replace 而不是 format，避免 JSON 中的 {} 被误解析
        timestamp = datetime.now().isoformat()
        content = DEFAULTS[file_type].replace("{timestamp}", timestamp)
        filepath.write_text(content)
        print(f"已创建: {filepath}")
    return filepath


def append_to_markdown(filepath, content, category=None):
    with open(filepath, "a", encoding="utf-8") as f:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        f.write(f"\n## {category or '新条目'} - {timestamp}\n\n")
        f.write(content.strip())
        f.write("\n")


def update_json(filepath, new_data):
    if filepath.exists() and filepath.read_text().strip():
        data = json.loads(filepath.read_text())
    else:
        data = {"items": []}

    if isinstance(new_data, dict) and "items" in new_data:
        data["items"].extend(new_data["items"])
    elif isinstance(new_data, list):
        data["items"].extend(new_data)
    else:
        data["items"].append(new_data)

    data["updated"] = datetime.now().isoformat()
    filepath.write_text(json.dumps(data, ensure_ascii=False, indent=2))


def save(file_type, content, json_mode=False):
    ensure_dir()
    ensure_file(file_type)
    filepath = FILES[file_type]

    if json_mode or file_type == "evolution":
        try:
            if isinstance(content, str):
                new_data = json.loads(content)
            else:
                new_data = content
            update_json(filepath, new_data)
        except json.JSONDecodeError as e:
            print(f"JSON 格式错误: {e}")
            return False
    else:
        append_to_markdown(filepath, content)

    print(f"记忆已同步: {filepath}")
    return True


def show_status():
    ensure_dir()
    print(f"\nMemory 目录: {MEMORY_DIR}\n")

    total_size = 0
    for ftype, fpath in FILES.items():
        if fpath.exists():
            size = fpath.stat().st_size
            total_size += size
            status = "OK" if size > 100 else "空"
            print(f"  {status} {ftype}: {fpath.name}")
        else:
            print(f"  缺失 {ftype}")

    print(f"\n总占用: {total_size} bytes\n")


def interactive_mode():
    print("\nauto_mem_sync 交互模式\n")
    print("选择保存类型:")
    print("  1. preferences - 用户偏好与禁忌")
    print("  2. mistakes - 错误与教训")
    print("  3. evolution - 待办与进化任务")
    print("  4. context - 关键领域知识")
    print("  q. 退出")

    choice = input("\n> ").strip().lower()

    type_map = {"1": "preferences", "2": "mistakes", "3": "evolution", "4": "context"}

    if choice == "q":
        return

    file_type = type_map.get(choice)
    if not file_type:
        print("无效选择")
        return

    print(f"\n请输入要保存的内容 (Ctrl+D 完成输入):")
    lines = []
    try:
        while True:
            line = input()
            lines.append(line)
    except EOFError:
        pass

    content = "\n".join(lines)
    if not content.strip():
        print("内容为空")
        return

    json_mode = file_type == "evolution"
    save(file_type, content, json_mode)


def main():
    parser = argparse.ArgumentParser(description="一键记忆同步脚本")
    parser.add_argument("-i", "--interactive", action="store_true", help="交互式模式")
    parser.add_argument(
        "-t", "--type", choices=["preferences", "mistakes", "evolution", "context"],
        help="保存类型"
    )
    parser.add_argument("-c", "--content", help="要保存的内容")
    parser.add_argument("-j", "--json", help="JSON 格式内容 (用于 evolution)")
    parser.add_argument("--status", action="store_true", help="查看当前 memory 状态")

    args = parser.parse_args()

    if args.status:
        show_status()
    elif args.interactive:
        interactive_mode()
    elif args.type and (args.content or args.json):
        content = args.json or args.content
        json_mode = args.type == "evolution"
        save(args.type, content, json_mode)
    else:
        parser.print_help()
        print("\n推荐使用: python3 auto_mem_sync.py -i")


if __name__ == "__main__":
    main()
