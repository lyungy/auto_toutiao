# 头条自动发布系统 (auto_toutiao)

基于 Playwright + CDP 的头条文章自动发布工具，复用已有浏览器会话，模拟人类操作行为。

## 项目结构

```
auto_toutiao/
├── config.yaml                  # 配置文件
├── README.md                    # 本文件
├── .gitignore
├── data/
│   └── debug/                   # 调试截图
└── scripts/
    ├── common.py                # 公共模块
    ├── main.py                  # 主入口
    ├── check_login.py           # 交互点1：检查登录状态
    ├── navigate_to_publish.py   # 交互点2：点击发布作品
    ├── import_and_fill.py       # 交互点3+4+5：文档导入 + 填写标题
    └── upload_cover.py          # 占位：封面上传（TODO）
```

## 使用方式

```bash
# 基础用法
python3 scripts/main.py -f data/test-article.docx

# 带封面图
python3 scripts/main.py -f data/test-article.docx -c data/jf.jpeg

# 完成后保持浏览器打开
python3 scripts/main.py -f data/test-article.docx -c data/jf.jpeg --wait
```

## 前置条件

1. 浏览器已登录头条（toutiao.com）
2. OpenClaw Browser 已启动（CDP 端口 18800）
3. Python 3.10+，安装 playwright + python-docx

```bash
pip install playwright python-docx pyyaml
playwright install chromium
```

## 发布流程

1. 打开头条首页，检查登录状态
2. 点击【发布作品】→ 悬停展开 → 点击【写文章】（新标签页）
3. 点击【文档导入】图标，弹出上传浮层
4. 上传 docx 文件，等待导入完成
5. 打字机模式填写文章标题
6. （可选）上传封面图（单图模式）

## 参考项目

技术架构参考：`/Users/agent/Workspace/auto_wechat_mp`
