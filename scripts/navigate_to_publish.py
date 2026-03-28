#!/usr/bin/env python3
"""
交互点2：点击【发布作品】，进入发布页面

流程：
  1. 在头条首页找到【发布作品】按钮并点击
  2. 监听新标签页打开（发布页面）
  3. 动态取最新的发布页面 tab（防止校验机制导致多开）
  4. 切换到新 tab，等待页面加载
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import (
    human_delay,
    human_mouse_move_to_element,
    human_drift,
    remove_zero_width_chars,
    save_debug_screenshot,
    TOUTIAO_PUBLISH_URL_PREFIX,
    log,
)


def is_publish_page_url(url):
    """判断 URL 是否是头条发布页面"""
    return TOUTIAO_PUBLISH_URL_PREFIX in url


def navigate_to_publish(page):
    """
    从头条首页导航到发布页面

    Args:
        page: Playwright Page 对象

    Returns:
        tuple: (success: bool, new_page: Page or None)
    """
    log.info("🧭 开始导航到发布页面...")

    # ========== Step 1: 找到【发布作品】按钮 ==========
    log.info("🔍 查找【发布作品】按钮...")

    publish_btn = _find_publish_button(page)
    if not publish_btn:
        log.error("❌ 未找到【发布作品】按钮")
        save_debug_screenshot(page, "publish_btn_not_found")
        return False, None

    human_mouse_move_to_element(page, publish_btn)
    human_delay(0.3, 0.6)

    # ========== Step 2: 点击并监听新 tab ==========
    return _click_and_get_new_tab(page, publish_btn)


def _find_publish_button(page):
    """查找【发布作品】按钮"""
    # 优先：文本精确匹配
    selectors = [
        'a:has-text("发布作品")',
        'button:has-text("发布作品")',
        'div:has-text("发布作品")',
    ]
    for sel in selectors:
        try:
            el = page.locator(sel).first
            if el.count() > 0 and el.is_visible(timeout=2000):
                text = remove_zero_width_chars(el.inner_text(timeout=1000))
                if '发布作品' in text:
                    return el
        except Exception:
            continue

    # 降级：遍历顶部导航元素
    try:
        elements = page.locator('header a, nav a, .ttp-header a')
        for i in range(min(elements.count(), 20)):
            el = elements.nth(i)
            try:
                text = remove_zero_width_chars(el.inner_text(timeout=500))
                if '发布' in text:
                    return el
            except Exception:
                continue
    except Exception:
        pass

    return None


def _click_and_get_new_tab(page, element):
    """
    点击元素并获取新打开的标签页

    策略：监听 context 上的新 page 事件，取最新打开的发布页面。
    """
    context = page.context
    original_pages = set(context.pages)

    log.info("🖱️ 点击【发布作品】，监听新标签页...")

    new_page = None

    # 主方案：expect_page
    try:
        with context.expect_page(timeout=15000) as new_page_info:
            element.click()

        new_page = new_page_info.value
        log.info(f"✅ 捕获新标签页: {new_page.url}")
        human_delay(3, 5)
    except Exception as e:
        log.warning(f"⚠️ expect_page 失败: {e}")

    # 备用方案：扫描所有标签页，取最新的发布页面
    if not new_page:
        log.info("🔍 扫描标签页寻找发布页面...")
        current_pages = context.pages
        # 取不在原始列表中的新页面，或 URL 匹配发布页面
        for p in reversed(current_pages):  # 最新的在最后
            if p not in original_pages or is_publish_page_url(p.url):
                if is_publish_page_url(p.url):
                    new_page = p
                    log.info(f"✅ 找到发布页面: {p.url}")
                    break

    if not new_page:
        log.error("❌ 未找到发布页面标签页")
        save_debug_screenshot(page, "no_publish_tab")
        return False, None

    # 切换到发布页面 tab
    new_page.bring_to_front()
    human_delay(1.5, 2.5)
    log.info(f"✅ 已切换到: {new_page.url}")

    # 等待页面加载
    try:
        new_page.wait_for_load_state('domcontentloaded', timeout=8000)
    except Exception:
        pass

    human_delay(2, 3)
    return True, new_page
