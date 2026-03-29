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
    extract_title_from_filename,
    save_debug_screenshot,
    title_from_docx,
    log,
)


def docx_has_images(docx_path):
    """检查 docx 文件是否包含内嵌图片"""
    try:
        from docx import Document
        doc = Document(docx_path)
        return len(doc.inline_shapes) > 0
    except Exception:
        return False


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

    # ========== Step 0: 关闭 AI 助手抽屉（避免遮挡按钮） ==========
    _close_ai_drawer(page)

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

    try:
        import_btn.click()
    except Exception:
        log.warning("⚠️ 普通 click 失败，尝试 force click...")
        import_btn.click(force=True)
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


def _close_ai_drawer(page):
    """
    关闭头条 AI 助手抽屉（如果已展开）

    头条发布页面默认展开 AI 助手侧栏，会遮挡文档导入等按钮。
    抽屉 HTML: <div class="byte-drawer-wrapper ai-assistant-drawer">
    关闭方式：点击关闭按钮 / JS 隐藏 / force click
    """
    log.info("🔍 检查 AI 助手抽屉...")

    # 方法1: 点击关闭按钮
    close_selectors = [
        '.ai-assistant-drawer .byte-drawer-close',
        '.ai-assistant-drawer [aria-label="close"]',
        '.ai-assistant-drawer .close-icon',
        '.ai-assistant-drawer button.byte-icon-btn',
    ]
    for sel in close_selectors:
        try:
            btn = page.locator(sel).first
            if btn.count() > 0 and btn.is_visible(timeout=1000):
                btn.click()
                human_delay(0.5, 1)
                log.info(f"✅ 已关闭 AI 助手抽屉 (selector: {sel})")
                return
        except Exception:
            continue

    # 方法2: JS 隐藏抽屉
    try:
        hidden = page.evaluate("""() => {
            const drawer = document.querySelector('.ai-assistant-drawer');
            if (!drawer) return 'no drawer';
            // 检查是否可见
            const style = window.getComputedStyle(drawer);
            if (style.display === 'none' || style.visibility === 'hidden') {
                return 'already hidden';
            }
            // 隐藏抽屉
            drawer.style.display = 'none';
            return 'hidden by js';
        }""")
        log.info(f"  AI 助手抽屉: {hidden}")
        if hidden == 'hidden by js':
            human_delay(0.3, 0.5)
            return
    except Exception:
        pass

    log.info("  AI 助手抽屉不存在或已关闭，继续...")


# =====================================================================
# 查找函数（待交互点3 HTML 确认后完善选择器）
# =====================================================================

def _find_import_button(page):
    """
    查找【文档导入】图标

    HTML 结构：
      <div class="syl-toolbar-tool doc-import static">
        <div style="position: relative;">
          <button class="syl-toolbar-button" type="button">
            <svg>...</svg>
          </button>
        </div>
      </div>

    选择器：.doc-import button
    """
    selectors = [
        '.doc-import button',            # 主选：精确匹配
        '.syl-toolbar-tool.doc-import button',  # 备选：更完整路径
    ]

    for sel in selectors:
        try:
            el = page.locator(sel).first
            if el.count() > 0 and el.is_visible(timeout=2000):
                log.info(f"✅ 找到文档导入按钮: {sel}")
                return el
        except Exception:
            continue

    log.error("❌ 所有选择器均未找到文档导入按钮")
    return None


def _find_file_input(page):
    """
    查找文件上传 input

    HTML 结构：
      <div class="upload-handler">
        <button class="doc-import-btn"><span>选择文档</span></button>
        <input type="file" accept="...docx...">
      </div>

    文件 input 在浮层 .doc-import-modal 内，直接用 accept 匹配。
    """
    selectors = [
        '.doc-import-modal input[type="file"]',
        'input[type="file"][accept*="docx"]',
        'input[type="file"]',
    ]
    for sel in selectors:
        try:
            fi = page.locator(sel).first
            if fi.count() > 0:
                log.info(f"✅ 找到文件上传入口: {sel}")
                return fi
        except Exception:
            continue
    return None


def _find_title_input(page):
    """
    查找标题输入框

    HTML 结构：
      <div class="editor-title autofit-textarea-wrapper">
        <pre class="autofit-textarea-content"></pre>
        <textarea placeholder="请输入文章标题（2～30个字）" autocomplete="off"></textarea>
      </div>

    选择器：textarea[placeholder*="文章标题"]
    """
    selectors = [
        'textarea[placeholder*="文章标题"]',
        '.editor-title textarea',
    ]
    for sel in selectors:
        try:
            inp = page.locator(sel).first
            if inp.count() > 0 and inp.is_visible(timeout=2000):
                log.info(f"✅ 找到标题输入框: {sel}")
                return inp
        except Exception:
            continue
    return None


# =====================================================================
# 等待函数
# =====================================================================

def _wait_for_upload_dialog(page, timeout=8000):
    """
    等待上传浮层出现

    HTML：浮层 class 为 "byte-modal doc-import-modal"
    """
    selectors = [
        '.doc-import-modal',
        '[role="dialog"]',
    ]
    import time as _time
    deadline = _time.time() + timeout / 1000
    while _time.time() < deadline:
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
            dialog = page.locator('.doc-import-modal').first
            if dialog.count() == 0 or not dialog.is_visible(timeout=300):
                human_delay(0.3, 0.5)
                return "success"
        except Exception:
            pass

        human_delay(0.5, 1.0)

    return "timeout"


def _dismiss_dialog_if_present(page):
    """
    仅在检测到浮层时才关闭

    关闭按钮：.byte-modal-close-icon
    """
    try:
        dialog = page.locator('.doc-import-modal').first
        if dialog.count() == 0:
            return

        # 点击关闭按钮
        for sel in ['.byte-modal-close-icon', '.doc-import-modal .byte-modal-close-icon']:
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
