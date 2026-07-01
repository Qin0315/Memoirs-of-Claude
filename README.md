# ✳ Claude Conversation Viewer

将 Claude（claude.ai）/ Hermes Agent 的对话记录 JSON 导出为美观的离线 HTML 页面。

界面风格对齐 [claude.ai](https://claude.ai) 品牌设计：暖奶油色画布、珊瑚色用户气泡、衬线标题 + 无衬线正文、深色代码面板。每个对话生成一个独立 HTML 文件，附带可搜索的目录索引页。

## 特性

- **对话气泡布局** — 用户消息右对齐珊瑚色气泡，AI 回复左对齐全宽编辑式排版
- **Claude.com 风格** — 暖奶油画布 (`#faf9f5`) + 珊瑚强调色 (`#cc785c`) + Cormorant Garamond 衬线标题
- **Markdown 渲染** — 标题、列表、表格、代码块、引用块、链接全部渲染
- **工具调用展示** — `bash_tool`、`web_search`、`create_file`、`str_replace` 等按类型定制展示，含编辑前后 diff 对比
- **可选隐私脱敏** — 公开分享导出结果时可用 `--sanitize` 遮蔽本地路径、邮箱、API 密钥
- **目录索引** — 可搜索的对话列表页，显示摘要、消息数、日期
- **离线自包含** — 每个 HTML 内嵌 CSS/JS，无需联网即可查看（字体走 Google Fonts CDN，离线时回退系统字体）

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

> 需要 Python 3.8+

### 导出对话

```bash
# 基本用法：处理脚本同目录的 conversations.json
python3 convert_to_html.py

# 指定输入文件和输出目录
python3 convert_to_html.py path/to/conversations.json path/to/output_dir
```

运行后在输出目录生成：

```
output_dir/
├── index.html                          ← 目录索引（用浏览器打开这个）
├── 01_对话标题_2026-06-01.html          ← 各对话
├── 02_另一个对话_2026-06-02.html
└── ...
```

### 查看结果

```bash
# macOS
open output_dir/index.html

# Linux
xdg-open output_dir/index.html

# Windows
start output_dir/index.html
```

## 如何获取对话记录

### Claude (claude.ai)

1. 登录 [claude.ai](https://claude.ai)
2. 进入 **Settings** → **Account** → **Export Data**
3. 等待邮件收到导出链接，下载 ZIP
4. 解压后其中的 `conversations.json` 即为本工具的输入

### Hermes Agent / 其他兼容格式

只要 JSON 满足以下结构即可：

```json
[
  {
    "name": "对话标题",
    "summary": "摘要文本（可选）",
    "created_at": "2026-06-01T08:00:00Z",
    "updated_at": "2026-06-01T09:00:00Z",
    "chat_messages": [
      {
        "sender": "human",
        "created_at": "2026-06-01T08:00:00Z",
        "content": [
          {"type": "text", "text": "用户消息内容"}
        ],
        "attachments": []
      },
      {
        "sender": "assistant",
        "created_at": "2026-06-01T08:01:00Z",
        "content": [
          {"type": "text", "text": "AI 回复，支持 **Markdown**"},
          {"type": "tool_use", "name": "web_search", "input": {"query": "..."}},
          {"type": "tool_result", "name": "web_search", "content": [{"type": "text", "text": "..."}]}
        ],
        "attachments": []
      }
    ]
  }
]
```

也支持顶层为 `{"conversations": [...]}` 或单个对话对象 `{...}` 的格式。

## 命令行参数

```
python3 convert_to_html.py [input.json] [output_dir] [--sanitize]

参数:
  input            输入 JSON 文件路径（默认: 脚本同目录/conversations.json）
  output           输出目录（默认: 输入文件同目录/html_<文件名>）
  --sanitize       开启隐私脱敏（适合公开分享导出结果时使用）
```

## 隐私保护

默认**不做脱敏**，忠实渲染对话原始内容，方便你查看自己的记录。

当你需要把导出的 HTML **公开分享**（如发到网上、放进博客）时，加 `--sanitize` 选项，会自动处理以下敏感信息：

| 类型 | 处理方式 | 示例 |
|------|---------|------|
| 账号 UUID | 移除 `account` 字段 | — |
| 本地文件路径 | 替换为 `…/文件名` | `/Users/john/secret.py` → `…/secret.py` |
| 邮箱 | 用户名替换为 `***` | `john@example.com` → `***@example.com` |
| API 密钥 | 截断隐藏 | `sk-abc123...` → `sk-abc123…(已隐藏)` |

> 注意：账号 UUID 字段无论是否加 `--sanitize` 都会被移除，因为它只是内部标识，对阅读没有意义。

## 示例

`example/` 目录包含一个示例对话文件和导出结果：

```bash
# 生成示例
python3 convert_to_html.py example/conversations.json example/output

# 查看
open example/output/index.html
```

## 截图

导出效果：

- **目录页**：暖色画布上的可搜索对话列表，衬线标题
- **对话页**：用户消息为右对齐珊瑚色气泡，AI 回复为左对齐编辑式排版，工具调用显示为深色卡片
- **代码块**：JetBrains Mono 字体，深色背景，支持语法高亮配色

## 技术栈

- Python 3.8+
- [Markdown](https://python-markdown.github.io/) — Markdown → HTML 转换
- 纯 HTML/CSS/JS 输出，无前端框架依赖

## 许可证

[MIT](LICENSE)
