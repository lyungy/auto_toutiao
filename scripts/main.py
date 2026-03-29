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
from import_and_fill import import_document_and_fill_title, docx_has_images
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


def _select_no_cover(page):
    """
    选择【无封面】模式
    
    策略：通过 JS 查找所有 radio label，找到文本为"无封面"的那个，直接触发点击。
    不依赖 nth-child 索引，因为头条可能根据文章内容动态调整 radio 顺序。
    """
    # 先滚动到封面区域
    page.evaluate("""() => {
        const el = document.querySelector('.article-cover-radio-group');
        if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }""")
    human_delay(1, 2)

    # 方法1: JS 直接查找"无封面"文本的 label 并点击
    result = page.evaluate("""() => {
        const labels = document.querySelectorAll('.article-cover-radio-group label.byte-radio');
        for (const label of labels) {
            const text = label.textContent.trim();
            if (text.includes('无封面')) {
                label.click();
                return { found: true, text: text };
            }
        }
        return { found: false, text: null };
    }""")

    if result.get('found'):
        human_delay(0.5, 1)
        # 验证是否选中
        checked = page.evaluate("""() => {
            const labels = document.querySelectorAll('.article-cover-radio-group label.byte-radio');
            for (const label of labels) {
                if (label.textContent.trim().includes('无封面')) {
                    const inner = label.querySelector('.byte-radio-inner');
                    return inner ? inner.classList.contains('checked') : false;
                }
            }
            return false;
        }""")
        if checked:
            log.info("✅ 已选择【无封面】")
            return True
        else:
            log.warning("⚠️ 无封面点击成功但未选中，尝试 React onClick...")

    # 方法2: React onClick 方式
    result2 = page.evaluate("""() => {
        const labels = document.querySelectorAll('.article-cover-radio-group label.byte-radio');
        for (const label of labels) {
            if (label.textContent.trim().includes('无封面')) {
                const key = Object.keys(label).find(k => k.startsWith('__reactEventHandlers'));
                if (key && label[key] && label[key].onClick) {
                    label[key].onClick({
                        type: 'click', target: label, currentTarget: label,
                        preventDefault: () => {}, stopPropagation: () => {}
                    });
                    return 'react ok';
                }
                // 也尝试点击内部的 radio input
                const input = label.querySelector('input[type="radio"]');
                if (input) { input.click(); return 'input click'; }
                return 'no handler';
            }
        }
        return 'not found';
    }""")
    log.info(f"  React onClick: {result2}")
    human_delay(0.5, 1)

    # 最终验证
    checked = page.evaluate("""() => {
        const labels = document.querySelectorAll('.article-cover-radio-group label.byte-radio');
        for (const label of labels) {
            if (label.textContent.trim().includes('无封面')) {
                const inner = label.querySelector('.byte-radio-inner');
                return inner ? inner.classList.contains('checked') : false;
            }
        }
        return false;
    }""")
    if checked:
        log.info("✅ 已选择【无封面】")
        return True

    log.warning("⚠️ 无封面未选中")
    return False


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
        # 注意：先导入文档再判断，因为导入后才知道文章是否有图
        # 所以 Step 6 移到 Step 7 之后，这里先跳过

        # Step 7: 导入文档并填写标题
        log.info("\n【Step 7】导入文档并填写标题...")
        if not import_document_and_fill_title(page, docx_path):
            log.error("❌ 导入文档或填写标题失败")
            return 1
        log.info("✅ 文档导入成功，标题已填写")

        # 检查文章是否包含图片，决定封面策略
        article_has_images = docx_has_images(docx_path)
        if article_has_images:
            log.info("📸 文章内检测到图片，头条将自动选择封面，跳过封面操作")
        else:
            log.info("📄 文章内无图片")

        # Step 6: 文章没图 + 没指定封面 → 选择【无封面】
        if not article_has_images and not cover_path:
            log.info("\n【Step 6】文章无图且未提供封面，选择【无封面】模式...")
            human_delay(1, 2)
            if not _select_no_cover(page):
                log.warning("⚠️ 选择无封面失败，继续...")

        # Step 8: 上传封面图（仅文章没图 + 指定了封面时执行）
        if cover_path and not article_has_images:
            log.info("\n【Step 8】上传封面图...")
            if not upload_cover(page, cover_path):
                log.error("❌ 上传封面图失败")
                return 1
            log.info("✅ 封面图上传成功")
        elif cover_path and article_has_images:
            log.info(f"\n【Step 8】文章已有图片，跳过封面上传（指定的封面 {cover_path} 已忽略）")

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
