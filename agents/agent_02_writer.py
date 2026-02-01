"""
Agent 02: 编剧 (Writer)
负责将老板的口述转化为短视频脚本
"""
import logging
import os
import sys
from pathlib import Path

# 添加 core 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.feishu_client import FeishuClient
from core.llm_client import LLMClient, ModelTier

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger("Agent02")


class Agent02Writer:
    """编剧 Agent - 将口述转化为脚本"""
    
    # 状态常量
    STATUS_SCRIPT_PENDING = "✍️ 待写稿"      # 待写稿
    STATUS_TO_FILM = "🎬 待拍摄"            # 待拍摄
    STATUS_TO_REVIEW = "👮 待审核"          # 待审核
    STATUS_MISSING_VOICE = "🗣️ 待口述"      # 待口述
    
    # 产能熔断阈值
    FILM_QUEUE_LIMIT = 5
    
    def __init__(self):
        self.feishu = FeishuClient()
        self.llm = LLMClient()
    
    def _check_inventory_circuit_breaker(self) -> bool:
        """
        熔断器1：库存熔断
        检查待拍摄任务是否堆积，如果 > 5 则暂停生产
        
        Returns:
            True = 库存正常，可以生产
            False = 库存积压，触发熔断
        """
        logger.info("🛡️ [熔断检查] 库存容量检查...")
        
        try:
            pending_count = self.feishu.count_status(self.STATUS_TO_FILM)
            
            if pending_count >= self.FILM_QUEUE_LIMIT:
                logger.warning(
                    f"🛑 [熔断触发] 待拍摄任务堆积 ({pending_count}/{self.FILM_QUEUE_LIMIT})。"
                    f" 为保护老板的 SAN 值，暂停生产。请先去拍视频！"
                )
                return False
            
            logger.info(f"✅ [熔断通过] 当前库存: {pending_count}/{self.FILM_QUEUE_LIMIT}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 库存检查失败: {e}")
            # 检查失败时放行，避免阻塞
            return True
    
    def _check_soul_circuit_breaker(self, fields: dict) -> bool:
        """
        熔断器2：灵魂熔断
        检查是否有老板口述，没有则打回待口述状态
        
        Args:
            fields: 任务字段字典
        
        Returns:
            True = 有口述，可以生产
            False = 无口述，已打回
        """
        logger.info("🛡️ [熔断检查] 灵魂注入检查...")
        
        # 获取口述字段（飞书字段名）
        voice_memo = fields.get("老板口述", "")
        
        # 检查是否有内容
        if not voice_memo:
            logger.warning(f"🛑 [熔断触发] 缺少老板口述，拒绝生产正确的废话。")
            return False
        
        # 解析飞书富文本格式
        voice_text = ""
        
        if isinstance(voice_memo, dict):
            # 格式: {'text': '内容', 'type': 'text'}
            voice_text = voice_memo.get("text", "")
        elif isinstance(voice_memo, list):
            # 格式: 附件列表
            if len(voice_memo) == 0:
                logger.warning(f"🛑 [熔断触发] 口述附件列表为空。")
                return False
            # 尝试提取第一个附件的文本
            first_item = voice_memo[0]
            if isinstance(first_item, dict):
                voice_text = first_item.get("text", "")
            else:
                voice_text = str(first_item)
        else:
            # 纯文本
            voice_text = str(voice_memo)
        
        # 清理并检查字数
        voice_text = voice_text.strip()
        
        logger.info(f"📝 口述内容预览: {voice_text[:50]}...")
        
        if len(voice_text) < 10:
            logger.warning(f"🛑 [熔断触发] 口述内容太短 ({len(voice_text)}字)，请补充细节。")
            return False
        
        logger.info(f"✅ [熔断通过] 检测到口述内容 ({len(voice_text)} 字)")
        return True
    
    def _update_status_to_voice_required(self, task_id: str) -> bool:
        """将任务状态改为待口述（灵魂熔断触发时）"""
        try:
            self.feishu.update_record(task_id, {"当前状态": self.STATUS_MISSING_VOICE})
            logger.info(f"📝 已将任务 {task_id} 打回 {self.STATUS_MISSING_VOICE}")
            return True
        except Exception as e:
            logger.error(f"❌ 状态更新失败: {e}")
            return False
    
    def _assemble_prompt(self, fields: dict) -> tuple:
        """
        组装 LLM Prompt
        
        Args:
            fields: 任务字段
        
        Returns:
            (system_prompt, user_prompt)
        """
        title = fields.get("选题标题", "未知选题")
        voice_memo = fields.get("老板口述", "")
        pillar = fields.get("栏目分类", "未知")
        priority = fields.get("优先级", "P1")
        
        # 解析飞书富文本格式
        if isinstance(voice_memo, dict):
            voice_content = voice_memo.get("text", "")
        elif isinstance(voice_memo, list):
            if len(voice_memo) > 0:
                first_item = voice_memo[0]
                if isinstance(first_item, dict):
                    voice_content = first_item.get("text", "")
                else:
                    voice_content = str(first_item)
            else:
                voice_content = ""
        else:
            voice_content = str(voice_memo)
        
        # System Prompt - Tone B + Tone C 混合
        system_prompt = """你是老袁 Darwin 的御用短视频编剧。

你的任务是将老板的口述素材，转化为抖音/小红书 风格的短视频脚本。

【人设定位】
- Tone B (30%): 老兵伤痕。真实、诚恳、敢于自曝其短。用真实数据说话。
- Tone C (70%): 架构师冷峻。专业、犀利、逻辑严密。喜欢用"第一性原理"、"系统模型"。

【脚本结构】
1. 黄金3秒钩子：直接击中老板焦虑点（亏钱、效率低、看不清未来）
2. 系统化拆解：不要鸡汤，给方法论。结合"第一因分析"
3. 强力结尾：强化人设，引导关注

【输出格式】
Markdown 格式，直接输出脚本内容，不需要额外解释。"""
        
        # User Prompt - 包含选题和口述
        user_prompt = f"""请基于以下素材，创作一篇短视频脚本：

【选题标题】
{title}

【栏目分类】
{pillar}

【老板口述素材】
{voice_content}

【要求】
- 时长约 3 分钟
- 语言口语化，适合口播
- 必须包含具体数字和细节
- 如果口述中有具体故事/案例，优先使用

请开始写脚本："""
        
        return system_prompt, user_prompt
    
    def _generate_script(self, system_prompt: str, user_prompt: str) -> str:
        """
        调用 LLM 生成脚本
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
        
        Returns:
            生成的脚本内容
        """
        logger.info("⚡ 正在调用 LLM (Expensive Mode)...")
        
        try:
            script = self.llm.call_ai(
                user_prompt=user_prompt,
                system_prompt=system_prompt,
                model_tier=ModelTier.EXPENSIVE
            )
            
            logger.info(f"✅ LLM 生成完成 ({len(script)} 字)")
            return script
            
        except Exception as e:
            logger.error(f"❌ LLM 生成失败: {e}")
            raise
    
    def _deliver(self, task_id: str, title: str, script: str) -> str:
        """
        交付：创建云文档并回填飞书
        
        Args:
            task_id: 任务 ID
            title: 选题标题
            script: 脚本内容
        
        Returns:
            云文档 URL
        """
        logger.info("💾 正在交付（创建云文档）...")
        
        try:
            # 1. 创建云文档
            doc_title = f"【脚本】{title}"
            doc_url = self.feishu.create_cloud_doc(title=doc_title, content=script)
            logger.info(f"✅ 云文档创建成功: {doc_url}")
            
            # 2. 回填飞书（URL 字段需要对象格式）
            update_fields = {
                "当前状态": self.STATUS_TO_REVIEW,
                "脚本文档": {
                    "text": "点击查看脚本",
                    "link": doc_url
                }
            }
            
            self.feishu.update_record(task_id, update_fields)
            logger.info(f"✅ 飞书状态已更新为 {self.STATUS_TO_REVIEW}")
            
            return doc_url
            
        except Exception as e:
            logger.error(f"❌ 交付失败: {e}")
            raise
    
    def _parse_feishu_text(self, value) -> str:
        """
        解析飞书富文本字段
        支持: str, dict{'text': ...}, list
        """
        if isinstance(value, dict):
            return value.get("text", "")
        elif isinstance(value, list):
            if len(value) > 0:
                first = value[0]
                if isinstance(first, dict):
                    return first.get("text", "")
                return str(first)
            return ""
        return str(value)
    
    def run(self, task: dict) -> bool:
        """
        执行单个任务的写稿流程
        
        Args:
            task: 飞书记录字典，包含 record_id, fields
        
        Returns:
            True = 成功完成
            False = 跳过/失败
        """
        # 解析任务
        task_id = task.get("record_id")
        fields = task.get("fields", {})
        
        title = self._parse_feishu_text(fields.get("选题标题", "无标题"))
        logger.info(f"🚀 [Agent 02] 启动任务: {title} ({task_id})")
        
        # ========== 🛡️ 熔断检查 ==========
        
        # 熔断器1: 库存检查
        if not self._check_inventory_circuit_breaker():
            return False
        
        # 熔断器2: 灵魂检查
        if not self._check_soul_circuit_breaker(fields):
            self._update_status_to_voice_required(task_id)
            return False
        
        # ========== ✍️ 生产 ==========
        
        try:
            # 组装 Prompt
            system_prompt, user_prompt = self._assemble_prompt(fields)
            
            # 调用 LLM
            script = self._generate_script(system_prompt, user_prompt)
            
            # 交付
            self._deliver(task_id, title, script)
            
            logger.info(f"✅ [Agent 02] 任务完成: {title}")
            return True
            
        except Exception as e:
            logger.error(f"❌ [Agent 02] 任务失败: {title} - {e}")
            return False


# ============ 主入口 ============

def main():
    """手动运行入口 - 用于测试"""
    print("=" * 60)
    print("🤖 Agent 02 编剧 (手动测试模式)")
    print("=" * 60)
    
    writer = Agent02Writer()
    
    # 扫描待写稿任务
    print("\n🔍 扫描飞书表格...")
    tasks = writer.feishu.get_pending_tasks()
    
    if not tasks:
        print("✅ 没有待写稿的任务")
        return
    
    print(f"📋 发现 {len(tasks)} 个待写稿任务")
    
    # 逐个处理
    success = 0
    for task in tasks:
        if writer.run(task):
            success += 1
    
    print("\n" + "=" * 60)
    print(f"🎉 完成！成功 {success}/{len(tasks)} 个任务")
    print("=" * 60)


if __name__ == "__main__":
    main()
