#!/usr/bin/env python3
"""
交互点1：检查头条登录状态

检测策略（多条件，任一命中即已登录）：
  1. .user-icon span 有昵称文本（用户提供的 HTML 结构）
  2. 存在"发布作品"按钮（仅登录后显示）
  3. 存在"退出登录"链接（仅登录后显示）
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import human_delay, remove_zero_width_chars, log, save_debug_screenshot


def check_login_status(page):
    """
    检查头条是否已登录

    用 JS 检测多个登录标识，任一命中即判定已登录。
    """
    log.info("🔍 检查登录状态...")

    try:
        page.wait_for_load_state('domcontentloaded', timeout=8000)
    except Exception:
        pass
    human_delay(2, 3)

    log.info(f"🌐 当前 URL: {page.url}")

    for attempt in range(1, 4):
        try:
            result = page.evaluate("""() => {
                // 条件1: .user-icon span 有昵称
                const span = document.querySelector('.user-icon span');
                if (span && span.textContent.trim()) {
                    return { login: true, method: 'user-icon-span', nickname: span.textContent.trim() };
                }

                // 条件2: 存在"发布作品"按钮（aria-label）
                const pubBtn = document.querySelector('[aria-label="发布作品"], .publisher-icon');
                if (pubBtn) {
                    // 尝试从按钮内的 img alt 获取昵称
                    const img = pubBtn.querySelector('img');
                    const nickname = img ? img.alt : null;
                    return { login: true, method: 'publish-btn', nickname: nickname };
                }

                // 条件3: 存在"退出登录"链接
                const logout = document.querySelector('a[href*="logout"], a:has(> span)');
                if (logout && logout.textContent.includes('退出')) {
                    return { login: true, method: 'logout-link', nickname: null };
                }

                // 条件4: 检查页面中是否有用户名文字（从右侧面板）
                const userInfo = document.querySelector('.user-name, [class*="user-nick"], [class*="nickname"]');
                if (userInfo && userInfo.textContent.trim()) {
                    return { login: true, method: 'user-info', nickname: userInfo.textContent.trim() };
                }

                return { login: false, method: null, nickname: null };
            }""")

            log.info(f"  检测结果 (第{attempt}次): method={result.get('method')}, nickname={result.get('nickname')}")

            if result['login']:
                nickname = remove_zero_width_chars(result['nickname']) if result['nickname'] else None
                msg = f'已登录，账号：{nickname}' if nickname else f'已登录（检测方式: {result["method"]}）'
                log.info(f"✅ {msg}")
                return {'logged_in': True, 'message': msg, 'nickname': nickname}

        except Exception as e:
            log.warning(f"⚠️ 第{attempt}次检测异常: {str(e)}")

        if attempt < 3:
            log.info("⏳ 等待 2s 后重试...")
            human_delay(2, 2)

    log.warning("⚠️ 判定为未登录")
    save_debug_screenshot(page, "not_logged_in")

    return {
        'logged_in': False,
        'message': '未检测到登录状态，请先在浏览器中登录头条'
    }
