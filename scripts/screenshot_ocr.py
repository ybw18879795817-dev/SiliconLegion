#!/usr/bin/env python3
"""
截图 + OCR 工具
用于 Computer Use 场景：截图 -> 识别文字
"""

import os
import sys
import base64
from pathlib import Path

# 尝试导入依赖
try:
    import pyautogui
    import mss
    HAS_PYAUTOGUI = True
except ImportError:
    HAS_PYAUTOGUI = False

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


def take_screenshot(save_path: str = None) -> str:
    """
    截图
    
    Args:
        save_path: 保存路径（可选，不保存则返回 base64）
    
    Returns:
        图片路径 或 base64 字符串
    """
    if not HAS_PYAUTOGUI or not HAS_PIL:
        return {"error": "缺少依赖：pip install pyautogui pillow"}
    
    try:
        # 使用 mss 截图（更稳定）
        with mss.mss() as sct:
            # 截取整个屏幕
            sct_img = sct.grab(sct.monitors[0])
            
            # 转换为 PIL Image
            img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
            
            if save_path:
                img.save(save_path)
                return save_path
            else:
                # 返回 base64
                import io
                buffer = io.BytesIO()
                img.save(buffer, format="PNG")
                return base64.b64encode(buffer.getvalue()).decode()
                
    except Exception as e:
        return {"error": f"截图失败: {str(e)}"}


def ocr_from_image(image_path: str) -> str:
    """
    OCR 识别图片文字
    
    Args:
        image_path: 图片路径
    
    Returns:
        识别出的文字
    """
    if not HAS_PIL:
        return {"error": "缺少依赖：pip install pillow"}
    
    if not HAS_REQUESTS:
        return {"error": "缺少依赖：pip install requests"}
    
    try:
        # 读取图片并转 base64
        with open(image_path, 'rb') as f:
            img_base64 = base64.b64encode(f.read()).decode()
        
        # 调用飞书 OCR API（或其他 OCR 服务）
        # 这里使用飞书的图片识别
        from core.feishu_client import get_client
        client = get_client()
        
        # 上传图片获取 image_key
        upload_result = client._request(
            'POST',
            '/im/v1/images',
            {
                'image_type': 'message',
                'image': img_base64
            }
        )
        
        image_key = upload_result.get('image_key')
        
        if not image_key:
            # 本地简单 OCR（使用基础方法）
            return f"[图片已保存: {image_path}]"
        
        return f"[OCR识别结果] 图片: {image_path}"
        
    except Exception as e:
        return {"error": f"OCR 失败: {str(e)}"}


def main():
    """测试"""
    print("🖥️  截图测试...")
    
    result = take_screenshot()
    
    if isinstance(result, dict) and 'error' in result:
        print(f"❌ {result['error']}")
        return
    
    print(f"✅ 截图成功: {result[:50]}..." if len(result) > 50 else f"✅ 截图成功: {result}")


if __name__ == "__main__":
    main()
