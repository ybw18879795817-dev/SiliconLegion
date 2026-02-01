"""
工具模块 (Tools)
封装 Tool A、Tool B 等业务工具，统一调度入口
"""
import os
from typing import Dict, Any

# ============ 路径配置 ============
PROMPT_PATH = os.path.join(
    os.path.dirname(__file__), 
    "../prompts/darwin_script_master.md"
)


# ============ 工具 A: 灵感录入 ============

def add_idea_record(content: str, title: str = None) -> Dict:
    """
    Tool A: 灵感录入
    
    功能：将用户的口述内容写入多维表格，标记为'💡 灵感录入'，等待后续处理。
    
    Args:
        content: 用户口述内容（必填）
        title: 选题标题（可选，不提供则自动截取前15字）
    
    Returns:
        {"status": "success"|"error", "msg": "...", "record_id": "..."}
    """
    import logging
    logger = logging.getLogger(__name__)
    
    # 自动兜底逻辑：如果LLM没给标题，就截取前15个字作为暂定标题
    if not title:
        title = content[:15] + "..." if len(content) > 15 else content
    
    # 构造数据 Payload
    record_fields = {
        "老板口述": content,
        "选题标题": title,
        "当前状态": "💡 灵感录入"
    }
    
    try:
        from core.feishu_client import get_client
        client = get_client()
        response = client.create_record(
            app_token="XBQVbI244apqocsNKDTcEMJZn6b",
            table_id="tblOD2P5pWcw8L2L",
            fields=record_fields
        )
        
        record_id = response.get('record_id')
        logger.info(f"✅ [Tool A] 录入成功！任务ID: {record_id}")
        
        return {
            "status": "success",
            "msg": f"已将灵感存入飞书，标题为《{title}》，状态流转为【💡 灵感录入】",
            "record_id": record_id
        }
    except Exception as e:
        logger.error(f"❌ [Tool A] 录入失败: {str(e)}")
        return {"status": "error", "msg": str(e)}


# ============ 工具 B: 脚本文案生成 ============

def load_prompt_template() -> str:
    """读取外部 Prompt 文件，保持架构整洁"""
    try:
        with open(PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        print(f"❌ 警告：找不到提示词文件 {PROMPT_PATH}")
        return ""


def generate_script_task(record_id: str, raw_content: str, title: str) -> Dict:
    """
    Tool B: 核心生成与交付 (架构优化版)
    
    Args:
        record_id: 飞书表格记录 ID
        raw_content: 用户原始口述内容
        title: 选题标题
    
    Returns:
        {"status": "success"|"error", "msg": "...", "doc_url": "..."}
    """
    import logging
    logger = logging.getLogger(__name__)
    
    logger.info(f"🚀 [Tool B] 开始为任务 {record_id} 生成脚本...")
    
    # 1. 动态加载"灵魂" (每一次运行都重新读，方便随时改文件)
    system_template = load_prompt_template()
    if not system_template:
        return {"status": "error", "msg": "提示词文件丢失，请检查 prompts 目录"}
    
    # 2. 注入用户的碎碎念 (Replace Slot)
    full_prompt = system_template.replace("{user_content}", raw_content)
    
    # 3. 调用 LLM
    try:
        from core.llm_client import LLMClient
        llm_client = LLMClient()
        
        # 使用 writing 专用模型（Claude Code 写作）
        generated_content = llm_client.call_ai(
            user_input=full_prompt,
            model_tier=LLMClient.ModelTier.WRITING  # 写作模式
        )
        
        logger.info(f"✅ [Tool B] LLM 生成完成")
        
    except Exception as e:
        return {"status": "error", "msg": f"LLM生成失败: {str(e)}"}
    
    # 4. 交付 (创建文档 + 回填飞书)
    try:
        from core.feishu_client import get_client
        feishu = get_client()
        
        doc_title = f"【脚本】{title}"
        doc_url = feishu.create_cloud_doc(title=doc_title, content=generated_content)
        
        feishu.update_record(
            record_id=record_id,
            fields={
                "脚本文档": {
                    "text": "点击查看脚本",
                    "link": doc_url
                },
                "当前状态": "👮 待审核"
            }
        )
        
        logger.info(f"✅ [Tool B] 脚本已上传飞书")
        
        return {
            "status": "success",
            "msg": f"✅ 脚本已生成！\n📄 文档: {doc_title}\n🔗 链接: {doc_url}",
            "doc_url": doc_url
        }
        
    except Exception as e:
        return {"status": "error", "msg": f"飞书操作失败: {str(e)}"}


# ============ 便捷入口 ============

if __name__ == "__main__":
    # 单元测试
    print("=" * 50)
    print("🧪 Tools 模块测试")
    print("=" * 50)
    
    # 修复路径问题（直接运行时）
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    
    # 测试 1: 加载 prompt 模板
    print("\n1️⃣ 测试加载 Prompt 模板...")
    template = load_prompt_template()
    if template:
        print(f"✅ 模板加载成功 (长度: {len(template)} chars)")
        print(f"   包含 {{user_content}} 占位符: {'{user_content}' in template}")
    else:
        print("❌ 模板加载失败")
    
    # 测试 2: Tool A
    print("\n2️⃣ 测试 Tool A (灵感录入)...")
    try:
        result = add_idea_record(
            content="测试内容：这是一个单元测试",
            title="工具测试"
        )
        print(f"✅ Tool A 结果: {result['status']}")
    except Exception as e:
        print(f"❌ Tool A 失败: {e}")
    
    # 测试 3: Tool B (需要真实的 record_id)
    print("\n3️⃣ 测试 Tool B (脚本文案生成)...")
    print("   跳过：需要真实的 record_id 和有效的飞书表格记录")
    
    print("\n" + "=" * 50)
    print("🧪 测试完成")
    print("=" * 50)
