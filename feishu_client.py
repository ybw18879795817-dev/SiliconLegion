"""
飞书客户端工具箱
"""
import json
import requests
import time
from pathlib import Path

class FeishuClient:
    def __init__(self, config_path="~/SiliconLegion/config/feishu_config.json"):
        config_path = Path(config_path.replace("~", "/Users/darwindylan1haoji"))
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        self.app_id = self.config["app_id"]
        self.app_secret = self.config["app_secret"]
        self.table_id = self.config["table_id"]
        self.folder_token = self.config["folder_token"]
        
        self.base_url = "https://open.feishu.cn/open-apis"
        self.token = None
        self.token_expire = 0
    
    def _get_token(self):
        if self.token and time.time() < self.token_expire:
            return self.token
        
        url = f"{self.base_url}/auth/v3/tenant_access_token/internal"
        headers = {"Content-Type": "application/json"}
        data = {"app_id": self.app_id, "app_secret": self.app_secret}
        
        resp = requests.post(url, json=data, headers=headers)
        result = resp.json()
        
        if result.get("code") == 0:
            self.token = result["tenant_access_token"]
            self.token_expire = time.time() + result["expire"] - 60
            return self.token
        else:
            raise Exception(f"获取 token 失败: {result}")
    
    def _headers(self):
        return {
            "Authorization": f"Bearer {self._get_token()}",
            "Content-Type": "application/json"
        }
    
    def get_pending_tasks(self):
        """查询状态为 "✍️ 待写稿" 的任务"""
        app_token = self.config.get("app_token")
        if not app_token:
            app_token = self.folder_token
        
        url = f"{self.base_url}/bitable/v1/apps/{app_token}/tables/{self.table_id}/records"
        
        # 先查所有记录，再在代码里过滤
        params = {"page_size": 100}
        
        resp = requests.get(url, headers=self._headers(), params=params)
        result = resp.json()
        
        if result.get("code") == 0:
            items = result.get("data", {}).get("items", [])
            # 在代码里过滤状态
            pending = []
            for item in items:
                fields = item["fields"]
                status = fields.get("当前状态", "")
                if status == "✍️ 待写稿":
                    pending.append({"id": item["record_id"], "fields": fields})
            return pending
        else:
            raise Exception(f"查询任务失败: {result}")
    
    def create_cloud_doc(self, title, content):
        """创建云文档并写入内容"""
        # 1. 创建文档
        create_url = f"{self.base_url}/docx/v1/documents"
        create_data = {
            "title": title,
            "folder_token": self.folder_token
        }
        
        resp = requests.post(create_url, json=create_data, headers=self._headers())
        result = resp.json()
        
        if result.get("code") != 0:
            raise Exception(f"创建文档失败: {result}")
        
        doc_id = result["data"]["document"]["document_id"]
        doc_url = result["data"]["document"]["url"]
        
        # 2. 写入内容 (使用 blocks API)
        blocks_url = f"{self.base_url}/docx/v1/documents/{doc_id}/blocks"
        
        # 把内容拆分成 block
        blocks = []
        for line in content.split('\n'):
            if line.strip():
                blocks.append({
                    "block_type": 2,  # Text
                    "text": {
                        "elements": [
                            {
                                "text_element": {
                                    "content": line
                                }
                            }
                        ]
                    }
                })
        
        # 如果有内容，写入第一个 block 的 children
        if blocks:
            # 获取文档根 blocks
            root_resp = requests.get(blocks_url, headers=self._headers())
            root_data = root_resp.json()
            if root_data.get("code") == 0:
                root_block_id = root_data["data"]["document"]["document_id"]
            
            # 写入内容到文档
            write_data = {
                "children": blocks,
                "index": 0
            }
            # 这里简化处理：直接更新第一个 text block 或者追加
            # 飞书 API 比较复杂，这里用最简方式：
            
            # 直接创建一个包含所有内容的 block
            content_block = {
                "block_type": 2,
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
            
            # 追加到文档
            append_url = f"{self.base_url}/docx/v1/documents/{doc_id}/blocks/children"
            append_resp = requests.post(append_url, json={"children": [content_block]}, headers=self._headers())
        
        return doc_url
    
    def update_task_status(self, task_id, doc_link, new_status="👮 待审核"):
        """更新任务状态，回填文档链接"""
        app_token = self.config.get("app_token") or self.folder_token
        
        url = f"{self.base_url}/bitable/v1/apps/{app_token}/tables/{self.table_id}/records/{task_id}"
        
        # 使用正确的字段名
        update_data = {
            "fields": {
                "当前状态": new_status,
                "脚本文档": doc_link
            }
        }
        
        resp = requests.put(url, json=update_data, headers=self._headers())
        result = resp.json()
        
        if result.get("code") != 0:
            raise Exception(f"更新任务失败: {result}")
        
        return True
