#!/usr/bin/env python3
"""
头条自动发布系统 - 主入口
"""

import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import ToutiaoBrowser, human_delay, human_mouse_move_to_element, log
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
    
    正确链路：RadioGroup.stateNode.onChangeValue("1")
      → RadioGroup.setState({ value: "1" })
      → React 重渲染 → 各 Radio 的 checked class 更新
    """
    # 滚动到封面区域
    page.evaluate("""() => {
        const el = document.querySelector('.article-cover-radio-group');
        if (el) el.scrollIntoView({ behavior: 'instant', block: 'center' });
    }""")
    human_delay(1, 2)

    result = page.evaluate("""() => {
        const radios = document.querySelectorAll('.article-cover-radio-group label.byte-radio');
        let noCoverLabel = null;
        for (const label of radios) {
            const text = label.querySelector('.byte-radio-inner-text')?.textContent?.trim();
            if (text === '无封面') { noCoverLabel = label; break; }
        }
        if (!noCoverLabel) return { ok: false, reason: 'not found' };
        
        const fiberKey = Object.keys(noCoverLabel).find(k => k.startsWith('__reactInternalInstance') || k.startsWith('__reactFiber'));
        if (!fiberKey) return { ok: false, reason: 'no fiber' };
        
        let fiber = noCoverLabel[fiberKey];
        let depth = 0;
        
        // 找 depth 7 的 RadioGroup stateNode，调 onChangeValue
        while (fiber && depth < 15) {
            if (depth === 7 && fiber.stateNode && typeof fiber.stateNode.onChangeValue === 'function') {
                try {
                    fiber.stateNode.onChangeValue('1');
                    return { ok: true, method: 'RadioGroup.onChangeValue(1)', beforeState: fiber.stateNode.state };
                } catch(e) {
                    return { ok: false, reason: 'onChangeValue error: ' + e.message };
                }
            }
            fiber = fiber.return;
            depth++;
        }
        
        // 兜底: 调 onTypeChange
        fiber = noCoverLabel[fiberKey];
        depth = 0;
        while (fiber && depth < 15) {
            if (fiber.memoizedProps && typeof fiber.memoizedProps.onTypeChange === 'function') {
                try {
                    fiber.memoizedProps.onTypeChange('1');
                    return { ok: true, method: 'onTypeChange(1)', depth };
                } catch(e) {}
            }
            fiber = fiber.return;
            depth++;
        }
        
        return { ok: false, reason: 'no handler found' };
    }""")
    
    log.info(f"  封面切换: {result}")
    human_delay(1, 2)

    # 验证：检查 RadioGroup state 和 DOM
    verify = page.evaluate("""() => {
        const radios = document.querySelectorAll('.article-cover-radio-group label.byte-radio');
        let domChecked = null;
        let radioGroupValue = null;
        
        for (const label of radios) {
            const text = label.querySelector('.byte-radio-inner-text')?.textContent?.trim();
            if (text === '无封面') {
                domChecked = label.querySelector('.byte-radio-inner')?.classList?.contains('checked') || false;
            }
        }
        
        // 找 RadioGroup state
        const firstLabel = radios[0];
        if (firstLabel) {
            const fk = Object.keys(firstLabel).find(k => k.startsWith('__reactInternalInstance') || k.startsWith('__reactFiber'));
            if (fk) {
                let f = firstLabel[fk];
                let d = 0;
                while (f && d < 15) {
                    if (d === 7 && f.stateNode?.state?.value !== undefined) {
                        radioGroupValue = f.stateNode.state.value;
                        break;
                    }
                    f = f.return;
                    d++;
                }
            }
        }
        
        return { domChecked, radioGroupValue };
    }""")
    
    log.info(f"  验证: DOM checked={verify.get('domChecked')}, RadioGroup value={verify.get('radioGroupValue')}")

    # 以 RadioGroup state 为准
    if verify.get('radioGroupValue') == '1':
        log.info("✅ 封面已切换为【无封面】(RadioGroup state)")
        return True
    elif verify.get('domChecked'):
        log.info("✅ 已选择【无封面】(DOM)")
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
