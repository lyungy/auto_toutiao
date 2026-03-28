#!/usr/bin/env python3
"""
预览并发布功能

流程：
  1. 点击【预览并发布】→ 弹出预览浮层
  2. --preview: 模拟人类滚动阅读 → 点击【返回编辑】
  3. --publish: 先预览滚动 → 点击【确认发布】

HTML：
  预览按钮: button.publish-btn-last → span "预览并发布"
  预览 iframe: .preview-article-article iframe
  返回编辑: button[data-e2e="previewBack-btn"] / button:has-text("返回编辑")
  确认发布: button[data-e2e="previewPublish-btn"] / button:has-text("确认发布")
"""

import sys
import os
import time
import random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import human_delay, human_mouse_move_to_element, save_debug_screenshot, log


def preview_and_publish(page, need_preview=False, need_publish=False):
    """
    预览并发布

    Args:
        page: Playwright Page 对象
        need_preview: 是否预览（模拟滚动阅读）
        need_publish: 是否发布

    Returns:
        bool: 是否成功
    """
    if not need_preview and not need_publish:
        return True

    log.info("👁️ 开始预览流程...")

    # Step 1: 点击【预览并发布】（React onClick）
    log.info("🔍 点击【预览并发布】...")
    result = page.evaluate("""() => {
        const btn = document.querySelector('button.publish-btn-last');
        if (!btn) return 'button not found';
        const key = Object.keys(btn).find(k => k.startsWith('__reactEventHandlers'));
        if (key && btn[key] && btn[key].onClick) {
            btn[key].onClick({
                type: 'click',
                target: btn,
                currentTarget: btn,
                preventDefault: () => {},
                stopPropagation: () => {}
            });
            return 'ok';
        }
        btn.click();
        return 'fallback click';
    }""")
    log.info(f"  点击结果: {result}")

    # 等待预览浮层加载
    human_delay(3, 5)

    # Step 2: 模拟人类滚动阅读
    if need_preview or need_publish:
        log.info("📖 模拟滚动阅读预览...")
        _scroll_preview(page)
        human_delay(1, 2)

    # Step 3: 根据参数决定下一步
    if need_publish:
        log.info("🚀 点击【确认发布】...")
        if not _click_confirm_publish(page):
            return False
        log.info("✅ 文章发布成功！")
    elif need_preview:
        log.info("🔙 点击【返回编辑】...")
        if not _click_back(page):
            return False
        log.info("✅ 已返回编辑页面")

    human_delay(1, 2)
    return True


def _scroll_preview(page):
    """
    在预览 iframe 中模拟人类滚动阅读
    """
    log.info("  📜 在预览 iframe 中滚动...")

    try:
        # 获取 iframe ElementHandle → content_frame
        iframe_el = page.locator('.preview-article-article iframe, .preview-article-wrapper iframe').first
        if iframe_el.count() == 0:
            log.warning("⚠️ 未找到预览 iframe")
            return

        handle = iframe_el.element_handle(timeout=5000)
        if not handle:
            log.warning("⚠️ 无法获取 iframe element handle")
            return

        frame = handle.content_frame()
        if not frame:
            log.warning("⚠️ 无法获取 iframe 内容 frame")
            return

        # 等待 iframe 加载
        try:
            frame.wait_for_load_state('domcontentloaded', timeout=10000)
        except Exception:
            pass
        human_delay(2, 3)

        # 获取内容高度
        scroll_height = frame.evaluate("document.body ? document.body.scrollHeight : 0")
        log.info(f"  内容高度: {scroll_height}px")

        if scroll_height <= 0:
            log.warning("⚠️ iframe 内容高度为 0，跳过滚动")
            return

        # 分段滚动，模拟人类阅读行为
        current = 0
        step = random.randint(200, 400)
        while current < scroll_height:
            scroll_to = min(current + step, scroll_height)
            frame.evaluate(f"window.scrollTo(0, {scroll_to})")
            current = scroll_to
            time.sleep(random.uniform(0.5, 2.0))
            step = random.randint(200, 400)

        log.info(f"  ✅ 滚动完成，共 {scroll_height}px")
    except Exception as e:
        log.warning(f"⚠️ iframe 滚动异常: {e}")


def _click_back(page):
    """点击【返回编辑】"""
    selectors = [
        'button[data-e2e="previewBack-btn"]',
        'button:has-text("返回编辑")',
    ]
    for sel in selectors:
        try:
            btn = page.locator(sel).first
            if btn.count() > 0 and btn.is_visible(timeout=3000):
                btn.click()
                log.info(f"✅ 已点击返回编辑: {sel}")
                return True
        except Exception:
            continue

    log.error("❌ 未找到返回编辑按钮")
    save_debug_screenshot(page, "back_btn_not_found")
    return False


def _click_confirm_publish(page):
    """点击【确认发布】"""
    selectors = [
        'button[data-e2e="previewPublish-btn"]',
        'button:has-text("确认发布")',
    ]
    for sel in selectors:
        try:
            btn = page.locator(sel).first
            if btn.count() > 0 and btn.is_visible(timeout=3000):
                btn.click()
                log.info(f"✅ 已点击确认发布: {sel}")
                return True
        except Exception:
            continue

    log.error("❌ 未找到确认发布按钮")
    save_debug_screenshot(page, "publish_btn_not_found")
    return False
