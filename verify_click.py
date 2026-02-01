#!/usr/bin/env python3
# verify_click.py - 智能点击验证脚本
# 功能：在屏幕上查找文字并自动点击

import sys
import time

sys.path.insert(0, '/Users/darwindylan1haoji/SiliconLegion/src/infrastructure/computer_use')

from vision import capture_screen, recognize_text, find_text_coordinates
from driver import click, click_text

print("=" * 60)
print("Smart Click Verification")
print("=" * 60)

# 提示用户准备
print("\n📋 请在 5 秒内将包含目标文字的窗口置于前台...")
print("   建议：打开记事本，输入 'ClawBot'")
time.sleep(5)

# 1. 截图测试
print("\n[1] 截取屏幕...")
img = capture_screen()
print(f"   ✅ 截图尺寸: {img.size}")

# 2. OCR 测试
print("\n[2] 识别屏幕文字...")
text = recognize_text(img)
preview = text[:100] if text else "(空)"
print(f"   ✅ 识别到 {len(text)} 字符: {preview}...")

# 3. 查找文字坐标测试
print("\n[3] 查找 'ClawBot' 坐标...")
coords = find_text_coordinates("ClawBot")
if coords:
    print(f"   ✅ 找到 'ClawBot' at ({coords[0]}, {coords[1]})")
else:
    print("   ⚠️ 未找到 'ClawBot'（请确认屏幕上显示了该文字）")

# 4. 智能点击测试
print("\n[4] 测试 click_text() 函数...")
print("   提示: 请确保目标文字在屏幕上，然后按 Enter 继续...")
input()
success = click_text("ClawBot")
if success:
    print("   ✅ 点击成功！")
else:
    print("   ❌ 点击失败")

print("\n" + "=" * 60)
print("Verification Complete!")
print("=" * 60)
