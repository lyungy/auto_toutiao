#!/usr/bin/env python3
"""
占位：封面图上传模块

TODO: 待确认封面图上传方式后实现
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import log


def upload_cover(page, cover_path):
    """
    上传封面图

    Args:
        page: Playwright Page 对象
        cover_path: 封面图片路径

    Returns:
        bool: 是否成功
    """
    log.warning("⚠️ 封面图上传功能尚未实现（TODO）")
    return False
