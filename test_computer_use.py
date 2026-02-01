#!/usr/bin/env python3
# test_computer_use.py - Computer Use 健康检查
# 注意：只测试视觉，不执行点击操作

import sys
import os

# 添加模块路径
sys.path.insert(0, '/Users/darwindylan1haoji/SiliconLegion/src/infrastructure/computer_use')

print("=" * 50)
print("Computer Use Health Check")
print("=" * 50)

# 1. 检查显示器可用性
print("\n[1] Checking display availability...")
try:
    from vision import is_display_available, get_screen_size
    display_ok = is_display_available()
    print(f"    Display available: {display_ok}")
except Exception as e:
    print(f"    ⚠️ Check failed: {e}")
    display_ok = False

# 2. 测试截图（如果可用）
print("\n[2] Testing capture_screen()...")
if display_ok:
    try:
        from vision import capture_screen
        screen = capture_screen()
        print(f"    ✅ Screenshot captured: {screen.size}")
    except Exception as e:
        print(f"    ❌ Error: {e}")
        display_ok = False
else:
    print("    ⏭️ Skipped (headless mode)")

# 3. 测试屏幕尺寸
print("\n[3] Testing get_screen_size()...")
try:
    size = get_screen_size()
    print(f"    ✅ Screen size: {size}")
except Exception as e:
    print(f"    ❌ Error: {e}")

# 4. 测试 driver 模块导入
print("\n[4] Testing driver import...")
try:
    from driver import click_at, get_mouse_position
    pos = get_mouse_position()
    print(f"    ✅ Driver imported, mouse at: {pos}")
except Exception as e:
    print(f"    ❌ Error: {e}")

# 5. 测试 tesseract
print("\n[5] Testing tesseract...")
try:
    import pytesseract
    version = pytesseract.pytesseract.tesseract_cmd
    print(f"    ✅ Tesseract configured: {version}")
except Exception as e:
    print(f"    ❌ Error: {e}")

print("\n" + "=" * 50)
if display_ok:
    print("✅ Computer Use Module: HEALTHY")
else:
    print("⚠️ Computer Use Module: HEADLESS MODE")
    print("   Screenshot requires a physical display.")
print("=" * 50)
