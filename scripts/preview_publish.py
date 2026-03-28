#!/usr/bin/env python3
"""
预览并发布功能

关键发现：点击【预览并发布】会打开新标签页（blob URL），不是同页面 iframe。
需要用 expect_page 监听新 tab，然后在新 tab 中操作。

流程：
  1. expect_page 监听 → 点击【预览并发布】→ 获取新 tab
  2. --preview: 在新 tab 模拟滚动阅读 → 点击【返回编辑】
  3. --publish: 先预览 → 点击【确认发布】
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
    context = page.context

    # Step 1: 监听新 tab 并点击【预览并发布】
    log.info("🔍 查找【预览并发布】按钮...")
    preview_page = _click_preview_and_get_new_tab(page, context)
    if not preview_page:
        return False

    # Step 2: 模拟滚动阅读
    if need_preview or need_publish:
        log.info("📖 模拟滚动阅读预览...")
        _scroll_preview(preview_page)
        human_delay(1, 2)

    # Step 3: 根据参数决定下一步
    if need_publish:
        log.info("🚀 点击【确认发布】...")
        if not _click_button(preview_page, ['确认发布']):
            return False
        log.info("✅ 文章发布成功！")
    elif need_preview:
        log.info("🔙 点击【返回编辑】...")
        if not _click_button(preview_page, ['返回编辑']):
            return False
        log.info("✅ 已返回编辑页面")

    human_delay(1, 2)
    return True


def _click_preview_and_get_new_tab(page, context):
    """
    点击【预览并发布】并获取新打开的标签页
    """
    original_pages = set(context.pages)

    # 优先用 React onClick（Playwright click 可能不触发 React 事件）
    log.info("🖱️ 点击【预览并发布】...")
    new_page = None

    try:
        with context.expect_page(timeout=15000) as new_page_info:
            # React onClick
            page.evaluate("""() => {
                const btn = document.querySelector('button.publish-btn-last');
                if (!btn) return;
                const key = Object.keys(btn).find(k => k.startsWith('__reactEventHandlers'));
                if (key && btn[key] && btn[key].onClick) {
                    btn[key].onClick({
                        type: 'click',
                        target: btn,
                        currentTarget: btn,
                        preventDefault: () => {},
                        stopPropagation: () => {}
                    });
                }
            }""")

        new_page = new_page_info.value
        log.info(f"✅ 捕获预览新 tab: {new_page.url[:80]}")
    except Exception as e:
        log.warning(f"⚠️ expect_page 失败: {e}")

    # 备用方案：扫描新 tab
    if not new_page:
        log.info("🔍 扫描标签页寻找预览页面...")
        for p in reversed(context.pages):
            if p not in original_pages:
                new_page = p
                log.info(f"✅ 找到新 tab: {p.url[:80]}")
                break

    if not new_page:
        log.error("❌ 未找到预览标签页")
        save_debug_screenshot(page, "no_preview_tab")
        return None

    # 切换到预览 tab
    new_page.bring_to_front()
    human_delay(2, 3)

    try:
        new_page.wait_for_load_state('domcontentloaded', timeout=10000)
    except Exception:
        pass

    human_delay(2, 3)
    return new_page


def _scroll_preview(page):
    """
    在预览页面中模拟人类滚动阅读
    预览页面可能是普通页面或 blob URL
    """
    log.info("  📜 滚动阅读...")

    try:
        scroll_height = page.evaluate("document.body ? document.body.scrollHeight : 0")
        log.info(f"  内容高度: {scroll_height}px")

        if scroll_height <= 0:
            log.warning("⚠️ 内容高度为 0，跳过滚动")
            return

        current = 0
        step = random.randint(200, 400)
        while current < scroll_height:
            scroll_to = min(current + step, scroll_height)
            page.evaluate(f"window.scrollTo(0, {scroll_to})")
            current = scroll_to
            time.sleep(random.uniform(0.5, 2.0))
            step = random.randint(200, 400)

        log.info(f"  ✅ 滚动完成，共 {scroll_height}px")
    except Exception as e:
        log.warning(f"⚠️ 滚动异常: {e}")


def _click_button(page, texts):
    """在页面中查找并点击指定文本的按钮"""
    for text in texts:
        selectors = [
            f'button:has-text("{text}")',
            f'a:has-text("{text}")',
        ]
        for sel in selectors:
            try:
                btn = page.locator(sel).first
                if btn.count() > 0 and btn.is_visible(timeout=3000):
                    btn.click()
                    log.info(f"✅ 已点击: {text}")
                    return True
            except Exception:
                continue

    log.error(f"❌ 未找到按钮: {texts}")
    save_debug_screenshot(page, f"btn_{'_'.join(texts)}_not_found")
    return False
