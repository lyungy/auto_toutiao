#!/usr/bin/env python3
"""
交互点3+4+5：文档导入 + 填写标题

流程：
  1. 点击【文档导入】图标 → 等待上传浮层出现
  2. 点击【选择文档】按钮 → 上传 docx 文件
  3. 等待浮层关闭（导入完成）
  4. 打字机模式填写文章标题
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import (
    human_delay,
    human_mouse_move_to_element,
    human_drift,
    human_type,
    remove_zero_width_chars,
    extract_title_from_filename,
    save_debug_screenshot,
    title_from_docx,
    log,
)


def import_document_and_fill_title(page, docx_path):
    """
    导入 docx 文档并填写标题

    Args:
        page: Playwright Page 对象
        docx_path: docx 文件路径

    Returns:
        bool: 是否成功
    """
    log.info("📄 开始导入文档并填写标题...")

    if not os.path.exists(docx_path):
        log.error(f"❌ 文件不存在: {docx_path}")
        return False

    # 提取标题
    title = title_from_docx(docx_path) or extract_title_from_filename(docx_path)
    log.info(f"📝 标题: {title}")

    # ========== Step 1: 点击【文档导入】图标 ==========
    log.info("\n⏳ 等待页面加载...")
    human_delay(3, 5)

    log.info("🔍 查找【文档导入】图标...")
    import_btn = _find_import_button(page)

    if not import_btn:
        log.error("❌ 未找到【文档导入】图标")
        save_debug_screenshot(page, "import_btn_not_found")
        return False

    human_mouse_move_to_element(page, import_btn)
    human_delay(0.3, 0.6)

    import_btn.click()
    human_drift(page, direction="down", distance=10)
    log.info("✅ 已点击【文档导入】图标")

    # 等待上传浮层出现
    log.info("⏳ 等待上传浮层...")
    dialog = _wait_for_upload_dialog(page, timeout=8000)
    if not dialog:
        log.warning("⚠️ 未检测到上传浮层，尝试继续...")
    else:
        log.info("✅ 上传浮层已出现")
    human_delay(0.5, 1.0)

    # ========== Step 2: 上传文档 ==========
    log.info("\n📁 上传文档...")
    file_input = _find_file_input(page)

    if not file_input:
        log.error("❌ 未找到文件上传入口")
        save_debug_screenshot(page, "file_input_not_found")
        return False

    abs_path = os.path.abspath(docx_path)
    file_input.set_input_files(abs_path)
    log.info(f"✅ 文件已提交: {os.path.basename(abs_path)}")

    # 等待浮层关闭（导入完成）
    log.info("⏳ 等待导入完成...")
    result = _wait_for_upload_result(page, timeout=15000)

    if result == "error":
        save_debug_screenshot(page, "import_error")
        return False

    if result == "timeout":
        log.warning("⚠️ 等待超时，尝试继续...")
        _dismiss_dialog_if_present(page)

    log.info("✅ 文档导入完成")

    # ========== Step 3: 填写标题 ==========
    log.info(f"\n⌨️ 填写标题: {title}")
    title_input = _find_title_input(page)

    if not title_input:
        log.error("❌ 未找到标题输入框")
        save_debug_screenshot(page, "title_input_not_found")
        return False

    human_mouse_move_to_element(page, title_input)
    human_delay(0.2, 0.4)

    # fill('') 清空已有标题
    title_input.fill('')
    human_delay(0.2, 0.4)

    title_input.click()
    human_delay(0.2, 0.4)

    human_type(title_input, title, min_delay=80, max_delay=200)
    human_delay(0.5, 1.0)

    log.info("✅ 标题填写完成")
    log.info("🎉 文档导入和标题填写全部完成！")
    return True


# =====================================================================
# 查找函数（待交互点3 HTML 确认后完善选择器）
# =====================================================================

def _find_import_button(page):
    """
    查找【文档导入】图标

    TODO: 待用户提供发布页面【文档导入】图标的 HTML 代码片段后，更新选择器。
    当前使用常见选择器做初步探测。
    """
    # 常见候选选择器（按优先级）
    selectors = [
        # 头条发布页常见结构
        '[data-type="import"]',
        '.import-file-btn',
        '[title*="导入"]',
        '[aria-label*="导入"]',
        '.tool-item:has-text("导入")',
        # SVG 图标类
        'svg + span:has-text("导入")',
        'span:has-text("文档导入")',
    ]

    for sel in selectors:
        try:
            el = page.locator(sel).first
            if el.count() > 0 and el.is_visible(timeout=1000):
                log.info(f"✅ 找到文档导入按钮: {sel}")
                return el
        except Exception:
            continue

    # 降级：遍历工具栏元素，查找含"导入"文本的
    try:
        elements = page.locator('.toolbar button, .editor-toolbar button, [class*="tool"]')
        for i in range(min(elements.count(), 20)):
            el = elements.nth(i)
            try:
                text = remove_zero_width_chars(el.inner_text(timeout=500))
                if '导入' in text:
                    log.info(f"✅ 找到文档导入按钮（遍历）: {text}")
                    return el
            except Exception:
                continue
    except Exception:
        pass

    return None


def _find_file_input(page):
    """查找文件上传 input"""
    for sel in ['input[type="file"][accept*="docx"]', 'input[type="file"]']:
        try:
            fi = page.locator(sel).first
            if fi.count() > 0:
                return fi
        except Exception:
            continue
    return None


def _find_title_input(page):
    """
    查找标题输入框

    TODO: 待确认头条发布页标题框的实际选择器。
    """
    selectors = [
        'input[placeholder*="标题"]',
        'textarea[placeholder*="标题"]',
        '#title',
        '.title-input',
        '[data-type="title"]',
    ]
    for sel in selectors:
        try:
            inp = page.locator(sel).first
            if inp.count() > 0 and inp.is_visible(timeout=2000):
                return inp
        except Exception:
            continue
    return None


# =====================================================================
# 等待函数
# =====================================================================

def _wait_for_upload_dialog(page, timeout=8000):
    """等待上传浮层出现"""
    selectors = [
        '.weui-desktop-dialog:visible',
        '.dialog:visible',
        '[role="dialog"]:visible',
        'input[type="file"]',
    ]
    deadline = __import__('time').time() + timeout / 1000
    while __import__('time').time() < deadline:
        for sel in selectors:
            try:
                el = page.locator(sel).first
                if el.count() > 0 and el.is_visible(timeout=300):
                    return el
            except Exception:
                continue
        human_delay(0.3, 0.5)
    return None


def _wait_for_upload_result(page, timeout=15000):
    """
    等待上传结果
    Returns: "success" | "error" | "timeout"
    """
    import time as _time
    deadline = _time.time() + timeout / 1000

    while _time.time() < deadline:
        # 检查错误
        for sel in ['.error:visible', '.tip-error:visible', '.fail:visible']:
            try:
                el = page.locator(sel).first
                if el.count() > 0 and el.is_visible(timeout=300):
                    text = el.inner_text(timeout=500).strip()
                    if text:
                        log.error(f"❌ 导入错误: {text}")
                        return "error"
            except Exception:
                continue

        # 检查浮层是否已关闭（通常意味着成功）
        try:
            dialog = page.locator('[role="dialog"]:visible').first
            if dialog.count() == 0:
                human_delay(0.3, 0.5)
                return "success"
        except Exception:
            pass

        human_delay(0.5, 1.0)

    return "timeout"


def _dismiss_dialog_if_present(page):
    """仅在检测到浮层时才关闭"""
    try:
        dialog = page.locator('[role="dialog"]:visible').first
        if dialog.count() == 0:
            return

        for sel in ['.dialog-close', '.close-btn', 'button:has-text("关闭")', 'button:has-text("取消")']:
            try:
                btn = page.locator(sel).first
                if btn.count() > 0 and btn.is_visible(timeout=500):
                    btn.click()
                    human_delay(0.3, 0.5)
                    return
            except Exception:
                continue

        page.keyboard.press('Escape')
        human_delay(0.3, 0.5)
    except Exception:
        pass
