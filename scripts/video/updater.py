"""
更新碎碎念表状态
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

def update_record_status(record_id, script_link):
    """
    更新记录:
    - 状态 = "👮 待审核"
    - 脚本文档 = script_link (URL 字段需要对象格式)
    """
    config = load_config()
    feishu = config["feishu"]
    fields = config["fields"]
    
    token = get_tenant_access_token(feishu["app_id"], feishu["app_secret"])
    
    url = "https://open.feishu.cn/open-apis/bitable/v1/apps/{}/tables/{}/records/{}".format(
        feishu["app_token"], feishu["table_id"], record_id
    )
    
    headers = {
        "Authorization": "Bearer {}".format(token),
        "Content-Type": "application/json; charset=utf-8"
    }
    
    # URL 字段需要对象格式: {"text": "显示文字", "link": "URL"}
    payload = {
        "fields": {
            fields["status_field"]: fields["new_status"],
            fields["script_link_field"]: {
                "text": "点击查看脚本",
                "link": script_link
            }
        }
    }
    
    resp = requests.put(url, headers=headers, json=payload)
    data = resp.json()
    
    if data.get("code") != 0:
        # 如果报错，尝试只更新状态
        print(f"⚠️ 完整更新失败，尝试只更新状态: {data.get('msg')}")
        
        payload_status_only = {
            "fields": {
                fields["status_field"]: fields["new_status"]
            }
        }
        
        resp2 = requests.put(url, headers=headers, json=payload_status_only)
        data2 = resp2.json()
        
        if data2.get("code") != 0:
            raise Exception(f"更新记录失败: {data2.get('msg')}")
        
        print("✅ 仅状态更新成功")
        return True
    
    return True

def update_record_status_only(record_id, new_status):
    """只更新状态"""
    config = load_config()
    feishu = config["feishu"]
    fields = config["fields"]
    
    token = get_tenant_access_token(feishu["app_id"], feishu["app_secret"])
    
    url = "https://open.feishu.cn/open-apis/bitable/v1/apps/{}/tables/{}/records/{}".format(
        feishu["app_token"], feishu["table_id"], record_id
    )
    
    headers = {
        "Authorization": "Bearer {}".format(token),
        "Content-Type": "application/json; charset=utf-8"
    }
    
    payload = {
        "fields": {
            fields["status_field"]: new_status
        }
    }
    
    resp = requests.put(url, headers=headers, json=payload)
    data = resp.json()
    
    if data.get("code") != 0:
        raise Exception(f"更新状态失败: {data.get('msg')}")
    
    return True

if __name__ == "__main__":
    # 测试
    import time
    timestamp = str(int(time.time()))
    
    # 先更新状态
    try:
        # 这里用测试 record_id
        update_record_status("test_record_id", f"https://test.feishu.cn/docx/{timestamp}")
        print("更新成功")
    except Exception as e:
        print(f"更新失败: {e}")
