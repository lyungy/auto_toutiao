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

    登录后 HTML：
      <div class="user-icon">
        <a ...><img ... alt="昵称"><span>昵称</span></a>
      </div>

    Args:
        page: Playwright Page 对象

    Returns:
        dict: { 'logged_in': bool, 'message': str, 'nickname': str }
    """
    log.info("🔍 检查登录状态...")

    # 等待页面 DOM 加载完成
    try:
        page.wait_for_load_state('domcontentloaded', timeout=8000)
    except Exception:
        pass
    human_delay(2, 3)

    log.info(f"🌐 当前 URL: {page.url}")

    # 多次重试查找 .user-icon（头条 JS 渲染可能有延迟）
    for attempt in range(1, 4):
        try:
            user_icon = page.locator('.user-icon').first
            if user_icon.count() > 0 and user_icon.is_visible(timeout=5000):
                log.info(f"✅ 找到登录标识: .user-icon（第{attempt}次尝试）")

                # 尝试获取昵称
                nickname = None
                try:
                    nickname_el = page.locator('.user-icon span').first
                    if nickname_el.count() > 0:
                        raw_nickname = nickname_el.inner_text(timeout=3000)
                        nickname = remove_zero_width_chars(raw_nickname)
                except Exception as e:
                    log.warning(f"⚠️ 获取昵称失败: {str(e)}")

                msg = f'已登录，账号：{nickname}' if nickname else '已登录（未获取到昵称）'
                return {'logged_in': True, 'message': msg, 'nickname': nickname}
        except Exception as e:
            log.warning(f"⚠️ 第{attempt}次检测异常: {str(e)}")

        if attempt < 3:
            log.info(f"⏳ 等待 2s 后重试...")
            human_delay(2, 2)

    # 未找到登录标识
    log.warning("⚠️ 3 次尝试均未找到 .user-icon，判定为未登录")
    save_debug_screenshot(page, "not_logged_in")

    return {
        'logged_in': False,
        'message': '未检测到登录状态，请先在浏览器中登录头条'
    }
