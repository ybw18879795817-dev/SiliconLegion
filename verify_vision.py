#!/usr/bin/env python3
# verify_vision.py - 最终验证
# 测试视觉功能，不执行点击操作

import sys
sys.path.insert(0, '/Users/darwindylan1haoji/SiliconLegion/src/infrastructure/computer_use')

from vision import capture_screen, recognize_text

print("=" * 50)
print("Computer Use Vision Verification")
print("=" * 50)

# 1. 测试截图
print("\n[1] Testing capture_screen()...")
try:
    img = capture_screen()
    print(f"    ✅ Screenshot captured: {img.size}")
except Exception as e:
    print(f"    ❌ Error: {e}")
    sys.exit(1)

# 2. 测试 OCR
print("\n[2] Testing recognize_text()...")
try:
    text = recognize_text(img)
    preview = text[:50] if text else "(empty)"
    print(f"    ✅ OCR result: {preview}...")
except Exception as e:
    print(f"    ❌ Error: {e}")

print("\n" + "=" * 50)
print("Verification Complete!")
print("Note: No click actions performed.")
print("=" * 50)
