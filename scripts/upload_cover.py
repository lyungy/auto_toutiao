#!/usr/bin/env python3
"""
交互点6：封面图上传

流程：
  1. 确认封面模式为"单图"（radio value="2"，默认选中）
  2. 点击 .article-cover-add 区域 → 触发隐藏 file input 创建
  3. 等待 file input 出现 → set_input_files 上传图片
  4. 等待预览图出现（确认上传成功）

HTML 结构：
  封面单选框：
    <div class="article-cover-radio-group">
      <label><input type="radio" value="2"><span>单图</span></label>
      <label><input type="radio" value="3"><span>三图</span></label>
      <label><input type="radio" value="1"><span>无封面</span></label>
    </div>

  上传区域：
    <div class="article-cover-add">
      <svg class="byte-icon-plus">...</svg>
    </div>

  file input（点击后动态创建）：
    <div class="btn-upload-handle upload-handler">
      <input type="file" accept="image/*">
    </div>

  预览：
    <div class="article-cover-preview">...</div>
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import (
    human_delay,
    human_mouse_move_to_element,
    human_drift,
    scroll_to_element,
    save_debug_screenshot,
    log,
)


def upload_cover(page, cover_path):
    """
    上传封面图（单图模式）

    Args:
        page: Playwright Page 对象
        cover_path: 封面图片路径

    Returns:
        bool: 是否成功
    """
    log.info("🖼️ 开始上传封面图...")

    if not os.path.exists(cover_path):
        log.error(f"❌ 封面文件不存在: {cover_path}")
        return False

    abs_path = os.path.abspath(cover_path)
    ext = os.path.splitext(abs_path)[1].lower()
    if ext not in ('.jpg', '.jpeg', '.png'):
        log.error(f"❌ 不支持的封面格式: {ext}（仅支持 JPEG、PNG）")
        return False

    # ========== Step 1: 确认单图模式 ==========
    log.info("🔍 确认封面模式...")
    _ensure_single_mode(page)

    # ========== Step 2: 点击上传区域 ==========
    log.info("🔍 查找封面上传区域...")
    add_btn = _find_cover_add_button(page)
    if not add_btn:
        log.error("❌ 未找到封面上传区域")
        save_debug_screenshot(page, "cover_add_not_found")
        return False

    # 滚动到封面区域（页面较长，需要先滚动）
    scroll_to_element(page, '.article-cover-add')
    human_delay(0.5, 1)

    human_mouse_move_to_element(page, add_btn)
    human_delay(0.3, 0.6)

    add_btn.click()
    human_drift(page, direction="down", distance=8)
    log.info("✅ 已点击封面上传区域")

    # ========== Step 3: 等待 file input 并上传 ==========
    log.info("⏳ 等待文件上传入口...")
    file_input = _wait_for_cover_file_input(page, timeout=8000)
    if not file_input:
        log.error("❌ 未找到封面文件上传入口")
        save_debug_screenshot(page, "cover_file_input_not_found")
        return False

    file_input.set_input_files(abs_path)
    log.info(f"✅ 封面已提交: {os.path.basename(abs_path)}")

    # ========== Step 4: 等待预览图 ==========
    log.info("⏳ 等待封面预览...")
    if _wait_for_cover_preview(page, timeout=10000):
        log.info("✅ 封面上传成功，预览已出现")
    else:
        log.warning("⚠️ 预览未检测到，但上传已提交")
        save_debug_screenshot(page, "cover_preview_timeout")

    human_delay(1, 2)
    return True


def _ensure_single_mode(page):
    """确保封面为单图模式（默认就是，跳过即可）"""
    try:
        checked = page.evaluate("""() => {
            const radios = document.querySelectorAll('.article-cover-radio-group input[type="radio"]');
            for (const r of radios) {
                if (r.checked) return r.value;
            }
            return null;
        }""")
        if checked == '2':
            log.info("✅ 已是单图模式（默认）")
        elif checked:
            log.info(f"⚠️ 当前模式 value={checked}，尝试切换到单图...")
            page.evaluate("""() => {
                const radios = document.querySelectorAll('.article-cover-radio-group input[type="radio"]');
                for (const r of radios) {
                    if (r.value === '2') {
                        r.click();
                        return true;
                    }
                }
                return false;
            }""")
            human_delay(0.5, 1)
    except Exception as e:
        log.warning(f"⚠️ 检查封面模式异常: {e}")


def _find_cover_add_button(page):
    """查找封面上传加号按钮"""
    selectors = [
        '.article-cover-add',
        '.article-cover-add .byte-icon-plus',
    ]
    for sel in selectors:
        try:
            el = page.locator(sel).first
            if el.count() > 0 and el.is_visible(timeout=2000):
                return el
        except Exception:
            continue
    return None


def _wait_for_cover_file_input(page, timeout=5000):
    """
    等待封面 file input 出现

    点击 .article-cover-add 后弹出上传模态框：
      <div class="upload-btn byte-btn ...">
        <div class="btn-upload-handle upload-handler">
          <input type="file" accept="image/*">
        </div>
        <span>上传图片</span>
      </div>

    选择器：.btn-upload-handle input[type="file"]
    """
    import time as _time
    deadline = _time.time() + timeout / 1000

    while _time.time() < deadline:
        selectors = [
            '.btn-upload-handle input[type="file"]',
            'input[type="file"][accept*="image"]',
        ]
        for sel in selectors:
            try:
                el = page.locator(sel).first
                if el.count() > 0:
                    log.info(f"✅ 找到封面文件上传入口: {sel}")
                    return el
            except Exception:
                continue
        human_delay(0.3, 0.5)

    return None


def _wait_for_cover_preview(page, timeout=10000):
    """等待封面预览图出现（确认上传成功）"""
    import time as _time
    deadline = _time.time() + timeout / 1000

    while _time.time() < deadline:
        try:
            has_preview = page.evaluate("""() => {
                // 检查预览区域是否有 img 标签
                const preview = document.querySelector('.article-cover-preview img');
                if (preview) return true;

                // 检查上传区域是否有预览背景图
                const addBtn = document.querySelector('.article-cover-add');
                if (addBtn) {
                    const bg = window.getComputedStyle(addBtn).backgroundImage;
                    if (bg && bg !== 'none') return true;
                }

                return false;
            }""")
            if has_preview:
                return True
        except Exception:
            pass
        human_delay(0.5, 1)

    return False
