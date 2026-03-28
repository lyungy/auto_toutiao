#!/usr/bin/env python3
"""
交互点6：封面图上传

问题：document import 后 Playwright click 无法触发 React onClick。
方案：直接调用 React event handler。

流程：
  1. 滚动到封面区域
  2. 直接调用 React onClick handler → 创建 file input
  3. set_input_files 上传图片
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import human_delay, human_mouse_move_to_element, human_drift, save_debug_screenshot, log
import time
import random
import math


def upload_cover(page, cover_path):
    """上传封面图"""
    log.info("🖼️ 开始上传封面图...")

    if not os.path.exists(cover_path):
        log.error(f"❌ 封面文件不存在: {cover_path}")
        return False

    abs_path = os.path.abspath(cover_path)

    # Step 1: 滚动到封面区域（Python 控制的平滑滚动）
    log.info("🔍 滚动到封面区域...")
    target_info = page.evaluate("""() => {
        const el = document.querySelector('.article-cover-add');
        if (!el) return null;
        const rect = el.getBoundingClientRect();
        return { targetY: rect.top + window.scrollY - window.innerHeight / 3, startY: window.scrollY };
    }""")
    if target_info:
        start_y = target_info['startY']
        target_y = target_info['targetY']
        steps = 10
        for i in range(1, steps + 1):
            t = i / steps
            ease = 0.5 - 0.5 * math.cos(math.pi * t)
            pos = start_y + (target_y - start_y) * ease
            page.evaluate(f"window.scrollTo(0, {pos})")
            time.sleep(random.uniform(0.03, 0.06))
    human_delay(0.5, 1)

    # Step 2: 鼠标自然移动到封面区域
    log.info("🔍 触发封面上传（React onClick）...")
    try:
        add_btn = page.locator('.article-cover-add').first
        human_mouse_move_to_element(page, add_btn)
        human_delay(0.3, 0.6)
    except Exception:
        pass
    result = page.evaluate("""() => {
        const el = document.querySelector('.article-cover-add');
        if (!el) return 'element not found';

        // 找 React event handlers key
        const handlersKey = Object.keys(el).find(k => k.startsWith('__reactEventHandlers'));
        if (!handlersKey) return 'no react handlers key';

        const handlers = el[handlersKey];
        if (!handlers || !handlers.onClick) return 'no onClick handler';

        // 直接调用 React onClick
        handlers.onClick({
            type: 'click',
            target: el,
            currentTarget: el,
            preventDefault: () => {},
            stopPropagation: () => {},
            nativeEvent: new MouseEvent('click')
        });
        return 'ok';
    }""")
    log.info(f"  React onClick: {result}")

    if result != 'ok':
        log.warning(f"⚠️ React onClick 调用失败: {result}，尝试 Playwright click...")
        try:
            page.locator('.article-cover-add').first.click(timeout=5000)
        except Exception as e:
            log.warning(f"⚠️ Playwright click 也失败: {e}")

    human_delay(1, 2)

    # Step 3: 查找 file input
    log.info("🔍 查找 file input...")
    file_input = _find_file_input(page)
    if not file_input:
        log.error("❌ 未找到封面文件上传入口")
        save_debug_screenshot(page, "cover_failed")
        return False

    # Step 4: 上传
    file_input.set_input_files(abs_path)
    log.info(f"✅ 封面已提交: {os.path.basename(abs_path)}")

    # Step 5: 点击确认按钮
    log.info("⏳ 等待并点击确认按钮...")
    human_delay(1, 2)
    _click_confirm(page)

    human_delay(1, 2)
    save_debug_screenshot(page, "cover_after_upload")
    log.info("✅ 封面上传流程完成")
    return True


def _click_confirm(page):
    """点击上传确认按钮"""
    selectors = [
        'button[data-e2e="imageUploadConfirm-btn"]',
        'button:has-text("确定")',
    ]
    for sel in selectors:
        try:
            btn = page.locator(sel).first
            if btn.count() > 0 and btn.is_visible(timeout=3000):
                btn.click()
                log.info(f"✅ 已点击确认按钮: {sel}")
                return True
        except Exception:
            continue
    log.warning("⚠️ 未找到确认按钮")
    return False


def _find_file_input(page):
    """查找封面 file input"""
    selectors = [
        'input[type="file"][accept*="image"]',
        '.btn-upload-handle input[type="file"]',
        'input[type="file"]',
    ]
    for sel in selectors:
        try:
            el = page.locator(sel).first
            if el.count() > 0:
                log.info(f"✅ 找到 file input: {sel}")
                return el
        except Exception:
            continue
    return None
