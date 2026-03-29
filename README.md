# 头条自动发布系统 (auto_toutiao)

基于 Playwright + CDP 的头条文章自动发布工具，复用已有浏览器会话，模拟人类操作行为。

## 项目结构

```
auto_toutiao/
├── config.yaml                  # 配置文件（CDP地址、头条URL）
├── README.md                    # 本文件
├── .gitignore
├── data/
│   ├── test-article.docx        # 测试文档（无图）
│   ├── jf.jpeg                  # 测试封面
│   ├── images/                  # 文章配图目录
│   ├── debug/                   # 调试截图
│   └── logs/                    # 运行日志
└── scripts/
    ├── common.py                # 公共模块（浏览器连接、自然人模拟、工具函数）
    ├── main.py                  # 主入口
    ├── check_login.py           # 交互点1：检查登录状态
    ├── navigate_to_publish.py   # 交互点2：点击发布作品 → 写文章
    ├── import_and_fill.py       # 交互点3+4+5：文档导入 + 填写标题 + 图片检测
    ├── upload_cover.py          # 交互点6：封面图上传
    ├── preview_publish.py       # 预览并发布
    └── gen_article.py           # 文章生成工具（docx + 内嵌图片）
```

## 使用方式

```bash
# 导入无图文章 → 自动选择【无封面】
python3 scripts/main.py -f data/test-article.docx

# 导入有图文章 → 头条自动选封面，-c 被忽略
python3 scripts/main.py -f data/含图文章.docx -c data/jf.jpeg

# 导入无图文章 + 指定封面
python3 scripts/main.py -f data/test-article.docx -c data/jf.jpeg

# 导入 + 预览（模拟滚动阅读）
python3 scripts/main.py -f data/test-article.docx -p

# 导入 + 预览 + 发布
python3 scripts/main.py -f data/test-article.docx -p -pub

# 完成后保持浏览器打开
python3 scripts/main.py -f data/test-article.docx --wait
```

### CLI 参数

| 参数 | 缩写 | 必填 | 说明 |
|------|------|------|------|
| `--file` | `-f` | ✅ | docx 文件路径 |
| `--cover` | `-c` | ❌ | 封面图片路径（JPEG/PNG），仅无图文章生效 |
| `--preview` | `-p` | ❌ | 预览文章（模拟人类滚动阅读） |
| `--publish` | `-pub` | ❌ | 发布文章（自动先预览） |
| `--wait` | `-w` | ❌ | 完成后保持浏览器打开 |

### 封面策略

头条会在导入文档时自动提取文章内图片作为封面。系统根据文章内容自动决定封面行为：

| 文章内容 | `-c` 参数 | 行为 |
|----------|-----------|------|
| 有图（≥1张） | 任意 | 跳过封面操作，头条自动选图（1张和2张→单图，≥3张→三图） |
| 无图 | 未指定 | 选择【无封面】 |
| 无图 | 已指定 | 上传指定封面图 |

## 前置条件

1. 浏览器已登录头条（toutiao.com）
2. OpenClaw Browser 已启动（CDP 端口 18800）
3. Python 3.10+，安装依赖：

```bash
pip install playwright python-docx pyyaml
playwright install chromium
```

## 发布流程

| Step | 说明 | 关键逻辑 |
|------|------|----------|
| 1 | 连接浏览器（CDP，失败自动启动） | `connect_over_cdp` |
| 2 | 获取页面 | 复用已有 tab |
| 3 | 打开头条首页 | `https://www.toutiao.com/` |
| 4 | 检查登录状态 | `.user-icon span` / `.publisher-icon` |
| 5 | 悬停【发布作品】→ 点击【写文章】 | JS click 绕过可见性检查 |
| 6 | 无图+无封面 → 选择【无封面】 | **导入前执行**，Playwright click |
| 7 | 文档导入 + 填写标题 | `.doc-import button` → 文件上传 → 标题输入 |
| 8 | 上传封面图（仅无图文章） | React onClick 触发上传 |
| 9 | 预览并发布（可选） | iframe 滚动 → 确认发布 |

### 执行顺序说明

**Step 6 必须在 Step 7 之前执行。** 原因：导入文档后头条页面 DOM 会大幅变化（出现 AI 助手抽屉、封面模式切换等），导致 radio 选择器失效。在导入前选择【无封面】时 DOM 结构最简单，Playwright 原生 click 可以正常工作。

图片检测通过 `docx_has_images()` 在导入前完成（读取 `docx.inline_shapes`），无需操作页面。

## 技术要点

### 导入后关闭 AI 助手抽屉

头条发布页导入文档后会自动展开 AI 助手侧栏，遮挡文档导入按钮。系统会自动尝试关闭：
1. 点击关闭按钮（3 种选择器尝试）
2. JS 隐藏（`display: none`）

### byte-radio 封面选择

封面选项是 React 管理的自定义 radio 组件（ByteDance byte-radio），状态由 `.byte-radio-inner` 的 `checked` CSS class 控制。

**踩坑记录：**
- `label.click()` / `input.click()` → 不触发 React 事件
- `page.mouse.click(x, y)` → CDP 事件不被 React 接收
- `dispatchEvent(new MouseEvent('click'))` → `isTrusted: false`，React 忽略
- 修改 DOM class → UI 变了但 React state 没变
- React fiber `onChangeValue()` → state 变了但不触发重渲染

**最终方案：在导入前 DOM 干净时直接 `locator.click()`，绕过所有问题。**

### iframe 滚动

预览区域是 iframe，通过 `element_handle()` → `content_frame()` → `frame.evaluate()` 操作滚动。

### React onClick 绕过

部分按钮（封面上传、预览发布）在导入后不响应 Playwright click，需通过 `__reactEventHandlers__` 或 `__reactProps` 直接调用 onClick：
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

## 生成文章

```bash
# 生成带配图的 docx 文章
python3 scripts/gen_article.py
```

`gen_article.py` 可从模板生成 docx 文章，通过 `run.add_picture()` 内嵌图片到段落中，图片以 `inline_shapes` 形式存储，头条导入时会自动提取。

## 参考项目

技术架构参考：`/Users/agent/Workspace/auto_wechat_mp`
