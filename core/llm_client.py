"""
LLM 智能路由客户端
根据任务类型自动切换模型，实现成本控制
"""
import os
import json
import requests
from enum import Enum
from typing import Optional, Dict, Any


class ModelTier(str, Enum):
    CHEAP = "cheap"       # 低成本模型
    EXPENSIVE = "expensive"  # 高质量模型
    WRITING = "writing"   # 写作专用模型 (Claude Code)


class LLMClient:
    """LLM 统一调用接口，支持模型分级和缓存"""
    
    # 模型配置
    MODELS = {
        "cheap": {
            "deepseek": {
                "api_url": "https://api.deepseek.com/chat/completions",
                "model": "deepseek-chat",
            },
            "gpt4o_mini": {
                "api_url": "https://api.openai.com/v1/chat/completions",
                "model": "gpt-4o-mini",
            },
            "minimax": {
                "api_url": "https://api.minimax.chat/v1/text/chatcompletion_v2",
                "model": "MiniMax-Text-01",
            },
            "zhipu": {
                "api_url": "https://open.bigmodel.cn/api/paas/v4/chat/completions",
                "model": "glm-4",
            }
        },
        "expensive": {
            "claude": {
                "api_url": "https://api.anthropic.com/v1/messages",
                "model": "claude-3-5-sonnet-20241022",
            },
            "gpt4o": {
                "api_url": "https://api.openai.com/v1/chat/completions",
                "model": "gpt-4o",
            },
            "zhipu": {
                "api_url": "https://open.bigmodel.cn/api/paas/v4/chat/completions",
                "model": "glm-4",
            }
        },
        "writing": {
            "claude_code": {
                "api_url": "https://api.aicodemirror.com/api/claudecode/v1/chat/completions",
                "model": "claude-sonnet-4-20250514",
            }
        }
    }
    
    def __init__(self, cheap_provider: str = "zhipu", expensive_provider: str = "zhipu"):
        """
        初始化客户端
        
        Args:
            cheap_provider: 便宜模型供应商 (deepseek / gpt4o_mini / minimax / zhipu)
            expensive_provider: 贵模型供应商 (claude / gpt4o / zhipu)
        """
        self.cheap_provider = cheap_provider
        self.expensive_provider = expensive_provider
        
        # API Keys (从环境变量读取)
        self.deepseek_key = os.environ.get("DEEPSEEK_API_KEY", "")
        self.openai_key = os.environ.get("OPENAI_API_KEY", "")
        self.anthropic_key = os.environ.get("ANTHROPIC_API_KEY", "")
        self.minimax_key = os.environ.get("MINIMAX_API_KEY", "")
        self.minimax_group_id = os.environ.get("MINIMAX_GROUP_ID", "")
        # 智谱AI
        self.zhipu_key = os.environ.get("ZHIPU_API_KEY", "418e9d6074134918b069b85d903b8d68.tUHD7wco1XJDoKQA")
        # Claude Code (第三方)
        self.claude_code_key = os.environ.get("CLAUDE_CODE_API_KEY", "sk-ant-api03-UbDX5hBI7j1bJlPyvcoPXx4qAY1hhrgQqsnt4-rJbewAANziDOBnQM21BYylEtmA7OUT7d-qi3CF6humMXhFbw")
    
    def _get_headers(self, provider: str) -> Dict[str, str]:
        """根据供应商返回对应的 headers"""
        headers = {"Content-Type": "application/json"}
        
        if provider == "deepseek":
            headers["Authorization"] = f"Bearer {self.deepseek_key}"
        elif provider in ["gpt4o_mini", "gpt4o"]:
            headers["Authorization"] = f"Bearer {self.openai_key}"
        elif provider == "claude":
            headers["x-api-key"] = self.anthropic_key
            headers["anthropic-version"] = "2023-06-01"
        elif provider == "minimax":
            headers["Authorization"] = f"Bearer {self.minimax_key}"
            if self.minimax_group_id:
                headers["X-GroupId"] = self.minimax_group_id
        elif provider == "zhipu":
            headers["Authorization"] = f"Bearer {self.zhipu_key}"
        elif provider == "claude_code":
            headers["Authorization"] = f"Bearer {self.claude_code_key}"
        
        return headers
    
    def _get_model_config(self, provider: str) -> Dict:
        """获取模型配置"""
        # 统一映射到 cheap 层级
        if provider in ["deepseek", "gpt4o_mini", "minimax", "zhipu"]:
            if provider in self.MODELS["cheap"]:
                return self.MODELS["cheap"][provider]
            else:
                return {"api_url": "", "model": ""}
        # expensive 层级
        elif provider in ["claude", "gpt4o"]:
            return self.MODELS["expensive"].get(provider, {})
        # writing 层级
        elif provider == "claude_code":
            return self.MODELS["writing"].get("claude_code", {})
        else:
            return {}
    
    def _build_request(self, provider: str, messages: list, system_prompt: str = "") -> Dict[str, Any]:
        """构建请求体"""
        if provider == "claude":
            # Claude 官方格式：system 和 messages 分开
            return {
                "model": self._get_model_config(provider)["model"],
                "max_tokens": 4000,
                "temperature": 0.7,
                "system": system_prompt,
                "messages": messages,
            }
        
        elif provider == "claude_code":
            # Claude Code 第三方格式：支持 system 作为顶层参数
            request = {
                "model": self._get_model_config(provider)["model"],
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 4000,
            }
            if system_prompt:
                request["system"] = system_prompt
            return request
        
        # OpenAI 兼容格式 (deepseek, gpt4o, minimax, zhipu)
        elif provider in ["deepseek", "gpt4o_mini", "gpt4o", "minimax", "zhipu"]:
            content = messages
            if system_prompt:
                # OpenAI 格式：system message 放在 messages 列表最前面
                content = [{"role": "system", "content": system_prompt}] + messages
            
            return {
                "model": self._get_model_config(provider)["model"],
                "messages": content,
                "temperature": 0.7,
                "max_tokens": 4000,
            }
        
        return {}
    
    def _call_api(self, provider: str, request_body: Dict) -> str:
        """调用 API"""
        config = self._get_model_config(provider)
        api_url = config["api_url"]
        headers = self._get_headers(provider)
        
        response = requests.post(api_url, headers=headers, json=request_body, timeout=60)
        
        if response.status_code == 200:
            result = response.json()
            
            if provider == "claude":
                return result["content"][0]["text"]
            else:
                return result["choices"][0]["message"]["content"]
        else:
            raise Exception(f"API 调用失败 [{provider}]: {response.status_code} - {response.text}")
    
    def call_ai(
        self, 
        user_prompt: str, 
        system_prompt: str = "",
        model_tier: ModelTier = ModelTier.CHEAP,
        provider: Optional[str] = None
    ) -> str:
        """
        统一的 AI 调用接口
        
        Args:
            user_prompt: 用户提示词
            system_prompt: 系统提示词
            model_tier: 模型等级 (cheap / expensive / writing)
            provider: 指定供应商 (可选，自动根据 tier 选择)
        
        Returns:
            AI 生成的文本
        """
        # 确定供应商
        if provider is None:
            if model_tier == ModelTier.CHEAP:
                provider = self.cheap_provider
            elif model_tier == ModelTier.EXPENSIVE:
                provider = self.expensive_provider
            elif model_tier == ModelTier.WRITING:
                provider = "claude_code"  # 写作专用 Claude Code
        
        # 构建消息格式
        messages = [{"role": "user", "content": user_prompt}]
        
        # 构建请求
        request_body = self._build_request(provider, messages, system_prompt)
        
        # 调用 API
        return self._call_api(provider, request_body)
    
    def chat(
        self, 
        messages: list, 
        system_prompt: str = "",
        model_tier: ModelTier = ModelTier.CHEAP,
        provider: Optional[str] = None
    ) -> str:
        """多轮对话接口"""
        if provider is None:
            provider = self.cheap_provider if model_tier == ModelTier.CHEAP else self.expensive_provider
        
        request_body = self._build_request(provider, messages, system_prompt)
        return self._call_api(provider, request_body)


# 便捷函数
def cheap_call(prompt: str, system_prompt: str = "") -> str:
    """使用便宜模型调用"""
    client = LLMClient()
    return client.call_ai(prompt, system_prompt, ModelTier.CHEAP)


def expensive_call(prompt: str, system_prompt: str = "") -> str:
    """使用高质量模型调用"""
    client = LLMClient()
    return client.call_ai(prompt, system_prompt, ModelTier.EXPENSIVE)


if __name__ == "__main__":
    # 测试代码
    client = LLMClient()
    
    print("🧪 测试 cheap 模型...")
    try:
        result = client.call_ai("1+1等于几？", model_tier=ModelTier.CHEAP)
        print(f"✅ Cheap OK: {result}")
    except Exception as e:
        print(f"❌ Cheap Failed: {e}")
    
    print("\n🧪 测试 expensive 模型...")
    try:
        result = client.call_ai("1+1等于几？", model_tier=ModelTier.EXPENSIVE)
        print(f"✅ Expensive OK: {result}")
    except Exception as e:
        print(f"❌ Expensive Failed: {e}")
