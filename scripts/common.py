#!/usr/bin/env python3
"""
头条自动发布系统 - 公共模块
包含浏览器连接、页面检测、模拟人类行为等公共逻辑
"""

import os
import sys
import time
import random
import math
import logging
from playwright.sync_api import sync_playwright, Browser, Page, BrowserContext

# 项目根目录
_PROJECT_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def setup_logging(level=logging.INFO):
    """
    配置日志系统

    同时输出到控制台和日志文件。
    控制台只显示 INFO 及以上，文件记录 DEBUG 及以上。
    """
    logger = logging.getLogger('toutiao')

    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    log_dir = os.path.join(_PROJECT_ROOT, 'data', 'logs')
    os.makedirs(log_dir, exist_ok=True)

    log_file = os.path.join(log_dir, time.strftime("run_%Y%m%d_%H%M%S.log"))

    console = logging.StreamHandler(sys.stdout)
    console.setLevel(level)
    console.setFormatter(logging.Formatter('%(message)s'))

    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s [%(levelname)s] %(message)s', datefmt='%H:%M:%S'
    ))

    logger.addHandler(console)
    logger.addHandler(file_handler)
    return logger


# 全局 logger
log = setup_logging()


def load_config():
    """加载 config.yaml 配置文件"""
    config_path = os.path.join(_PROJECT_ROOT, 'config.yaml')
    defaults = {
        'browser': {'cdp_url': 'http://127.0.0.1:18800'},
        'toutiao': {
            'home_url': 'https://www.toutiao.com/',
            'home_domain': 'toutiao.com',
            'publish_url_prefix': 'https://mp.toutiao.com/profile_v4/graphic/publish',
        },
        'debug': {'screenshot_on_error': True, 'screenshot_dir': 'data/debug'},
    }
    try:
        import yaml
        with open(config_path, 'r', encoding='utf-8') as f:
            user_config = yaml.safe_load(f) or {}
        for key in defaults:
            if key in user_config and isinstance(user_config[key], dict):
                defaults[key].update(user_config[key])
            elif key in user_config:
                defaults[key] = user_config[key]
    except FileNotFoundError:
        log.warning(f"⚠️ 配置文件不存在: {config_path}，使用默认配置")
    except Exception as e:
        log.warning(f"⚠️ 加载配置失败: {e}，使用默认配置")
    return defaults


CONFIG = load_config()

CDP_URL = CONFIG['browser']['cdp_url']
TOUTIAO_HOME_URL = CONFIG['toutiao']['home_url']
TOUTIAO_HOME_DOMAIN = CONFIG['toutiao']['home_domain']
TOUTIAO_PUBLISH_URL_PREFIX = CONFIG['toutiao']['publish_url_prefix']

DEBUG_DIR = os.path.join(_PROJECT_ROOT, CONFIG['debug']['screenshot_dir'])


class ToutiaoBrowser:
    """头条浏览器管理类"""

    def __init__(self, cdp_url=None):
        self.cdp_url = cdp_url or CDP_URL
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self.toutiao_tab = None    # 头条首页 tab（Step 2 创建）
        self.publish_tab = None    # 写文章 tab（navigate_to_publish 产出）

    def connect(self):
        """连接到 OpenClaw Browser（连接失败时自动尝试启动）"""
        log.info(f"🔗 连接 CDP: {self.cdp_url}")

        try:
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.connect_over_cdp(self.cdp_url)
        except Exception as e:
            if "ECONNREFUSED" in str(e) or "connect" in str(e).lower():
                log.info("⚠️ 浏览器未运行，尝试自动启动...")
                if self._start_browser():
                    try:
                        self.browser = self.playwright.chromium.connect_over_cdp(self.cdp_url)
                    except Exception as e2:
                        log.error(f"❌ 启动后仍无法连接: {e2}")
                        self._cleanup()
                        return False
                else:
                    log.error("❌ 自动启动浏览器失败")
                    self._cleanup()
                    return False
            else:
                log.error(f"❌ 连接浏览器失败: {e}")
                self._cleanup()
                return False

        if not self.browser.contexts:
            log.warning("⚠️ 浏览器中没有上下文")
            return False

        self.context = self.browser.contexts[0]
        log.info("✅ 浏览器连接成功")
        return True

    def _start_browser(self):
        """通过 openclaw CLI 启动浏览器（幂等）"""
        import subprocess
        cmd = ["openclaw", "browser", "--browser-profile", "openclaw", "start"]
        log.info(f"🚀 执行: {' '.join(cmd)}")
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            log.info(f"  输出: {result.stdout.strip()}")
            if result.returncode != 0 and result.stderr:
                log.warning(f"  stderr: {result.stderr.strip()}")
            time.sleep(2)
            return True
        except subprocess.TimeoutExpired:
            log.error("  启动超时（>15s）")
            return False
        except Exception as e:
            log.error(f"  启动异常: {e}")
            return False

    def _cleanup(self):
        """清理资源"""
        if self.playwright:
            try:
                self.playwright.stop()
            except Exception:
                pass
            self.playwright = None

    def get_page(self):
        """新开一个 tab，不复用已有页面"""
        if not self.context:
            log.error("❌ 浏览器未连接")
            return None

        self.page = self.context.new_page()
        self.toutiao_tab = self.page
        log.info("📄 已创建新 tab")
        return self.page

    def open_home(self):
        """打开头条首页"""
        if not self.page:
            log.error("❌ 页面不存在")
            return False

        log.info(f"🌐 打开头条首页: {TOUTIAO_HOME_URL}")
        self.page.goto(TOUTIAO_HOME_URL)
        human_delay(2, 3)
        log.info("✅ 页面已打开")
        return True

    def cleanup_tabs(self):
        """安全关闭自己创建的所有 tab"""
        if not self.context:
            return
        for tab_name in ['publish_tab', 'toutiao_tab']:
            tab = getattr(self, tab_name, None)
            if not tab:
                continue
            try:
                if tab in self.context.pages:
                    tab.close()
                    log.info(f"  🗑️ 已关闭 {tab_name}")
                else:
                    log.info(f"  ℹ️ {tab_name} 已被自动关闭，跳过")
            except Exception as e:
                log.warning(f"  ⚠️ 关闭 {tab_name} 异常: {e}，跳过")

    def close(self):
        """关闭连接"""
        if self.playwright:
            self.playwright.stop()
            log.info("🔌 已断开浏览器连接")


# =====================================================================
# 模拟人类行为
# =====================================================================

def human_delay(min_seconds=0.5, max_seconds=2.0):
    """人类行为模拟：随机延迟"""
    delay = random.uniform(min_seconds, max_seconds)
    time.sleep(delay)


def human_mouse_move_to_element(page, selector_or_element, x_offset=0, y_offset=0):
    """
    模拟自然人鼠标移动到目标元素
    从鼠标当前位置出发，消除"瞬移"感。
    """
    box = None

    if isinstance(selector_or_element, str):
        element = page.locator(selector_or_element).first
        if element.count() == 0:
            log.warning(f"⚠️ 未找到元素: {selector_or_element}")
            return
        box = element.evaluate("""el => {
            const rect = el.getBoundingClientRect();
            return { x: rect.left + window.scrollX, y: rect.top + window.scrollY,
                     width: rect.width, height: rect.height };
        }""")
    else:
        try:
            box = selector_or_element.evaluate("""el => {
                const rect = el.getBoundingClientRect();
                return { x: rect.left + window.scrollX, y: rect.top + window.scrollY,
                         width: rect.width, height: rect.height };
            }""")
        except Exception:
            log.warning("⚠️ 无法获取元素位置，直接 hover")
            selector_or_element.hover()
            return

    if not box:
        log.warning("⚠️ 无法获取元素位置，直接 hover")
        if isinstance(selector_or_element, str):
            page.locator(selector_or_element).first.hover()
        else:
            selector_or_element.hover()
        return

    target_x = box['x'] + box['width'] / 2 + x_offset
    target_y = box['y'] + box['height'] / 2 + y_offset

    try:
        current_pos = page.mouse.position
        current_x, current_y = current_pos['x'], current_pos['y']
    except Exception:
        current_x, current_y = _get_viewport_center(page)

    _human_mouse_move_path(page, current_x, current_y, target_x, target_y)


def _get_viewport_center(page):
    """获取 viewport 中心坐标"""
    try:
        viewport = page.viewport_size
        if viewport:
            return viewport['width'] / 2, viewport['height'] / 2
    except Exception:
        pass
    return 500, 300


def _human_mouse_move_path(page, start_x, start_y, end_x, end_y):
    """生成自然的鼠标移动路径（贝塞尔曲线 + 随机扰动 + 速度变化）"""
    duration = random.uniform(0.6, 1.5)
    mid_x = (start_x + end_x) / 2
    mid_y = (start_y + end_y) / 2
    distance = math.sqrt((end_x - start_x) ** 2 + (end_y - start_y) ** 2)

    dx = end_x - start_x
    dy = end_y - start_y
    if distance > 0:
        ctrl1_x = mid_x - dy * 0.2 + random.uniform(-50, 50)
        ctrl1_y = mid_y + dx * 0.2 + random.uniform(-50, 50)
        ctrl2_x = mid_x + dy * 0.2 + random.uniform(-50, 50)
        ctrl2_y = mid_y - dx * 0.2 + random.uniform(-50, 50)
    else:
        ctrl1_x = ctrl2_x = mid_x
        ctrl1_y = ctrl2_y = mid_y

    steps = random.randint(30, 60)

    for i in range(steps + 1):
        t = i / steps
        ease_t = 1 - math.pow(1 - t, 3)

        x = (1 - ease_t) ** 3 * start_x + \
            3 * (1 - ease_t) ** 2 * ease_t * ctrl1_x + \
            3 * (1 - ease_t) * ease_t ** 2 * ctrl2_x + \
            ease_t ** 3 * end_x
        y = (1 - ease_t) ** 3 * start_y + \
            3 * (1 - ease_t) ** 2 * ease_t * ctrl1_y + \
            3 * (1 - ease_t) * ease_t ** 2 * ctrl2_y + \
            ease_t ** 3 * end_y

        if 0 < i < steps:
            x += random.uniform(-2, 2)
            y += random.uniform(-2, 2)

        page.mouse.move(x, y)
        step_delay = (duration / steps) * (0.5 + t * 1.5)
        time.sleep(step_delay)

    time.sleep(random.uniform(0.05, 0.15))


def human_drift(page, direction="down", distance=8):
    """点击后鼠标自然偏移（模拟手部惯性）"""
    try:
        pos = page.mouse.position
        x, y = pos['x'], pos['y']
    except Exception:
        return

    d = random.uniform(distance * 0.5, distance * 1.5)
    dx = random.uniform(-2, 2)
    dy = random.uniform(-2, 2)

    if direction == "down":
        target_x, target_y = x + dx, y + d
    elif direction == "up":
        target_x, target_y = x + dx, y - d
    elif direction == "right":
        target_x, target_y = x + d, y + dy
    elif direction == "left":
        target_x, target_y = x - d, y + dy
    else:
        return

    _human_mouse_move_path(page, x, y, target_x, target_y)


def scroll_to_element(page, selector, smooth=True):
    """
    自然滚动到元素可视区域

    Args:
        page: Playwright Page 对象
        selector: 元素选择器
        smooth: 是否平滑滚动
    """
    try:
        info = page.evaluate(
            """(sel) => {
                const el = document.querySelector(sel);
                if (!el) return null;
                const rect = el.getBoundingClientRect();
                const inView = rect.top >= 0 && rect.bottom <= window.innerHeight;
                return { top: rect.top, inView: inView };
            }""",
            selector,
        )
        if not info or info['inView']:
            return

        target_y = info['top'] + page.evaluate("window.scrollY") - 100

        if smooth:
            current_y = page.evaluate("window.scrollY")
            steps = 6
            for i in range(1, steps + 1):
                t = i / steps
                ease = 0.5 - 0.5 * math.cos(math.pi * t)
                pos = current_y + (target_y - current_y) * ease
                page.evaluate(f"window.scrollTo(0, {pos})")
                time.sleep(random.uniform(0.03, 0.06))
        else:
            page.evaluate(f"window.scrollTo(0, {target_y})")
    except Exception:
        try:
            page.locator(selector).first.scroll_into_view_if_needed()
        except Exception:
            pass


def human_type(element, text, min_delay=50, max_delay=150):
    """模拟人类打字，逐字输入"""
    for char in text:
        element.type(char, delay=random.randint(min_delay, max_delay))


def remove_zero_width_chars(text):
    """移除零宽字符和不可见字符"""
    if not text:
        return text
    cleaned = text.replace('\u200B', '').replace('\u200C', '').replace('\u200D', '') \
        .replace('\u00A0', ' ').replace('\uFEFF', '')
    return cleaned.strip()


def wait_for_element(page, selector, timeout=10000, visible=True):
    """等待元素出现"""
    try:
        element = page.locator(selector).first
        if visible:
            element.wait_for(state='visible', timeout=timeout)
        else:
            element.wait_for(state='attached', timeout=timeout)
        return element
    except Exception:
        return None


def find_element_by_selectors(page, selectors, timeout=1000):
    """使用多个选择器查找元素，返回第一个找到的"""
    for selector in selectors:
        try:
            element = page.locator(selector).first
            if element.count() > 0:
                if element.is_visible(timeout=timeout):
                    return element, selector
        except Exception:
            continue
    return None, None


def extract_title_from_filename(file_path):
    """从文件名提取文章标题"""
    filename = os.path.basename(file_path)
    name, _ = os.path.splitext(filename)
    return name


def save_debug_screenshot(page, name="error"):
    """出错时自动截图保存到 data/debug/ 目录"""
    try:
        os.makedirs(DEBUG_DIR, exist_ok=True)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"{name}_{timestamp}.png"
        filepath = os.path.join(DEBUG_DIR, filename)
        page.screenshot(path=filepath, full_page=False)
        log.info(f"📸 调试截图已保存: {filepath}")
        return filepath
    except Exception as e:
        log.warning(f"⚠️ 截图失败: {e}")
        return None


def retry(fn, max_retries=3, delay=1.0, delay_max=3.0, name=""):
    """通用重试工具"""
    for attempt in range(1, max_retries + 1):
        result = fn()
        if result:
            if attempt > 1:
                log.info(f"  ✅ {name} 第{attempt}次尝试成功")
            return result
        if attempt < max_retries:
            log.info(f"  ⚠️ {name} 第{attempt}次失败，{delay:.1f}s 后重试...")
            time.sleep(delay)
            delay = min(delay * 1.5, delay_max)
    log.error(f"  ❌ {name} {max_retries}次尝试均失败")
    return None


def title_from_docx(docx_path):
    """从 docx 文件第一段提取标题候选"""
    try:
        from docx import Document
        doc = Document(docx_path)
        for para in doc.paragraphs:
            text = para.text.strip()
            if len(text) >= 4 and len(text) <= 50:
                return text
        return None
    except Exception:
        return None
