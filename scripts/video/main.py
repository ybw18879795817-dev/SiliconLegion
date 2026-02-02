#!/usr/bin/env python3
"""
视频脚本自动化 - Webhook 入口
触发条件: 碎碎念表状态="💡 灵感录入" 且 "老板口述"≠空
"""
import os
import sys
import json
import logging
from datetime import datetime

# 配置日志
LOG_PATH = os.path.expanduser("~/SiliconLegion/logs/script_workflow.log")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_PATH),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 添加路径
sys.path.insert(0, os.path.expanduser("~/SiliconLegion/scripts/video"))
from reader import fetch_pending_records, get_record
from generator import generate_script, generate_script_markdown
from writer import create_document_with_content
from updater import update_record_status

CONFIG_PATH = os.path.expanduser("~/SiliconLegion/config/script_workflow.json")

def load_config():
    with open(CONFIG_PATH, 'r') as f:
        return json.load(f)

def process_single_record(record_id, content):
    """
    处理单条记录
    1. 生成脚本
    2. 创建云文档
    3. 更新状态
    """
    config = load_config()
    
    logger.info(f"开始处理记录: {record_id}")
    logger.info(f"内容预览: {content[:100]}...")
    
    try:
        # Step 1: 生成脚本
        logger.info("Step 1: 调用 LLM 生成脚本...")
        script_data = generate_script(content)
        
        if not script_data:
            raise Exception("脚本生成失败")
        
        # 转换为 Markdown
        logger.info("Step 2: 转换为 Markdown 格式...")
        markdown_content = generate_script_markdown(script_data)
        
        # 提取标题
        if isinstance(script_data, dict):
            title = script_data.get("主题", f"脚本-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
        else:
            title = f"脚本-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        
        # Step 3: 创建云文档
        logger.info("Step 3: 创建飞书云文档...")
        document_token, document_url = create_document_with_content(title, markdown_content)
        logger.info(f"云文档创建成功: {document_url}")
        
        # Step 4: 更新状态
        logger.info("Step 4: 更新碎碎念表状态...")
        update_record_status(record_id, document_url)
        logger.info(f"状态更新成功: {config['fields']['new_status']}")
        
        return True, document_url
        
    except Exception as e:
        logger.error(f"处理记录失败: {e}")
        return False, str(e)

def run_workflow():
    """
    主入口：检查待处理记录并执行工作流
    """
    logger.info("=" * 50)
    logger.info("视频脚本自动化工作流启动")
    logger.info("=" * 50)
    
    try:
        # Step 0: 检查是否有待处理记录
        logger.info("检查待处理记录...")
        records = fetch_pending_records()
        
        if not records:
            logger.info("没有待处理的记录，退出")
            return {"status": "no_records", "count": 0}
        
        logger.info(f"找到 {len(records)} 条待处理记录")
        
        results = []
        for record_id, content in records:
            logger.info(f"-" * 30)
            success, result = process_single_record(record_id, content)
            
            results.append({
                "record_id": record_id,
                "success": success,
                "result": result
            })
        
        # 统计
        success_count = sum(1 for r in results if r["success"])
        fail_count = len(results) - success_count
        
        logger.info("=" * 50)
        logger.info(f"工作流完成: 成功 {success_count}, 失败 {fail_count}")
        logger.info("=" * 50)
        
        return {
            "status": "completed",
            "total": len(results),
            "success": success_count,
            "failed": fail_count,
            "results": results
        }
        
    except Exception as e:
        logger.error(f"工作流执行失败: {e}")
        return {"status": "error", "message": str(e)}

def webhook_handler(event_data):
    """
    Webhook 处理器
    接收飞书事件并触发工作流
    """
    logger.info(f"收到 Webhook 事件: {json.dumps(event_data, ensure_ascii=False)[:500]}")
    
    # 检查事件类型
    event_type = event_data.get("type")
    
    if event_type == "bitable.record.update":
        # 记录更新事件
        record_id = event_data.get("data", {}).get("record_id")
        
        if record_id:
            # 获取记录详情
            record = get_record(record_id)
            
            if record:
                config = load_config()
                status_field = config["fields"]["status_field"]
                content_field = config["fields"]["content_field"]
                
                current_status = record.get(status_field, "")
                content = record.get(content_field, "")
                
                # 检查是否触发条件
                target_status = config["fields"]["status_value"]
                
                if current_status == target_status and content:
                    logger.info(f"触发条件满足，开始处理...")
                    return run_workflow()
                else:
                    logger.info(f"触发条件不满足: status={current_status}, content={bool(content)}")
                    return {"status": "skipped", "reason": "conditions_not_met"}
    
    return {"status": "ignored", "event_type": event_type}

if __name__ == "__main__":
    # 直接运行
    result = run_workflow()
    print(json.dumps(result, ensure_ascii=False, indent=2))
