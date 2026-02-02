"""
读取碎碎念表
"""
import os
import sys
import json
import requests

CONFIG_PATH = os.path.expanduser("~/SiliconLegion/config/script_workflow.json")

def load_config():
    with open(CONFIG_PATH, 'r') as f:
        return json.load(f)

def get_tenant_access_token(app_id, app_secret):
    """获取飞书访问令牌"""
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    headers = {"Content-Type": "application/json; charset=utf-8"}
    payload = {"app_id": app_id, "app_secret": app_secret}
    resp = requests.post(url, headers=headers, json=payload)
    return resp.json().get("tenant_access_token")

def fetch_pending_records():
    """
    读取所有记录，筛选状态="💡 灵感录入" 且 "老板口述"≠空的记录
    返回: [(record_id, content), ...]
    """
    config = load_config()
    feishu = config["feishu"]
    fields = config["fields"]
    
    token = get_tenant_access_token(feishu["app_id"], feishu["app_secret"])
    
    url = "https://open.feishu.cn/open-apis/bitable/v1/apps/{}/tables/{}/records".format(
        feishu["app_token"], feishu["table_id"]
    )
    
    params = {
        "page_size": 50,
        "field_names": json.dumps([fields["status_field"], fields["content_field"]])
    }
    
    headers = {"Authorization": "Bearer {}".format(token)}
    
    resp = requests.get(url, headers=headers, params=params)
    data = resp.json()
    
    if data.get("code") != 0:
        raise Exception(f"读取碎碎念表失败: {data.get('msg')}")
    
    results = []
    target_status = fields["status_value"]
    
    for item in data.get("data", {}).get("items", []):
        record_id = item.get("record_id")
        fields_data = item.get("fields", {})
        
        current_status = fields_data.get(fields["status_field"], "")
        content = fields_data.get(fields["content_field"], "")
        
        # 筛选条件
        if current_status == target_status and content and str(content).strip():
            results.append((record_id, str(content).strip()))
    
    return results

def get_record(record_id):
    """获取单条记录"""
    config = load_config()
    feishu = config["feishu"]
    fields = config["fields"]
    
    token = get_tenant_access_token(feishu["app_id"], feishu["app_secret"])
    
    url = "https://open.feishu.cn/open-apis/bitable/v1/apps/{}/tables/{}/records/{}".format(
        feishu["app_token"], feishu["table_id"], record_id
    )
    
    headers = {"Authorization": "Bearer {}".format(token)}
    resp = requests.get(url, headers=headers)
    
    if resp.json().get("code") != 0:
        return None
    
    return resp.json().get("data", {}).get("fields", {})

if __name__ == "__main__":
    # 测试
    records = fetch_pending_records()
    print(f"找到 {len(records)} 条待处理记录")
    for rid, content in records[:3]:
        print(f"  - {rid}: {content[:50]}...")
