# 头条自动发布系统 (auto_toutiao)

基于 Playwright + CDP 的头条文章自动发布工具，复用已有浏览器会话，模拟人类操作行为。

## 项目结构

```
auto_toutiao/
├── config.yaml                  # 配置文件（CDP地址、头条URL）
├── README.md                    # 本文件
├── .gitignore
├── data/
│   ├── test-article.docx        # 测试文档
│   ├── jf.jpeg                  # 测试封面
│   ├── debug/                   # 调试截图
│   └── logs/                    # 运行日志
└── scripts/
    ├── common.py                # 公共模块（浏览器连接、自然人模拟、工具函数）
    ├── main.py                  # 主入口
    ├── check_login.py           # 交互点1：检查登录状态
    ├── navigate_to_publish.py   # 交互点2：点击发布作品 → 写文章
    ├── import_and_fill.py       # 交互点3+4+5：文档导入 + 填写标题
    ├── upload_cover.py          # 交互点6：封面图上传
    └── preview_publish.py       # 预览并发布
```

## 使用方式

```bash
# 导入文章（无封面，自动选择【无封面】）
python3 scripts/main.py -f data/test-article.docx

# 导入文章 + 封面图
python3 scripts/main.py -f data/test-article.docx -c data/jf.jpeg

# 导入 + 封面 + 预览（模拟滚动阅读）
python3 scripts/main.py -f data/test-article.docx -c data/jf.jpeg -p

# 导入 + 封面 + 预览 + 发布
python3 scripts/main.py -f data/test-article.docx -c data/jf.jpeg -p -pub

# 完成后保持浏览器打开
python3 scripts/main.py -f data/test-article.docx --wait
```

### CLI 参数

| 参数 | 缩写 | 必填 | 说明 |
|------|------|------|------|
| `--file` | `-f` | ✅ | docx 文件路径 |
| `--cover` | `-c` | ❌ | 封面图片路径（JPEG/PNG），不传则选【无封面】 |
| `--preview` | `-p` | ❌ | 预览文章（模拟人类滚动阅读） |
| `--publish` | `-pub` | ❌ | 发布文章（自动先预览） |
| `--wait` | `-w` | ❌ | 完成后保持浏览器打开 |

## 前置条件

1. 浏览器已登录头条（toutiao.com）
2. OpenClaw Browser 已启动（CDP 端口 18800）
3. Python 3.10+，安装依赖：

```bash
pip install playwright python-docx pyyaml
playwright install chromium
```

## 发布流程

| Step | 说明 | 选择器 |
|------|------|--------|
| 1 | 连接浏览器（CDP，失败自动启动） | — |
| 2 | 获取页面 | — |
| 3 | 打开头条首页 | `https://www.toutiao.com/` |
| 4 | 检查登录状态 | `.user-icon span` / `.publisher-icon` |
| 5 | 悬停【发布作品】→ 点击【写文章】 | `.publisher-icon` → `.publish-list a` |
| 6 | 无封面 → 选择【无封面】 | `.article-cover-radio-group label:nth-child(3)` |
| 7 | 文档导入 + 填写标题 | `.doc-import button` → `textarea[placeholder*="标题"]` |
| 8 | 上传封面图（可选） | `.article-cover-add` → `.btn-upload-handle input[type=file]` |
| 9 | 预览并发布（可选） | `button.publish-btn-last` → iframe 滚动 |

## 技术要点

### React 事件系统
头条发布页的 React 组件不响应 Playwright 原生 click，需通过 `__reactEventHandlers__` 调用 onClick：
```python
page.evaluate("""() => {
    const el = document.querySelector('.selector');
    const key = Object.keys(el).find(k => k.startsWith('__reactEventHandlers'));
    if (key && el[key]?.onClick) {
        el[key].onClick({ type: 'click', target: el, currentTarget: el,
                          preventDefault: () => {}, stopPropagation: () => {} });
    }
}""")
```

### byte-radio 组件
封面选项是假 radio，状态由 `.byte-radio-inner` 的 `checked` CSS class 控制。选中需在文档导入前通过 Playwright click 切换，避免验证拦截。

### iframe 滚动
预览区域是 iframe，需通过 `element_handle()` → `content_frame()` → `frame.evaluate()` 操作。

## 参考项目

技术架构参考：`/Users/agent/Workspace/auto_wechat_mp`
