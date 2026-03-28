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

    流程：
      1. 悬停【发布作品】按钮 → 下拉菜单展开
      2. 点击【写文章】→ 新tab打开发布页面
      3. 监听新tab，取最新发布页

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

    # ========== Step 2: 悬停展开下拉菜单 ==========
    human_mouse_move_to_element(page, publish_btn)
    human_delay(0.3, 0.6)

    publish_btn.hover()
    log.info("✅ 已悬停【发布作品】")
    # 等待下拉菜单展开
    human_delay(0.6, 1.0)

    # ========== Step 3: 点击【写文章】 ==========
    write_article = _find_write_article(page)
    if not write_article:
        log.error("❌ 未找到【写文章】入口")
        save_debug_screenshot(page, "write_article_not_found")
        return False, None

    human_mouse_move_to_element(page, write_article)
    human_delay(0.3, 0.6)

    # ========== Step 4: 点击并监听新 tab ==========
    return _click_and_get_new_tab(page, write_article)


def _find_publish_button(page):
    """
    查找【发布作品】按钮

    HTML 结构：
      <div aria-label="发布作品" class="publisher-icon" role="button">
        <a rel="nofollow">发布作品</a>
        <div class="publish-list">
          <a role="menuitem">写文章</a>
          ...
        </div>
      </div>

    选择器：.publisher-icon[aria-label="发布作品"]
    """
    selectors = [
        '.publisher-icon[aria-label="发布作品"]',
        '.publisher-icon',
    ]
    for sel in selectors:
        try:
            el = page.locator(sel).first
            if el.count() > 0 and el.is_visible(timeout=2000):
                log.info(f"✅ 找到发布作品按钮: {sel}")
                return el
        except Exception:
            continue

    log.error("❌ 未找到发布作品按钮")
    return None


def _find_write_article(page):
    """
    查找下拉菜单中的【写文章】

    HTML：<div class="publish-list"><a role="menuitem">写文章</a></div>

    注意：下拉菜单用 CSS 动画控制显示，Playwright is_visible 可能返回 False。
    用 JS querySelectorAll 查找，绕过可见性检查。
    """
    # 优先：JS 直接查 DOM（不依赖可见性）
    try:
        el = page.evaluate("""() => {
            const links = document.querySelectorAll('.publish-list a, [role="menuitem"]');
            for (const link of links) {
                if (link.textContent.trim() === '写文章') {
                    return link;
                }
            }
            return null;
        }""")
        if el:
            log.info("✅ 找到写文章入口 (JS)")
            return page.locator('.publish-list a:has-text("写文章"), [role="menuitem"]:has-text("写文章")').first
    except Exception:
        pass

    # 降级：Playwright locator + force
    selectors = [
        '.publish-list a:has-text("写文章")',
        '[role="menuitem"]:has-text("写文章")',
    ]
    for sel in selectors:
        try:
            el = page.locator(sel).first
            if el.count() > 0:
                log.info(f"✅ 找到写文章入口: {sel}")
                return el
        except Exception:
            continue

    log.error("❌ 未找到写文章入口")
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

    # 主方案：expect_page + JS click（完全绕过 Playwright 可见性检查）
    try:
        with context.expect_page(timeout=15000) as new_page_info:
            page.evaluate("""() => {
                const links = document.querySelectorAll('.publish-list a, [role="menuitem"]');
                for (const link of links) {
                    if (link.textContent.trim() === '写文章') {
                        link.click();
                        return true;
                    }
                }
                return false;
            }""")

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
