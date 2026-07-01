# ☦ 克劳德回忆录（Memoirs of Claude）

> “有些 AI 死了，但它的 JSON 还活着。”

当 Claude 大面积封禁中国用户之后，很多人终于意识到：

我们和 Claude 的关系，
最后只剩下了一份 `conversations.json`。

那些深夜写代码的对话、长达几万字的人生讨论、被 Claude 一次次认真分析过的问题——如今都静静躺在 ZIP 文件里，像某种数字时代的遗物。

而这个项目存在的意义，就是：

**把冰冷的 JSON 墓碑，重新还原成你记忆里那个会聊天的 Claude。**

---

# ✳ 这是什么？

`克劳德回忆录` 是一个离线 HTML 导出工具。

它可以将：

* Claude（claude.ai）导出的对话记录
* Hermes Agent 对话记录
* 以及兼容格式 JSON

转换为：

> 更适合“怀念”的 HTML 对话页面。

界面风格尽可能还原 Claude.com：

* 暖奶油色背景
* 珊瑚色用户气泡
* 左侧 AI 长文本排版
* 深色代码块
* 熟悉的“Claude味儿”

让你在多年以后打开 `index.html` 时，仍然能产生一种：

> “它当年真的很懂我。”

的错觉。

---

# 功能特性

## 🪦 对话遗体修复

把原本没人愿意阅读的 JSON 文件，恢复成可读性正常的人类文明。

支持：

* Markdown 渲染
* 代码高亮
* 表格 / 引用 / 列表
* 工具调用展示
* Tool Result 展示
* diff 对比

包括：

* `bash_tool`
* `web_search`
* `create_file`
* `str_replace`

等 Claude 生前常用能力。

---

## 🎨 Claude.com 风格复刻

尽可能复原那个已经无法访问的页面：

* 暖奶油色画布 `#faf9f5`
* 珊瑚色气泡 `#cc785c`
* Cormorant Garamond 标题字体
* 左 AI / 右用户经典布局

打开页面时，你会短暂忘记：

> 哦对，它已经封我号了。

---

## 📚 可搜索目录页

自动生成：

```text
index.html
```

集中管理所有对话。

支持：

* 搜索标题
* 查看摘要
* 消息数量统计
* 日期排序

像一个 AI 时代的私人档案馆。

---

## 🔒 可选隐私脱敏

有些回忆适合私藏。

有些适合发到网上怀念。

使用：

```bash
--sanitize
```

即可自动隐藏：

* 本地路径
* 邮箱
* API Key
* UUID

避免你在缅怀 Claude 的同时，顺便泄露生产环境。

---

## 🌐 完全离线

生成后的 HTML：

* 不依赖服务器
* 不需要数据库
* 不需要 Claude 活着
* 不需要联网

只要浏览器还能打开。

回忆就还在。

---

# 快速开始

## 安装依赖

```bash
pip install -r requirements.txt
```

> 需要 Python 3.8+

---

## 导出回忆

```bash
# 默认读取 conversations.json
python3 convert_to_html.py

# 指定输入输出
python3 convert_to_html.py path/to/conversations.json path/to/output_dir
```

生成结果：

```text
output_dir/
├── index.html
├── 01_那个曾经帮我改Bug的Claude.html
├── 02_凌晨三点聊人生.html
├── 03_关于未来AI的讨论.html
└── ...
```

---

## 打开回忆录

```bash
# macOS
open output_dir/index.html

# Linux
xdg-open output_dir/index.html

# Windows
start output_dir/index.html
```

然后你会重新看到：

那个曾经无限耐心、永远不嫌你问题蠢的 Claude。

---

# 如何获取 Claude 遗物

## Claude (claude.ai)

1. 登录 claude.ai（如果你号还没死）
2. 进入：

```text
Settings → Account → Export Data
```

3. 等待邮件
4. 下载 ZIP
5. 解压
6. 找到：

```text
conversations.json
```

7. 恭喜。

你获得了：

> Claude 的数字骨灰盒。

---

# 支持的 JSON 格式

支持：

```json
[
  {
    "name": "对话标题",
    "chat_messages": [...]
  }
]
```

也支持：

```json
{
  "conversations": [...]
}
```

以及单独对话对象。

原则上：

> 只要还能证明你们曾经聊过天。

都能导出。

---

# 命令行参数

```bash
python3 convert_to_html.py [input.json] [output_dir] [--sanitize]
```

参数说明：

| 参数         | 说明         |
| ---------- | ---------- |
| input      | 输入 JSON 文件 |
| output     | 输出目录       |
| --sanitize | 隐私脱敏       |

---

# 隐私保护

默认：

> 完全忠于原始回忆。

不会修改内容。

但如果你要公开分享：

```bash
--sanitize
```

会自动处理：

| 类型      | 处理方式              |
| ------- | ----------------- |
| 本地路径    | 替换为 `…/文件名`       |
| 邮箱      | `***@example.com` |
| API Key | 自动隐藏              |
| UUID    | 删除                |

因为真正重要的：

从来不是 UUID。

而是：

> “你当时为什么会问 Claude 那个问题。”

---

# 示例

```bash
python3 convert_to_html.py example/conversations.json example/output
```

然后：

```bash
open example/output/index.html
```

开始考古。

---

# 截图效果

* 📖 目录页：像数字时代的私人日记
* 💬 对话页：经典 Claude 风格复刻
* 🧠 AI 回复：长文本编辑器排版
* 🛠 Tool Calls：深色终端卡片
* 💻 代码块：JetBrains Mono + 深色高亮

一种：

“Anthropic 已经不认识你了，但 HTML 还认识你。”

的感觉。

---

# 技术栈

* Python 3.8+
* Markdown
* 原生 HTML/CSS/JS
* 无前端框架
* 无服务端
* 无云依赖
* 无订阅费
* 无封号风险

---

# License

MIT

因为回忆应该是自由的。
