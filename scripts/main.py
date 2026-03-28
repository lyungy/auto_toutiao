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


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='头条自动发布系统')
    parser.add_argument('--file', '-f', required=True, help='docx 文件路径')
    parser.add_argument('--cover', '-c', help='封面图片路径（可选，支持 JPEG/PNG）')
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
    keep_open = args.wait

    log.info(f"📄 文章文件: {docx_path}")
    if cover_path:
        log.info(f"🖼️ 封面图片: {cover_path}")
    print()

    if not os.path.exists(docx_path):
        log.error(f"❌ 文件不存在: {docx_path}")
        return 1

    if not docx_path.lower().endswith('.docx'):
        log.error("❌ 仅支持 .docx 格式")
        return 1

    # 验证封面文件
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

        # Step 2: 获取或创建页面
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
            # 打开头条首页
            log.info("\n【Step 3】打开头条首页...")
            if not browser.open_home():
                log.error("❌ 打开页面失败")
                return 1

            # Step 4: 检查登录状态
            log.info("\n【Step 4】检查登录状态...")
            login_result = check_login_status(page)
            if not login_result['logged_in']:
                log.error(f"❌ {login_result['message']}")
                log.error("⚠️ 请先在浏览器中登录头条，然后重新运行程序")
                return 1

            log.info(f"✅ {login_result['message']}")

            # Step 5: 导航到发布页面
            log.info("\n【Step 5】点击【发布作品】，进入发布页面...")
            success, new_page = navigate_to_publish(page)
            if not success:
                log.error("❌ 导航失败")
                return 1
            if new_page:
                page = new_page
                browser.page = new_page
            log.info("✅ 成功进入发布页面")

        # Step 6: 导入文档并填写标题
        log.info("\n【Step 6】导入文档并填写标题...")
        if not import_document_and_fill_title(page, docx_path):
            log.error("❌ 导入文档或填写标题失败")
            return 1
        log.info("✅ 文档导入成功，标题已填写")

        # Step 7: 上传封面图（可选）
        if cover_path:
            log.info("\n【Step 7】上传封面图...")
            if not upload_cover(page, cover_path):
                log.error("❌ 上传封面图失败")
                return 1
            log.info("✅ 封面图上传成功")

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
