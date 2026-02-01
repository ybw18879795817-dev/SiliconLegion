# driver.py - 动作单元
# 封装鼠标键盘控制，实现自动化操作

import pyautogui
import time
import sys

# 添加父目录路径，导入 vision 模块
sys.path.insert(0, '/Users/darwindylan1haoji/SiliconLegion/src/infrastructure/computer_use')
from vision import find_text_coordinates, capture_screen

# 安全保护：鼠标甩到左上角强制停止
pyautogui.FAILSAFE = True


def click_at(x, y):
    """
    在指定坐标点击
    
    Args:
        x: X 坐标
        y: Y 坐标
    """
    pyautogui.click(x, y)


def get_mouse_position():
    """
    获取当前鼠标位置
    
    Returns:
        tuple: (x, y)
    """
    return pyautogui.position()


def type(text):
    """
    输入文字
    
    Args:
        text: 要输入的文字
    """
    pyautogui.write(text)


def click_text(text, double_click=False):
    """
    根据文字内容查找位置并点击
    
    Args:
        text: 要点击的目标文字
        double_click: 是否双击，默认为 False
    
    Returns:
        bool: 成功返回 True，失败返回 False
    """
    # 查找文字坐标
    coords = find_text_coordinates(text)
    
    if coords is None:
        print(f"❌ 未找到目标: '{text}'")
        return False
    
    x, y = coords
    print(f"✅ 找到 '{text}' at ({x}, {y})")
    
    # 执行点击
    if double_click:
        pyautogui.doubleClick(x, y)
    else:
        pyautogui.click(x, y)
    
    return True


if __name__ == "__main__":
    # 测试
    print("=== Driver Module Test ===")
    print(f"FAILSAFE enabled: {pyautogui.FAILSAFE}")
    pos = pyautogui.position()
    print(f"Mouse position: {pos}")
    print("Driver ready.")
