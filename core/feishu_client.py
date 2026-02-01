"""
飞书客户端封装
负责多维表格读写、云文档创建
"""
import os
import json
import time
import logging
import requests
from pathlib import Path
from typing import List, Dict, Any, Optional

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FeishuClient:
    """飞书 API 统一客户端"""
    
    BASE_URL = "https://open.feishu.cn/open-apis"
    
    def __init__(self, config_path: str = "~/SiliconLegion/config/feishu_config.json"):
        """
        初始化客户端
        
        Args:
            config_path: 配置文件路径
        """
        # 读取配置
        config_path = Path(config_path.replace("~", os.path.expanduser("~")))
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = json.load(f)
        
        self.app_id = self.config["app_id"]
        self.app_secret = self.config["app_secret"]
        self.app_token = self.config["app_token"]  # 多维表格的 app_token
        self.table_id = self.config["table_id"]
        self.folder_token = self.config["folder_token"]
        
        # Token 缓存
        self._token: Optional[str] = None
        self._token_expire: float = 0
        
        # Session
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json; charset=utf-8"})
    
    # ============ Token 管理 ============
    
    def _get_token(self) -> str:
        """获取 tenant_access_token（自动缓存）"""
        now = time.time()
        
        if self._token and now < self._token_expire - 60:  # 提前 60 秒刷新
            return self._token
        
        logger.info("🔑 刷新飞书 Token...")
        
        url = f"{self.BASE_URL}/auth/v3/tenant_access_token/internal"
        payload = {"app_id": self.app_id, "app_secret": self.app_secret}
        
        response = self.session.post(url, json=payload)
        result = response.json()
        
        if result.get("code") == 0:
            self._token = result["tenant_access_token"]
            self._token_expire = now + result["expire"]
            logger.info("✅ Token 获取成功")
            return self._token
        else:
            raise Exception(f"❌ Token 获取失败: {result}")
    
    # ============ 统一请求封装 ============
    
    def _request(
        self, 
        method: str, 
        endpoint: str, 
        json_data: Dict = None,
        retry: int = 3
    ) -> Dict:
        """
        统一请求封装（自动鉴权 + 重试）
        
        Args:
            method: GET/POST/PUT/DELETE
            endpoint: API 路径
            json_data: 请求体
            retry: 重试次数
        
        Returns:
            API 响应
        """
        url = f"{self.BASE_URL}{endpoint}"
        headers = {"Authorization": f"Bearer {self._get_token()}"}
        
        last_error = None
        
        for attempt in range(retry):
            try:
                if method.upper() == "GET":
                    response = self.session.get(url, headers=headers, params=json_data)
                elif method.upper() == "POST":
                    response = self.session.post(url, headers=headers, json=json_data)
                elif method.upper() == "PUT":
                    response = self.session.put(url, headers=headers, json=json_data)
                elif method.upper() == "DELETE":
                    response = self.session.delete(url, headers=headers, json=json_data)
                else:
                    raise ValueError(f"不支持的 HTTP 方法: {method}")
                
                result = response.json()
                
                # 业务错误码
                if result.get("code") == 0:
                    return result.get("data", {})
                else:
                    # 飞书业务错误
                    logger.warning(f"⚠️ 飞书业务错误 [{result.get('code')}]: {result.get('msg')}")
                    
                    # 限流错误 1254018，等待后重试
                    if result.get("code") == 1254018 and attempt < retry - 1:
                        time.sleep(2 ** attempt)  # 指数退避
                        continue
                    
                    raise Exception(f"飞书 API 错误: {result}")
                    
            except requests.exceptions.RequestException as e:
                last_error = e
                logger.warning(f"⚠️ 网络请求失败 (尝试 {attempt + 1}/{retry}): {e}")
                if attempt < retry - 1:
                    time.sleep(2 ** attempt)
                continue
        
        raise Exception(f"请求失败，已重试 {retry} 次: {last_error}")
    
    # ============ 任务查询 ============
    
    def create_record(self, app_token: str = None, table_id: str = None, fields: Dict = None) -> Dict:
        """
        创建新记录
        
        Args:
            app_token: 多维表格的 app_token（默认使用配置的 app_token）
            table_id: 表格 ID（默认使用配置的 table_id）
            fields: 字段数据 {"字段名": 值}
        
        Returns:
            创建结果 {"record_id": "...", "revision": ...}
        """
        if app_token is None:
            app_token = self.app_token
        if table_id is None:
            table_id = self.table_id
        if fields is None:
            fields = {}
        
        logger.info(f"📝 创建新记录...")
        
        endpoint = f"/bitable/v1/apps/{app_token}/tables/{table_id}/records"
        payload = {"fields": fields}
        
        result = self._request("POST", endpoint, payload)
        
        # 飞书返回: {"record": {"id": "...", "record_id": "...", "fields": {...}}}
        record_info = result.get("record", {})
        record_id = record_info.get("record_id") or record_info.get("id")
        
        logger.info(f"✅ 记录创建成功: {record_id}")
        return {"record_id": record_id}
    
    def search_tasks(self, status_label: str) -> List[Dict]:
        """
        搜索指定状态的任务
        
        Args:
            status_label: 状态标签，如 "✍️ 待写稿"
        
        Returns:
            任务列表 [{"record_id": "...", "fields": {...}}]
        """
        logger.info(f"🔍 搜索状态为 '{status_label}' 的任务...")
        
        endpoint = f"/bitable/v1/apps/{self.app_token}/tables/{self.table_id}/records/search"
        
        payload = {
            "page_size": 50,
            "filter": {
                "conjunction": "and",
                "conditions": [
                    {
                        "field_name": "当前状态",
                        "operator": "is",
                        "value": [status_label]
                    }
                ]
            }
        }
        
        result = self._request("POST", endpoint, payload)
        items = result.get("items", [])
        
        logger.info(f"✅ 找到 {len(items)} 个任务")
        return items
    
    def get_pending_tasks(self) -> List[Dict]:
        """便捷方法：获取待写稿任务"""
        return self.search_tasks("✍️ 待写稿")
    
    def get_filming_tasks(self) -> List[Dict]:
        """便捷方法：获取待拍摄任务（用于产能熔断）"""
        return self.search_tasks("🎬 待拍摄")
    
    # ============ 任务更新 ============
    
    def update_record(self, record_id: str, fields: Dict) -> bool:
        """
        更新任务记录
        
        Args:
            record_id: 记录 ID
            fields: 要更新的字段 {"状态": "...", "脚本文档": "url"}
        
        Returns:
            是否成功
        """
        logger.info(f"📝 更新记录 {record_id}...")
        
        endpoint = f"/bitable/v1/apps/{self.app_token}/tables/{self.table_id}/records/{record_id}"
        
        payload = {"fields": fields}
        
        self._request("PUT", endpoint, payload)
        logger.info("✅ 记录更新成功")
        return True
    
    def update_status(self, record_id: str, new_status: str, doc_url: str = None) -> bool:
        """
        更新任务状态（便捷方法）
        
        Args:
            record_id: 记录 ID
            new_status: 新状态
            doc_url: 可选的文档链接
        """
        fields = {"当前状态": new_status}
        if doc_url:
            # 飞书 URL 字段需要对象格式
            fields["脚本文档"] = {
                "text": "点击查看脚本",
                "link": doc_url
            }
        
        return self.update_record(record_id, fields)
    
    # ============ 云文档 ============
    
    def create_cloud_doc(self, title: str, content: str = "") -> str:
        """
        创建飞书云文档
        
        Args:
            title: 文档标题
            content: 文档内容（Markdown 格式）
        
        Returns:
            文档访问 URL
        """
        logger.info(f"📄 创建云文档: {title}")
        
        # 1. 创建空文档（不指定 folder_token，创建在应用根目录）
        create_endpoint = "/docx/v1/documents"
        create_payload = {
            "title": title
            # "folder_token": self.folder_token  # 移除，使用根目录
        }
        
        doc_result = self._request("POST", create_endpoint, create_payload)
        document_id = doc_result["document"]["document_id"]
        doc_url = doc_result["document"].get("url", "")
        
        # 调试日志
        if not doc_url:
            logger.warning(f"⚠️ 飞书返回结构: {list(doc_result.keys())}")
            logger.warning(f"⚠️ document 详情: {doc_result.get('document', {})}")
        
        logger.info(f"✅ 文档创建成功: {doc_url}")
        
        # 2. 如果有内容，尝试写入（简化版：追加一个文本块）
        if content:
            try:
                blocks_endpoint = f"/docx/v1/documents/{document_id}/blocks/children"
                
                # 将内容封装为 Text Block
                blocks_payload = {
                    "children": [
                        {
                            "block_type": 2,  # Text
                            "text": {
                                "elements": [
                                    {
                                        "text_element": {
                                            "content": content
                                        }
                                    }
                                ]
                            }
                        }
                    ]
                }
                
                self._request("POST", blocks_endpoint, blocks_payload)
                logger.info("✅ 内容写入成功")
            except Exception as e:
                logger.warning(f"⚠️ 内容写入失败（不影响文档创建）: {e}")
        
        # 3. 返回文档链接
        # 从创建结果中获取 URL
        doc_url = doc_result.get("document", {}).get("url", "")
        if not doc_url:
            # 如果飞书没返回，尝试构造
            doc_url = f"https://{self.app_token}.feishu.cn/docx/{document_id}"
        
        logger.info(f"✅ 文档创建成功: {doc_url}")
        
        return doc_url
    
    # ============ 辅助方法 ============
    
    def count_status(self, status_label: str) -> int:
        """统计指定状态的任务数量（用于产能熔断）"""
        tasks = self.search_tasks(status_label)
        return len(tasks)


# ============ 便捷函数 ============

def get_client(config_path: str = None) -> FeishuClient:
    """获取飞书客户端实例"""
    if config_path is None:
        config_path = "~/SiliconLegion/config/feishu_config.json"
    return FeishuClient(config_path)


# ============ Tool A: 灵感录入 ============

def add_idea_record(content: str, title: str = None) -> Dict:
    """
    Tool A: 灵感录入
    
    功能：将用户的口述内容写入多维表格，标记为'💡 灵感录入'，等待后续处理。
    创建后自动读取飞书生成的任务编号。
    
    Args:
        content: 用户口述内容（必填）
        title: 选题标题（可选，不提供则自动截取前15字）
    
    Returns:
        {"status": "success"|"error", "msg": "...", "record_id": "...", "task_id": "..."}
    """
    import logging
    logger = logging.getLogger(__name__)
    
    # 1. 自动兜底逻辑：如果LLM没给标题，就截取前15个字作为暂定标题
    if not title:
        title = content[:15] + "..." if len(content) > 15 else content
    
    # 2. 构造数据 Payload (严格对应多维表格字段)
    record_fields = {
        "老板口述": content,      # 对应字段：老板口述
        "选题标题": title,         # 对应字段：选题标题
        "当前状态": "💡 灵感录入"  # 关键：这是触发后续Agent的信号弹
    }
    
    try:
        client = get_client()
        
        # 创建记录
        create_result = client._request(
            "POST", 
            f"/bitable/v1/apps/XBQVbI244apqocsNKDTcEMJZn6b/tables/tblOD2P5pWcw8L2L/records",
            {"fields": record_fields}
        )
        
        # 提取 record_id
        record_info = create_result.get("record", {})
        record_id = record_info.get("record_id") or record_info.get("id")
        
        if not record_id:
            raise Exception("创建记录失败，未返回 record_id")
        
        # 查询记录，读取飞书自动生成的任务编号
        record_detail = client._request(
            "GET",
            f"/bitable/v1/apps/XBQVbI244apqocsNKDTcEMJZn6b/tables/tblOD2P5pWcw8L2L/records/{record_id}"
        )
        
        record_fields_result = record_detail.get("record", {}).get("fields", {})
        task_id = record_fields_result.get("任务编号", "")  # 飞书自动生成的编号
        
        logger.info(f"✅ [Tool A] 录入成功！任务ID: {task_id}, Record: {record_id}")
        
        return {
            "status": "success",
            "msg": f"已将灵感存入飞书，编号【{task_id}】，标题为《{title}》，状态流转为【💡 灵感录入】",
            "record_id": record_id,
            "task_id": task_id
        }
    except Exception as e:
        logger.error(f"❌ [Tool A] 录入失败: {str(e)}")
        return {"status": "error", "msg": str(e)}


if __name__ == "__main__":
    # 单元测试
    client = FeishuClient()
    
    print("=" * 50)
    print("🧪 FeishuClient 单元测试")
    print("=" * 50)
    
    # 测试 1: Token 获取
    print("\n1️⃣ 测试 Token 获取...")
    try:
        token = client._get_token()
        print(f"✅ Token OK: {token[:20]}...")
    except Exception as e:
        print(f"❌ Token Failed: {e}")
    
    # 测试 2: 搜索任务
    print("\n2️⃣ 测试搜索任务...")
    try:
        tasks = client.search_tasks("✍️ 待写稿")
        print(f"✅ 搜索 OK: 找到 {len(tasks)} 个待写稿任务")
    except Exception as e:
        print(f"❌ 搜索 Failed: {e}")
    
    # 测试 3: 统计产能
    print("\n3️⃣ 测试产能统计...")
    try:
        count = client.count_status("🎬 待拍摄")
        print(f"✅ 产能 OK: 待拍摄任务 {count} 个")
    except Exception as e:
        print(f"❌ 产能统计 Failed: {e}")
    
    print("\n" + "=" * 50)
    print("🧪 测试完成")
    print("=" * 50)
