#!/usr/bin/env python3
"""
交互点1：检查头条登录状态

检测 .user-icon 元素是否存在且包含用户昵称。
登录后 HTML 结构：.user-icon > a > img + span(昵称)
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import human_delay, remove_zero_width_chars, log, save_debug_screenshot


def check_login_status(page):
    """
    检查头条是否已登录

    Args:
        page: Playwright Page 对象

    Returns:
        dict: {
            'logged_in': bool,
            'message': str,
            'nickname': str (可选)
        }
    """
    log.info("🔍 检查登录状态...")

    # 等待页面加载
    human_delay(1, 2)

    # 检查登录标识：.user-icon 存在且包含 span（昵称）
    try:
        user_icon = page.locator('.user-icon').first
        if user_icon.count() > 0 and user_icon.is_visible(timeout=3000):
            log.info("✅ 找到登录标识: .user-icon")

            # 尝试获取昵称
            nickname = None
            try:
                nickname_el = page.locator('.user-icon span').first
                if nickname_el.count() > 0:
                    raw_nickname = nickname_el.inner_text(timeout=2000)
                    nickname = remove_zero_width_chars(raw_nickname)
            except Exception as e:
                log.warning(f"⚠️ 获取昵称失败: {str(e)}")

            if nickname:
                return {
                    'logged_in': True,
                    'message': f'已登录，账号：{nickname}',
                    'nickname': nickname
                }
            else:
                return {
                    'logged_in': True,
                    'message': '已登录（未获取到昵称）',
                    'nickname': None
                }
    except Exception as e:
        log.warning(f"⚠️ 检测登录标识异常: {str(e)}")

    # 未找到登录标识
    log.warning("⚠️ 未找到 .user-icon，判定为未登录")
    save_debug_screenshot(page, "not_logged_in")

    return {
        'logged_in': False,
        'message': '未检测到登录状态，请先在浏览器中登录头条'
    }
