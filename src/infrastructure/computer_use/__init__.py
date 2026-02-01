# __init__.py - Computer Use 模块
# 导出视觉单元和动作单元

from .vision import (
    capture_screen,
    recognize_text
)

from .driver import (
    click,
    type
)

__all__ = [
    'capture_screen',
    'recognize_text',
    'click',
    'type'
]

__version__ = '1.0.0'
