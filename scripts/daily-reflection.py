#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mental OS Daily Reflection Script
---------------------------------
Role: 每日进化系统的【执行层】
Function: 
  1. 抓取昨日的所有对话事实 (Raw Logs)
  2. 加载 SOP 审计协议 (Prompts)
  3. 强制 AI 进行结构化复盘
  4. 写入长期记忆 (Evolution Report)

Author: Zhixing & Claw
Date: 2026-02-01
"""

import os
import sys
import glob
import json
import datetime
from pathlib import Path
from typing import Optional

# 添加 SiliconLegion core 路径
sys.path.insert(0, os.path.expanduser("~/SiliconLegion/core"))
from llm_client import LLMClient, ModelTier

# ================= 配置区域 (Configuration) =================
OPENCLAW_BASE = Path(os.path.expanduser("~/.openclaw"))
SESSIONS_DIR = OPENCLAW_BASE / "agents/main/sessions"
MEMORY_DIR = Path(os.path.expanduser("~/.openclaw/workspace/memory"))
PROMPTS_DIR = Path(os.path.expanduser("~/.openclaw/workspace/prompts"))

# 关键文件路径
SOP_FILE = PROMPTS_DIR / "system_reflection_sop.md"
REPORT_FILE = MEMORY_DIR / "EVOLUTION_REPORT.md"
ARCHIVE_DIR = MEMORY_DIR / "reports_archive"

# ================= 核心功能函数 (Core Functions) =================

def get_yesterday_date() -> str:
    """获取昨天的日期字符串 (YYYY-MM-DD)"""
    yesterday = datetime.date.today() - datetime.timedelta(days=1)
    return yesterday.strftime("%Y-%m-%d")


def fetch_yesterday_sessions() -> str:
    """
    [物理层] 抓取昨日日志 (针对 UUID.jsonl + 内容时间戳过滤版)
    """
    target_date = datetime.date.today() - datetime.timedelta(days=1)
    
    # 定义昨天的起止时间戳 (毫秒，用于过滤消息)
    # 使用 UTC 时间戳，因为 JSONL 文件中的时间戳是 UTC
    start_dt = datetime.datetime.combine(target_date, datetime.time.min, tzinfo=datetime.timezone.utc)
    end_dt = datetime.datetime.combine(target_date, datetime.time.max, tzinfo=datetime.timezone.utc)
    start_ts = start_dt.timestamp() * 1000  # 转为毫秒
    end_ts = end_dt.timestamp() * 1000
    
    print(f"🔍 正在扫描 {target_date} (UTC) 的对话日志...")
    print(f"   UTC 范围: {start_dt} ~ {end_dt}")
    
    if not SESSIONS_DIR.exists():
        print(f"⚠️ 会话目录不存在: {SESSIONS_DIR}")
        return ""
    
    # 1. 文件初筛：只读取修改时间在昨天或今天的文件
    all_files = list(SESSIONS_DIR.glob("*.jsonl"))
    if not all_files:
        print(f"⚠️ 目录下未找到 .jsonl 文件: {SESSIONS_DIR}")
        return ""
    
    files_processed = 0
    valid_sessions = 0
    context_buffer = []
    
    for file_path in all_files:
        try:
            mtime = os.path.getmtime(file_path)
            mtime_ms = mtime * 1000
            # 如果文件修改时间早于昨天 0点 UTC，跳过
            if mtime_ms < start_ts:
                continue
        except OSError:
            continue
        
        files_processed += 1
        daily_messages = []
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f):
                    line = line.strip()
                    if not line:
                        continue
                    
                    try:
                        entry = json.loads(line)
                        
                        # 提取时间戳 (优先从 message 字段，其次从顶层)
                        msg_ts = None
                        
                        # 消息级时间戳 (毫秒级)
                        if "message" in entry and isinstance(entry["message"], dict):
                            msg_ts = entry["message"].get("timestamp")
                        elif "timestamp" in entry:
                            ts_val = entry["timestamp"]
                            # 可能是 ISO 字符串 或 毫秒时间戳
                            if isinstance(ts_val, (int, float)):
                                msg_ts = ts_val
                            elif isinstance(ts_val, str) and "T" in ts_val:
                                # ISO 格式，转时间戳
                                dt = datetime.datetime.fromisoformat(ts_val.replace("Z", "+00:00"))
                                msg_ts = dt.timestamp() * 1000
                        
                        # 时间窗过滤
                        if msg_ts and start_ts <= msg_ts <= end_ts:
                            role = entry.get("role", "unknown")
                            
                            # 提取内容
                            content = ""
                            if "message" in entry and isinstance(entry["message"], dict):
                                msg_content = entry["message"].get("content", "")
                                if isinstance(msg_content, list):
                                    for item in msg_content:
                                        if item.get("type") == "text":
                                            content = item.get("text", "")
                                            break
                                elif isinstance(msg_content, str):
                                    content = msg_content
                            
                            if content:
                                # 简化内容，过长则截断
                                content = content[:500] + "..." if len(content) > 500 else content
                                daily_messages.append(f"[{role}]: {content}")
                    
                    except (json.JSONDecodeError, ValueError):
                        continue
            
            # 如果这个文件里提取出了昨天的消息
            if daily_messages:
                valid_sessions += 1
                session_header = f"\n=== Session File: {file_path.name} ===\n"
                context_buffer.append(session_header + "\n".join(daily_messages))
        
        except Exception as e:
            print(f"⚠️ 读取文件 {file_path.name} 失败: {e}")
    
    print(f"📊 扫描统计: 检查了 {files_processed} 个活跃文件，发现 {valid_sessions} 个含有昨日数据的会话。")
    
    if not context_buffer:
        return ""
    
    return "\n".join(context_buffer)


def load_sop_prompt() -> str:
    """[认知层] 加载 SOP 审计协议"""
    if not SOP_FILE.exists():
        raise FileNotFoundError(f"🚨 致命错误: 找不到 SOP 文件: {SOP_FILE}")
    
    with open(SOP_FILE, "r", encoding="utf-8") as f:
        return f.read()


def ai_think_execution(sop_content: str, raw_logs: str) -> Optional[str]:
    """[思考层] 调用 MiniMax API 进行审计"""
    print("🧠 AI 正在进行深度审计 (Deep Thinking)...")
    
    try:
        client = LLMClient()
        
        response = client.call_ai(
            user_prompt=f"这是我昨日 ({get_yesterday_date()}) 的所有对话日志 (Raw Data)。请严格按照 SOP 进行审计：\n\n{raw_logs}",
            system_prompt=sop_content,
            model_tier=ModelTier.EXPENSIVE  # 复盘用高质量模型
        )
        
        return response
    except Exception as e:
        print(f"❌ AI 思考失败: {e}")
        return None


def save_evolution_report(content: str):
    """[记忆层] 写入报告并归档"""
    if not content:
        return
    
    today = datetime.date.today().strftime("%Y-%m-%d")
    target_date = get_yesterday_date()
    
    # 确保目录存在
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    
    # 1. 追加写入总表
    entry = f"\n--- {target_date} ---\n{content}\n"
    with open(REPORT_FILE, "a", encoding="utf-8") as f:
        f.write(entry)
    print(f"✅ 已追加至长期记忆: {REPORT_FILE}")
    
    # 2. 保存单日归档
    archive_path = ARCHIVE_DIR / f"{target_date}_Audit.md"
    with open(archive_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"✅ 已建立单日归档: {archive_path}")


# ================= 主流程 (Workflow) =================

def daily_review_workflow():
    print("🚀 Mental OS 每日复盘任务启动...")
    
    # 1. 读取日志
    logs = fetch_yesterday_sessions()
    
    if not logs:
        print(f"⚠️ 未找到 {get_yesterday_date()} 的任何对话日志。跳过复盘。")
        return
    
    print(f"📄 已加载 {len(logs)} 字符的对话内容")
    
    # 2. 注入 SOP
    try:
        sop = load_sop_prompt()
    except FileNotFoundError as e:
        print(e)
        return
    
    # 3. AI 思考
    insight_report = ai_think_execution(sop, logs)
    
    # 4. 写入系统
    if insight_report:
        save_evolution_report(insight_report)
        print("🎉 复盘任务完成。系统已进化。")
    else:
        print("❌ 复盘任务失败 (AI生成为空)。")


if __name__ == "__main__":
    daily_review_workflow()
