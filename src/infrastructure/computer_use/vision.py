# vision.py - 视觉单元
# 封装 OCR 和屏幕截图，实现文字识别和坐标定位

import pytesseract
from PIL import Image
import mss
import mss.tools
import os
import sys

# 配置 tesseract 路径
TESSERACT_CMD = "/opt/homebrew/bin/tesseract"
pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD


def is_display_available():
    """
    检查是否有可用显示器
    
    Returns:
        bool: 有显示器返回 True（headless 模式返回 False）
    """
    # 检测是否在 headless 模式下运行
    if os.environ.get('DISPLAY') is None and sys.platform != 'darwin':
        return False
    # macOS 下检查是否有显示器连接
    try:
        with mss.mss() as sct:
            return len(sct.monitors) > 1 or sct.monitors[0]['width'] > 0
    except Exception:
        return False


def get_screen_size():
    """
    获取屏幕分辨率
    
    Returns:
        tuple: (width, height)
    """
    with mss.mss() as sct:
        monitor = sct.monitors[0]
        return (monitor['width'], monitor['height'])


def capture_screen():
    """
    截取当前屏幕，返回 PIL Image 对象
    
    Returns:
        PIL.Image: 屏幕截图
    """
    with mss.mss() as sct:
        # 获取主显示器
        monitor = sct.monitors[0]
        sct_img = sct.grab(monitor)
        # 转换为 PIL Image
        img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
        return img


def recognize_text(image=None):
    """
    对传入的图片（或当前屏幕）进行 OCR 识别，返回字符串
    
    Args:
        image: PIL Image 对象，默认为当前屏幕
    
    Returns:
        str: 识别的文字内容
    """
    if image is None:
        image = capture_screen()
    text = pytesseract.image_to_string(image)
    return text.strip()


def find_text_coordinates(target_text, image=None, fuzzy=True):
    """
    在屏幕截图中查找指定文字，返回文字包围盒的中心点坐标
    
    Args:
        target_text: 要查找的目标文字
        image: PIL Image 对象，默认为当前屏幕
        fuzzy: 是否使用模糊匹配（忽略大小写和空格）
    
    Returns:
        tuple: 成功返回 (x, y) 中心点坐标，失败返回 None
    """
    if image is None:
        image = capture_screen()
    
    # 使用 image_to_data 获取详细 OCR 结果
    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    
    n_boxes = len(data['level'])
    
    for i in range(n_boxes):
        text = data['text'][i].strip()
        if not text:
            continue
        
        # 匹配逻辑
        if fuzzy:
            # 模糊匹配：忽略大小写和空格
            match_target = target_text.lower().replace(' ', '')
            match_text = text.lower().replace(' ', '')
            matched = match_target in match_text or match_text in match_target
        else:
            # 精确匹配
            matched = text == target_text
        
        if matched:
            # 计算包围盒中心点
            x = data['left'][i]
            y = data['top'][i]
            w = data['width'][i]
            h = data['height'][i]
            center_x = x + w // 2
            center_y = y + h // 2
            return (center_x, center_y)
    
    return None


def recognize_with_coordinates(image=None):
    """
    获取屏幕上所有文字及其坐标
    
    Args:
        image: PIL Image 对象，默认为当前屏幕
    
    Returns:
        list: 每个元素为 {'text': str, 'x': int, 'y': int, 'w': int, 'h': int}
    """
    if image is None:
        image = capture_screen()
    
    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    n_boxes = len(data['level'])
    
    results = []
    for i in range(n_boxes):
        text = data['text'][i].strip()
        if text:
            results.append({
                'text': text,
                'x': data['left'][i],
                'y': data['top'][i],
                'w': data['width'][i],
                'h': data['height'][i]
            })
    
    return results


if __name__ == "__main__":
    # 测试
    print("=== Vision Module Test ===")
    try:
        img = capture_screen()
        print(f"Screenshot size: {img.size}")
        
        # 测试坐标查找
        coords = find_text_coordinates("Chrome")
        if coords:
            print(f"Found 'Chrome' at: {coords}")
        else:
            print("'Chrome' not found on screen")
        
        print("OCR ready.")
    except Exception as e:
        print(f"Error: {e}")
