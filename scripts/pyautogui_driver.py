#!/usr/bin/env python3
"""
PyAutoGUI 驱动
用于 Computer Use 场景：鼠标/键盘自动化
"""

import sys
import time
from pathlib import Path

# 添加 SiliconLegion 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import pyautogui
    import pytesseract
    HAS_PYAUTOGUI = True
except ImportError:
    HAS_PYAUTOGUI = False


class AutoDriver:
    """自动化驾驶舱"""
    
    def __init__(self):
        if not HAS_PYAUTOGUI:
            print("⚠️ PyAutoGUI 未安装")
            return
        
        # 安全设置
        pyautogui.FAILSAFE = True  # 移到角落终止
        pyautogui.PAUSE = 0.5      # 每次操作间隔
    
    def move_to(self, x: int, y: int, duration: float = 0.5):
        """移动鼠标"""
        pyautogui.moveTo(x, y, duration=duration)
    
    def click(self, x: int = None, y: int = None, clicks: int = 1):
        """点击"""
        pyautogui.click(x=x, y=y, clicks=clicks)
    
    def double_click(self, x: int = None, y: int = None):
        """双击"""
        pyautogui.doubleClick(x=x, y=y)
    
    def right_click(self, x: int = None, y: int = None):
        """右键点击"""
        pyautogui.rightClick(x=x, y=y)
    
    def type_text(self, text: str, interval: float = 0.1):
        """输入文字"""
        pyautogui.write(text, interval=interval)
    
    def press_key(self, key: str):
        """按键盘"""
        pyautogui.press(key)
    
    def hotkey(self, *keys):
        """组合键"""
        pyautogui.hotkey(*keys)
    
    def scroll(self, clicks: int):
        """滚动"""
        pyautogui.scroll(clicks)
    
    def get_screen_size(self):
        """获取屏幕尺寸"""
        return pyautogui.size()
    
    def locate_on_screen(self, image_path: str) -> tuple:
        """在屏幕上定位图片"""
        try:
            return pyautogui.locateOnScreen(image_path)
        except Exception as e:
            print(f"定位失败: {e}")
            return None
    
    def screenshot(self, region: tuple = None):
        """截图"""
        return pyautogui.screenshot(region=region)


def open_app(app_name: str):
    """打开应用"""
    if sys.platform == "darwin":
        pyautogui.hotkey("command", "space")  # Spotlight
        time.sleep(0.5)
        pyautogui.write(app_name)
        time.sleep(0.5)
        pyautogui.press("enter")
    else:
        print(f"⚠️ 仅支持 macOS，当前平台: {sys.platform}")


def close_app():
    """关闭当前应用"""
    if sys.platform == "darwin":
        pyautogui.hotkey("command", "q")
    else:
        pyautogui.hotkey("alt", "f4")


def main():
    """测试"""
    print("🖥️  PyAutoGUI 测试...")
    
    if not HAS_PYAUTOGUI:
        print("❌ 请安装: pip install pyautogui pytesseract")
        return
    
    driver = AutoDriver()
    size = driver.get_screen_size()
    print(f"✅ 屏幕尺寸: {size}")
    print("✅ PyAutoGUI 已就绪")


if __name__ == "__main__":
    main()
