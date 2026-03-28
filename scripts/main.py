#!/usr/bin/env python3
"""
头条自动发布系统 - 主入口
"""

import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import ToutiaoBrowser, human_delay, log
from check_login import check_login_status
from navigate_to_publish import navigate_to_publish, is_publish_page_url
from import_and_fill import import_document_and_fill_title
from upload_cover import upload_cover
from preview_publish import preview_and_publish


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='头条自动发布系统')
    parser.add_argument('--file', '-f', required=True, help='docx 文件路径')
    parser.add_argument('--cover', '-c', help='封面图片路径（可选，支持 JPEG/PNG）')
    parser.add_argument('--preview', '-p', action='store_true', help='预览文章（模拟滚动阅读）')
    parser.add_argument('--publish', '-pub', action='store_true', help='发布文章')
    parser.add_argument('--wait', '-w', action='store_true', help='完成后保持浏览器打开（等待手动中断）')
    return parser.parse_args()


def main():
    """主流程"""
    print("=" * 60)
    print("📰 头条自动发布系统")
    print("=" * 60)

    args = parse_args()
    docx_path = args.file
    cover_path = args.cover
    need_preview = args.preview
    need_publish = args.publish
    keep_open = args.wait

    log.info(f"📄 文章文件: {docx_path}")
    if cover_path:
        log.info(f"🖼️ 封面图片: {cover_path}")
    if need_preview:
        log.info("👁️ 预览: 是")
    if need_publish:
        log.info("🚀 发布: 是")
    print()

    if not os.path.exists(docx_path):
        log.error(f"❌ 文件不存在: {docx_path}")
        return 1

    if not docx_path.lower().endswith('.docx'):
        log.error("❌ 仅支持 .docx 格式")
        return 1

    if cover_path and not os.path.exists(cover_path):
        log.error(f"❌ 封面文件不存在: {cover_path}")
        return 1

    browser = ToutiaoBrowser()

    try:
        # Step 1: 连接浏览器
        log.info("【Step 1】连接浏览器...")
        if not browser.connect():
            log.error("❌ 连接浏览器失败")
            return 1

        # Step 2: 获取页面
        log.info("\n【Step 2】获取页面...")
        page = browser.get_page()
        if not page:
            log.error("❌ 获取页面失败")
            return 1

        current_url = page.url
        log.info(f"🌐 当前页面: {current_url}")

        # Step 3: 检查是否已在发布页面
        if is_publish_page_url(current_url):
            log.info("✅ 已经在发布页面，跳过导航步骤")
        else:
            log.info("\n【Step 3】打开头条首页...")
            if not browser.open_home():
                log.error("❌ 打开页面失败")
                return 1

            log.info("\n【Step 4】检查登录状态...")
            login_result = check_login_status(page)
            if not login_result['logged_in']:
                log.error(f"❌ {login_result['message']}")
                log.error("⚠️ 请先在浏览器中登录头条，然后重新运行程序")
                return 1
            log.info(f"✅ {login_result['message']}")

            log.info("\n【Step 5】点击【发布作品】，进入发布页面...")
            success, new_page = navigate_to_publish(page)
            if not success:
                log.error("❌ 导航失败")
                return 1
            if new_page:
                page = new_page
                browser.page = new_page
            log.info("✅ 成功进入发布页面")

        # Step 6: 无封面 → 先选【无封面】（在导入文档前，避免验证拦截）
        if not cover_path:
            log.info("\n【Step 6】未提供封面，选择【无封面】模式...")
            # Python 控制的平滑滚动（比 JS setTimeout 更可靠）
            target_info = page.evaluate("""() => {
                const el = document.querySelector('.article-cover-radio-group');
                if (!el) return null;
                const rect = el.getBoundingClientRect();
                return { targetY: rect.top + window.scrollY - window.innerHeight / 3, startY: window.scrollY };
            }""")
            if target_info:
                import math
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
            human_delay(1, 2)
            try:
                page.locator('.article-cover-radio-group label.byte-radio:nth-child(3)').first.click(timeout=5000)
                human_delay(0.5, 1)
                checked = page.evaluate("""() => {
                    const r = document.querySelector('.article-cover-radio-group label.byte-radio:nth-child(3) .byte-radio-inner');
                    return r ? r.classList.contains('checked') : false;
                }""")
                if checked:
                    log.info("✅ 已选择【无封面】")
                else:
                    log.warning("⚠️ 无封面未选中，继续...")
            except Exception as e:
                log.warning(f"⚠️ 选择无封面异常: {e}")

        # Step 7: 导入文档并填写标题
        log.info("\n【Step 7】导入文档并填写标题...")
        if not import_document_and_fill_title(page, docx_path):
            log.error("❌ 导入文档或填写标题失败")
            return 1
        log.info("✅ 文档导入成功，标题已填写")

        # Step 8: 上传封面图（可选）
        if cover_path:
            log.info("\n【Step 8】上传封面图...")
            if not upload_cover(page, cover_path):
                log.error("❌ 上传封面图失败")
                return 1
            log.info("✅ 封面图上传成功")

        # Step 9: 预览并发布
        if need_preview or need_publish:
            log.info("\n【Step 9】预览并发布...")
            if not preview_and_publish(page, need_preview=need_preview, need_publish=need_publish):
                log.error("❌ 预览/发布失败")
                return 1

        # 完成
        print("\n" + "=" * 60)
        print("🎉 所有步骤完成！")
        if keep_open:
            print("💡 --wait 模式，浏览器保持打开，按 Ctrl+C 退出")
            try:
                while True:
                    human_delay(60, 60)
            except KeyboardInterrupt:
                pass
        else:
            print("💡 浏览器将保持打开，你可以手动检查和保存")
        print("=" * 60)

        return 0

    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断")
        return 130
    except Exception as e:
        log.error(f"\n❌ 发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    finally:
        browser.close()


if __name__ == '__main__':
    sys.exit(main())
