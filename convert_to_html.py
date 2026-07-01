#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
克劳德回忆录（Memoirs of Claude）
将 Claude / Hermes 等 AI 对话记录 JSON 解析为便于观看的离线 HTML 页面。

设计风格对齐 Claude.com（claude.ai）品牌系统：
  - 暖奶油色画布 (#faf9f5)  + 深暖墨色文字 (#141413)
  - 珊瑚色主强调 (#cc785c)  用于人话气泡与强调
  - 衬线标题 (Cormorant Garamond) + 无衬线正文 (Inter)
  - 深色产品表面 (#181715)  用于代码块 / 工具调用
  - 圆角分级：按钮 8px / 卡片 12px / 大容器 16px

用法:
    python3 convert_to_html.py [input.json] [output_dir]

若不传参，默认输入为脚本同目录下的 conversations.json，
输出到同目录下的 html_conversations/ 子目录。

隐私保护：默认不做脱敏（忠实渲染原始内容），加 --sanitize 选项可在公开分享导出结果时遮蔽本地路径、邮箱、API 密钥等。
"""
import json
import os
import re
import html
import sys
import datetime
import argparse
import hashlib
import markdown

MD_EXTENSIONS = ["fenced_code", "tables", "nl2br", "sane_lists"]


# ============================================================
# 隐私脱敏
# ============================================================

# 本地文件路径（/Users/xxx、/home/xxx、C:\xxx）→ 截断为末级，前缀替换
RE_LOCAL_PATH = re.compile(
    r'(?:/Users/[^\s\'"]+|/home/[^\s\'"]+|/root/[^\s\'"]+'
    r'|C:\\[^\s\'"]+|/mnt/[^\s\'"]+|/tmp/[^\s\'"]+)',
    re.UNICODE,
)

# 邮箱 → 保留域名，用户名哈希
RE_EMAIL = re.compile(r'[a-zA-Z0-9._%+-]+@([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})')

# API 密钥形态
RE_API_KEY = re.compile(r'(sk-[A-Za-z0-9]{8})[A-Za-z0-9]{12,}')

# UUID 形态（账号 uuid 等）
RE_UUID = re.compile(
    r'\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-'
    r'[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b'
)


def _hash_short(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:8]


def sanitize_text(s):
    """对文本做隐私脱敏，返回处理后的字符串。"""
    if not s:
        return s

    # 本地路径 → 取末级文件名
    def _path_sub(m):
        path = m.group(0)
        # 去掉结尾的引号/括号干扰
        path = re.sub(r'["\'\)\]]+$', '', path)
        base = os.path.basename(path.rstrip('/\\')) or '…'
        return f'…/{base}'

    s = RE_LOCAL_PATH.sub(_path_sub, s)

    # API 密钥 → 截断
    s = RE_API_KEY.sub(r'\1…(已隐藏)', s)

    # 邮箱 → 用户名脱敏
    s = RE_EMAIL.sub(lambda m: f'***@{m.group(1)}', s)

    return s


def sanitize_obj(obj):
    """递归对 dict / list / str 中的字符串做脱敏。"""
    if isinstance(obj, str):
        return sanitize_text(obj)
    if isinstance(obj, list):
        return [sanitize_obj(x) for x in obj]
    if isinstance(obj, dict):
        return {k: sanitize_obj(v) for k, v in obj.items()}
    return obj


# ============================================================
# 辅助函数
# ============================================================

def esc(s):
    if s is None:
        return ""
    return html.escape(str(s), quote=False)


def md_to_html(text):
    if not text:
        return ""
    try:
        return markdown.markdown(text, extensions=MD_EXTENSIONS)
    except Exception:
        return "<pre>" + esc(text) + "</pre>"


def fmt_time(ts):
    if not ts:
        return ""
    try:
        s = ts.replace("Z", "+00:00")
        dt = datetime.datetime.fromisoformat(s)
        try:
            local = dt.astimezone()
            return local.strftime("%Y-%m-%d %H:%M")
        except Exception:
            return dt.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return ts


def fmt_date(ts):
    s = fmt_time(ts)
    return s[:10] if s else ""


def safe_filename(s, max_len=50):
    if not s:
        return "未命名"
    s = re.sub(r'[\\/:*?"<>|\r\n\t]', "_", s)
    s = re.sub(r"[\s_]+", "_", s).strip("_")
    if len(s) > max_len:
        s = s[:max_len].rstrip("_")
    return s if s else "未命名"


def shorten(s, n=30):
    if not s:
        return ""
    s = s.replace("\n", " ").strip()
    return s if len(s) <= n else s[:n] + "…"


# ============================================================
# 设计令牌（Claude.com 风格）
# ============================================================

CSS = r"""
:root{
  --canvas:#faf9f5;
  --surface-soft:#f5f0e8;
  --surface-card:#efe9de;
  --surface-cream-strong:#e8e0d2;
  --surface-dark:#181715;
  --surface-dark-elevated:#252320;
  --surface-dark-soft:#1f1e1b;
  --hairline:#e6dfd8;
  --hairline-soft:#ebe6df;
  --ink:#141413;
  --body-strong:#252523;
  --body:#3d3d3a;
  --muted:#6c6a64;
  --muted-soft:#8e8b82;
  --primary:#cc785c;
  --primary-active:#a9583e;
  --primary-tint:#f3e6df;
  --accent-teal:#5db8a6;
  --accent-amber:#e8a55a;
  --on-primary:#ffffff;
  --on-dark:#faf9f5;
  --on-dark-soft:#a09d96;
  --success:#5db872;
  --warning:#d4a017;
  --error:#c64545;
  --serif:"Cormorant Garamond","EB Garamond",Garamond,"Times New Roman",serif;
  --sans:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",Roboto,sans-serif;
  --mono:"JetBrains Mono","SF Mono",Consolas,Menlo,monospace;
}
*{box-sizing:border-box;}
html{scroll-behavior:smooth;}
body{
  margin:0;padding:0;
  background:var(--canvas);color:var(--ink);
  font-family:var(--sans);font-size:15px;line-height:1.6;
  -webkit-font-smoothing:antialiased;
}

/* —— 顶部导航 —— */
.topbar{
  position:sticky;top:0;z-index:100;
  background:rgba(250,249,245,0.92);
  backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);
  border-bottom:1px solid var(--hairline);
  padding:14px 28px;display:flex;align-items:center;gap:18px;flex-wrap:wrap;
}
.topbar .brand{display:flex;align-items:center;gap:8px;font-family:var(--serif);font-size:20px;font-weight:600;letter-spacing:-0.3px;color:var(--ink);}
.topbar .brand .mark{color:var(--primary);font-size:22px;line-height:1;}
.topbar .back{color:var(--primary);text-decoration:none;font-size:13px;font-weight:500;}
.topbar .back:hover{color:var(--primary-active);}
.topbar .title{flex:1;min-width:120px;font-size:16px;font-weight:500;color:var(--ink);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.topbar .meta{font-size:12px;color:var(--muted);white-space:nowrap;}
.topbar .actions{display:flex;gap:10px;align-items:center;}
.topbar .actions a{font-size:12px;color:var(--primary);text-decoration:none;cursor:pointer;}
.topbar .actions a:hover{color:var(--primary-active);}

/* —— 容器 —— */
.container{max-width:880px;margin:0 auto;padding:32px 24px 96px;}

/* —— 摘要卡 —— */
.summary{
  background:var(--surface-card);border:1px solid var(--hairline);
  border-radius:12px;padding:24px 28px;margin-bottom:40px;
}
.summary .label{font-size:11px;font-weight:600;letter-spacing:1.5px;
  text-transform:uppercase;color:var(--muted);margin-bottom:10px;}
.summary .body{font-size:14px;color:var(--body-strong);}
.summary .body h1,.summary .body h2,.summary .body h3{font-family:var(--serif);font-weight:500;letter-spacing:-0.3px;}

/* —— 对话统计条 —— */
.stats-bar{
  display:flex;gap:24px;flex-wrap:wrap;
  padding:0 4px 24px;border-bottom:1px solid var(--hairline-soft);margin-bottom:28px;
  font-size:13px;color:var(--muted);
}
.stats-bar .stat{display:flex;align-items:baseline;gap:6px;}
.stats-bar .stat b{font-family:var(--serif);font-size:22px;font-weight:500;color:var(--ink);}

/* —— 消息通用 —— */
.msg{margin-bottom:0;padding:24px 0;border-bottom:1px solid var(--hairline-soft);}
.msg:last-child{border-bottom:none;}

/* —— AI 消息：左对齐全宽编辑式 —— */
.msg.assistant .msg-head{display:flex;align-items:center;gap:10px;margin-bottom:14px;}
.role-badge{
  display:inline-flex;align-items:center;justify-content:center;
  width:28px;height:28px;border-radius:50%;font-size:13px;font-weight:600;flex-shrink:0;
}
.msg.assistant .role-badge{background:var(--surface-dark);color:var(--on-dark);}
.msg.assistant .role-name{font-size:14px;font-weight:600;letter-spacing:0.2px;color:var(--ink);}
.msg-time{margin-left:auto;font-size:12px;color:var(--muted-soft);}
.msg.assistant .msg-body{font-size:15px;line-height:1.65;color:var(--body);}

/* —— 用户消息：右对齐气泡 —— */
.msg.human{display:flex;flex-direction:column;align-items:flex-end;}
.msg.human .msg-head{display:flex;align-items:center;gap:8px;margin-bottom:8px;}
.msg.human .role-name{font-size:12px;font-weight:500;color:var(--muted);letter-spacing:0.2px;}
.msg.human .msg-time{font-size:11px;color:var(--muted-soft);}
.bubble{
  position:relative;max-width:75%;
  background:var(--primary);color:var(--on-primary);
  padding:12px 16px;border-radius:16px 16px 4px 16px;
  font-size:15px;line-height:1.6;word-break:break-word;
  box-shadow:0 1px 2px rgba(20,20,19,0.06);
}
.bubble p{margin:0 0 10px;} .bubble p:last-child{margin-bottom:0;}
.bubble h1,.bubble h2,.bubble h3,.bubble h4{font-family:var(--serif);font-weight:500;letter-spacing:-0.3px;margin:14px 0 8px;line-height:1.2;}
.bubble h1{font-size:22px;} .bubble h2{font-size:19px;} .bubble h3{font-size:16px;} .bubble h4{font-size:15px;}
.bubble ul,.bubble ol{padding-left:22px;margin:8px 0;}
.bubble li{margin:3px 0;}
.bubble code{background:rgba(0,0,0,0.18);color:#fff;padding:1.5px 6px;border-radius:4px;font-family:var(--mono);font-size:0.84em;}
.bubble pre{background:rgba(0,0,0,0.22);border-radius:8px;padding:14px;overflow-x:auto;margin:10px 0;}
.bubble pre code{background:none;padding:0;font-size:12.5px;line-height:1.5;}
.bubble a{color:#fff;text-decoration:underline;text-decoration-color:rgba(255,255,255,0.4);text-underline-offset:2px;}
.bubble blockquote{border-left:3px solid rgba(255,255,255,0.5);margin:10px 0;padding:4px 14px;color:rgba(255,255,255,0.85);}
.bubble table{border-collapse:collapse;margin:8px 0;font-size:13px;}
.bubble th,.bubble td{border:1px solid rgba(255,255,255,0.3);padding:5px 10px;}
.bubble th{background:rgba(0,0,0,0.15);}
.bubble hr{border:none;border-top:1px solid rgba(255,255,255,0.3);margin:14px 0;}
/* 气泡内的工具调用/附件：用浅色反转，保持可读 */
.bubble .tool{background:rgba(0,0,0,0.18);border-color:rgba(255,255,255,0.2);}
.bubble .tool-head{background:rgba(0,0,0,0.22);color:#fff;border-bottom-color:rgba(255,255,255,0.15);}
.bubble .tool-head .badge{background:rgba(255,255,255,0.15);color:rgba(255,255,255,0.8);border-color:rgba(255,255,255,0.2);}
.bubble .tool-body{color:#fff;}
.bubble .tool-desc{color:rgba(255,255,255,0.7);}
.bubble .field-label{color:rgba(255,255,255,0.6);}
.bubble .tool-code{background:rgba(0,0,0,0.3);color:#fff;}
.bubble .tool-result .tool-head{background:rgba(0,0,0,0.25);}
.bubble .tool-result .tool-body{background:rgba(0,0,0,0.2);}
.bubble .tool-result-label{color:rgba(255,255,255,0.7);}
.bubble details summary{color:#fff;}
.bubble .diff-old{border-color:rgba(255,255,255,0.25);}
.bubble .diff-old .diff-label{background:rgba(0,0,0,0.2);color:#fff;}
.bubble .diff-new .diff-label{background:rgba(255,255,255,0.15);color:#fff;}
.bubble .option-chip{background:rgba(255,255,255,0.15);border-color:rgba(255,255,255,0.2);color:#fff;}
.bubble .citations{background:rgba(0,0,0,0.18);border-color:rgba(255,255,255,0.2);color:#fff;}
.bubble .cite-label{color:rgba(255,255,255,0.7);}
.bubble .cite-snippet{color:rgba(255,255,255,0.6);}
.bubble .attachments{background:rgba(0,0,0,0.18);border-color:rgba(255,255,255,0.2);}
.bubble .attach-label{color:rgba(255,255,255,0.7);}
.bubble .attach-name{color:#fff;}
.bubble .attach-meta{color:rgba(255,255,255,0.6);}
@media(max-width:680px){ .bubble{max-width:88%;} }

/* —— 正文 markdown（AI 消息） —— */
.msg-body .text-block{margin-bottom:18px;}
.msg-body .text-block:last-child{margin-bottom:0;}
.msg-body .text-block p{margin:0 0 12px;}
.msg-body .text-block p:first-child{margin-top:0;}
.msg-body .text-block p:last-child{margin-bottom:0;}
.msg-body h1,.msg-body h2,.msg-body h3,.msg-body h4{
  font-family:var(--serif);font-weight:500;letter-spacing:-0.3px;
  color:var(--ink);margin:26px 0 12px;line-height:1.2;
}
.msg-body h1{font-size:26px;} .msg-body h2{font-size:22px;} .msg-body h3{font-size:19px;} .msg-body h4{font-size:16px;}
.msg-body ul,.msg-body ol{padding-left:24px;margin:10px 0;}
.msg-body li{margin:4px 0;}
.msg-body code{background:var(--surface-dark);color:var(--on-dark);
  padding:1.5px 6px;border-radius:4px;font-family:var(--mono);font-size:0.84em;}
.msg-body pre{background:var(--surface-dark);border:1px solid var(--surface-dark-elevated);
  border-radius:12px;padding:18px;overflow-x:auto;margin:14px 0;}
.msg-body pre code{background:none;color:var(--on-dark);padding:0;font-size:13px;line-height:1.55;}
.msg-body a{color:var(--primary);text-decoration:underline;text-decoration-color:var(--hairline);
  text-underline-offset:2px;}
.msg-body a:hover{text-decoration-color:var(--primary);}
.msg-body table{border-collapse:collapse;margin:12px 0;font-size:13.5px;}
.msg-body th,.msg-body td{border:1px solid var(--hairline);padding:7px 12px;text-align:left;}
.msg-body th{background:var(--surface-card);font-weight:600;}
.msg-body blockquote{border-left:3px solid var(--primary);margin:14px 0;
  padding:6px 16px;color:var(--muted);background:var(--primary-tint);border-radius:0 6px 6px 0;}
.msg-body hr{border:none;border-top:1px solid var(--hairline);margin:24px 0;}
.msg-body img{max-width:100%;border-radius:8px;}

/* —— 工具调用 —— */
.tool{
  margin:14px 0;border-radius:12px;overflow:hidden;
  border:1px solid var(--hairline);background:var(--surface-card);
}
.tool-head{padding:8px 14px;font-size:12px;font-weight:600;display:flex;align-items:center;gap:8px;
  background:var(--surface-cream-strong);color:var(--ink);border-bottom:1px solid var(--hairline);}
.tool-head .icon{font-size:13px;}
.tool-head .name{font-family:var(--mono);font-size:12px;}
.tool-head .badge{margin-left:auto;font-size:10px;font-weight:500;letter-spacing:0.5px;
  text-transform:uppercase;color:var(--muted);background:var(--canvas);padding:2px 8px;border-radius:9999px;border:1px solid var(--hairline);}
.tool-body{padding:12px 14px;}
.tool-desc{font-size:13px;color:var(--muted);margin-bottom:8px;font-style:italic;}
.tool-field{margin:5px 0;font-size:13.5px;}
.field-label{display:inline-block;color:var(--muted);margin-right:6px;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.5px;}
.tool-code{background:var(--surface-dark);color:var(--on-dark);border:none;border-radius:8px;
  padding:12px;overflow-x:auto;font-family:var(--mono);font-size:12.5px;line-height:1.5;
  white-space:pre-wrap;word-break:break-word;max-height:460px;overflow-y:auto;}
.tool-code.json{max-height:380px;}
.tool-result{margin-top:10px;}
.tool-result .tool-head{background:var(--surface-dark);color:var(--on-dark);border-bottom:1px solid var(--surface-dark-elevated);}
.tool-result .tool-head .badge{background:var(--surface-dark-elevated);color:var(--on-dark-soft);border-color:var(--surface-dark-elevated);}
.tool-result .tool-body{background:var(--surface-dark-soft);}
.tool-result .tool-code{background:var(--surface-dark-soft);color:var(--on-dark);}
.tool-result.is-error .tool-head{background:#2a1515;color:#fca5a5;}
.tool-result.is-error .tool-head .badge{background:#3a1515;color:#fca5a5;border-color:#5b2121;}
.tool-result-label{font-size:12px;font-weight:600;margin-bottom:6px;color:var(--on-dark-soft);}
details{margin:6px 0;}
details summary{cursor:pointer;color:var(--primary);font-size:13px;user-select:none;font-weight:500;}
details summary:hover{color:var(--primary-active);}
.diff-block{margin:6px 0;border-radius:8px;overflow:hidden;}
.diff-block pre{background:var(--surface-dark);color:var(--on-dark);padding:10px;margin:0;font-size:12px;white-space:pre-wrap;word-break:break-word;}
.diff-block .diff-label{display:block;font-size:10px;padding:3px 10px;font-weight:600;letter-spacing:0.5px;text-transform:uppercase;}
.diff-old{border:1px solid #d8c4be;}
.diff-old .diff-label{background:var(--primary-tint);color:var(--primary-active);}
.diff-new{border:1px solid var(--hairline);}
.diff-new .diff-label{background:var(--surface-card);color:var(--ink);}
.options-list{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0;}
.option-chip{background:var(--canvas);border:1px solid var(--hairline);border-radius:9999px;padding:3px 12px;font-size:12px;color:var(--body-strong);}
.integration-badge{font-size:10px;background:var(--canvas);border:1px solid var(--hairline);padding:1px 8px;border-radius:9999px;font-weight:500;color:var(--muted);letter-spacing:0.3px;}

/* —— 引用来源 —— */
.citations{margin:10px 0;padding:10px 14px;background:var(--surface-card);border:1px solid var(--hairline);border-radius:8px;font-size:12px;}
.cite-label{font-weight:600;color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:0.5px;}
.citations ol{margin:6px 0 0;padding-left:20px;}
.citations li{margin:3px 0;color:var(--body);}
.cite-snippet{color:var(--muted-soft);}

/* —— 附件 —— */
.attachments{margin:10px 0;padding:12px 14px;background:var(--surface-card);border:1px solid var(--hairline);border-radius:8px;}
.attach-label{font-size:11px;font-weight:600;color:var(--muted);text-transform:uppercase;letter-spacing:0.5px;}
.attach-item{margin:8px 0;}
.attach-name{font-size:13px;font-weight:500;color:var(--ink);}
.attach-meta{color:var(--muted-soft);font-size:11px;font-weight:400;margin-left:6px;}
.attach-content{margin-top:6px;max-height:380px;overflow-y:auto;}

footer.page-footer{text-align:center;color:var(--muted-soft);font-size:12px;padding:32px 20px;border-top:1px solid var(--hairline-soft);margin-top:40px;}

/* —— 索引页 —— */
.idx-header{padding:48px 24px 24px;max-width:1100px;margin:0 auto;}
.idx-header h1{font-family:var(--serif);font-size:42px;font-weight:500;letter-spacing:-1px;margin:0 0 8px;color:var(--ink);}
.idx-header p{margin:0;color:var(--muted);font-size:15px;}
.idx-header .mark{color:var(--primary);}
.idx-container{max-width:1100px;margin:0 auto;padding:0 24px 80px;}
.search-box{width:100%;padding:12px 16px;background:var(--canvas);border:1px solid var(--hairline);
  border-radius:8px;color:var(--ink);font-family:var(--sans);font-size:14px;margin-bottom:20px;transition:border-color .15s;}
.search-box:focus{outline:none;border-color:var(--primary);box-shadow:0 0 0 3px rgba(204,120,92,0.15);}
.idx-table{width:100%;border-collapse:collapse;}
.idx-table thead th{text-align:left;padding:12px;border-bottom:2px solid var(--hairline);
  font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:1px;color:var(--muted);}
.idx-table tbody td{padding:14px 12px;border-bottom:1px solid var(--hairline-soft);vertical-align:top;}
.idx-table tbody tr{transition:background .12s;}
.idx-table tbody tr:hover{background:var(--surface-soft);}
.col-idx{width:40px;text-align:center;color:var(--muted-soft);font-family:var(--serif);font-size:16px;}
.col-title a{color:var(--ink);text-decoration:none;font-weight:600;font-size:15px;}
.col-title a:hover{color:var(--primary);}
.col-summary{color:var(--muted);font-size:13px;max-width:440px;line-height:1.5;}
.col-msgs{width:80px;text-align:center;color:var(--body);font-size:13px;}
.col-date{width:110px;color:var(--muted);font-size:13px;font-family:var(--mono);}

@media(max-width:680px){
  .container{padding:24px 16px 64px;}
  .topbar{padding:12px 16px;gap:10px;}
  .idx-header{padding:32px 16px 16px;}
  .idx-header h1{font-size:32px;}
  .idx-container{padding:0 16px 48px;}
  .col-summary{display:none;}
  .msg{padding:22px 0;}
}

/* —— 暖色滚动条 —— */
::-webkit-scrollbar{width:10px;height:10px;}
::-webkit-scrollbar-track{background:var(--surface-soft);}
::-webkit-scrollbar-thumb{background:var(--surface-cream-strong);border-radius:8px;border:2px solid var(--surface-soft);}
::-webkit-scrollbar-thumb:hover{background:var(--muted-soft);}
.tool-code::-webkit-scrollbar-track{background:var(--surface-dark);}
.tool-code::-webkit-scrollbar-thumb{background:var(--surface-dark-elevated);border-color:var(--surface-dark);}
"""


JS_TOGGLE = r"""
function toggleAllToolDetails(action){
  document.querySelectorAll('details').forEach(function(d){
    if(d.closest('.tool-code')) return;
    d.open = (action==='expand');
  });
}
"""


JS_FILTER = r"""
function filterTable(){
  var q=document.getElementById('search').value.toLowerCase();
  document.querySelectorAll('#conv-table tbody tr').forEach(function(tr){
    tr.style.display = tr.textContent.toLowerCase().indexOf(q)>=0 ? '' : 'none';
  });
}
"""


# ============================================================
# 内容块渲染
# ============================================================

def render_citations(citations):
    if not citations:
        return ""
    items = []
    for c in citations:
        # 兼容两种引用结构：
        #   1) 扁平: {title, url, snippet}
        #   2) Claude 格式: {uuid, start_index, end_index, details: {type, url, ...}}
        details = c.get("details") or {}
        title = c.get("title") or details.get("title") or details.get("text") or ""
        url = c.get("url") or c.get("link") or details.get("url") or ""
        snippet = c.get("snippet") or details.get("snippet") or c.get("text") or ""
        # 无 title 时从 URL 提取可读域名作为显示文本
        display = title
        if not display and url:
            m = re.match(r'https?://([^/]+)', url)
            display = m.group(1) if m else url
        parts = []
        if url:
            parts.append(
                f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(display)}</a>'
            )
        elif display:
            parts.append(esc(display))
        if snippet and snippet != title:
            parts.append(f'<span class="cite-snippet">{esc(snippet[:180])}</span>')
        items.append("<li>" + " — ".join(parts) + "</li>")
    return (
        '<div class="citations"><span class="cite-label">引用来源</span>'
        '<ol>' + "".join(items) + "</ol></div>"
    )


def render_tool_use(block):
    name = block.get("name") or "tool"
    inp = block.get("input") or {}
    integration = block.get("integration_name") or ""
    parts = []
    desc = inp.get("description") or ""
    if desc:
        parts.append(f'<div class="tool-desc">{esc(desc)}</div>')

    if name == "bash_tool":
        cmd = inp.get("command", "")
        parts.append(
            f'<div class="tool-field"><span class="field-label">命令</span></div>'
            f'<pre class="tool-code">{esc(cmd)}</pre>'
        )
    elif name in ("web_search", "launch_extended_search_task"):
        q = inp.get("query", "")
        parts.append(
            f'<div class="tool-field"><span class="field-label">搜索</span>'
            f'<code>{esc(q)}</code></div>'
        )
    elif name == "web_fetch":
        url = inp.get("url", "")
        parts.append(
            f'<div class="tool-field"><span class="field-label">URL</span>'
            f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(url)}</a></div>'
        )
    elif name == "view":
        path = inp.get("path", "")
        parts.append(
            f'<div class="tool-field"><span class="field-label">查看</span>'
            f'<code>{esc(path)}</code></div>'
        )
    elif name == "create_file":
        path = inp.get("path", "")
        parts.append(
            f'<div class="tool-field"><span class="field-label">创建</span>'
            f'<code>{esc(path)}</code></div>'
        )
        ft = inp.get("file_text", "")
        if ft:
            parts.append(
                '<details><summary>文件内容</summary>'
                f'<pre class="tool-code">{esc(ft)}</pre></details>'
            )
    elif name == "str_replace":
        path = inp.get("path", "")
        parts.append(
            f'<div class="tool-field"><span class="field-label">编辑</span>'
            f'<code>{esc(path)}</code></div>'
        )
        old_s = inp.get("old_str", "")
        new_s = inp.get("new_str", "")
        parts.append("<details><summary>编辑内容</summary>")
        if old_s:
            parts.append(
                f'<div class="diff-block diff-old"><span class="diff-label">替换前</span>'
                f'<pre>{esc(old_s)}</pre></div>'
            )
        if new_s:
            parts.append(
                f'<div class="diff-block diff-new"><span class="diff-label">替换后</span>'
                f'<pre>{esc(new_s)}</pre></div>'
            )
        parts.append("</details>")
    elif name == "present_files":
        fps = inp.get("filepaths", []) or []
        if fps:
            parts.append('<div class="tool-field"><span class="field-label">文件</span><ul>')
            for fp in fps:
                parts.append(f"<li><code>{esc(fp)}</code></li>")
            parts.append("</ul></div>")
    elif name == "ask_user_input_v0":
        questions = inp.get("questions", []) or []
        for qi, q in enumerate(questions, 1):
            qt = q.get("question", "")
            opts = q.get("options", []) or []
            parts.append(
                f'<div class="tool-field"><span class="field-label">问题 {qi}</span> {esc(qt)}</div>'
            )
            if opts:
                parts.append('<div class="options-list">')
                for o in opts:
                    parts.append(f'<span class="option-chip">{esc(o)}</span>')
                parts.append("</div>")
    else:
        if inp:
            parts.append("<details><summary>输入参数</summary><pre class=\"tool-code json\">")
            try:
                parts.append(esc(json.dumps(inp, ensure_ascii=False, indent=2)))
            except Exception:
                parts.append(esc(str(inp)))
            parts.append("</pre></details>")

    badge = f'<span class="badge">{esc(integration)}</span>' if integration else ""
    return (
        f'<div class="tool tool-use"><div class="tool-head">'
        f'<span class="icon">✳</span><span class="name">{esc(name)}</span>{badge}</div>'
        f'<div class="tool-body">{"".join(parts)}</div></div>'
    )


def render_tool_result(block):
    name = block.get("name") or "tool"
    is_error = block.get("is_error", False)
    content = block.get("content")
    texts = []
    if isinstance(content, list):
        for it in content:
            if isinstance(it, dict):
                t = it.get("text", "")
                if t:
                    texts.append(t)
            elif isinstance(it, str):
                texts.append(it)
    elif isinstance(content, str):
        texts.append(content)
    elif content is not None:
        texts.append(str(content))
    result_text = "\n".join(texts)
    display = result_text
    pre_cls = "tool-code"
    try:
        parsed = json.loads(result_text)
        display = json.dumps(parsed, ensure_ascii=False, indent=2)
        pre_cls = "tool-code json"
    except Exception:
        pass

    err_cls = " is-error" if is_error else ""
    label = "出错" if is_error else "结果"
    if len(display) > 1800:
        body = (
            f'<details><summary>{label}（{len(display)} 字符）</summary>'
            f'<pre class="{pre_cls}">{esc(display)}</pre></details>'
        )
    else:
        body = f'<div class="tool-result-label">{label}</div><pre class="{pre_cls}">{esc(display)}</pre>'
    return (
        f'<div class="tool tool-result{err_cls}"><div class="tool-head">'
        f'<span class="icon">↳</span><span class="name">{esc(name)}</span></div>'
        f'<div class="tool-body">{body}</div></div>'
    )


def render_attachments(attachments):
    if not attachments:
        return ""
    parts = ['<div class="attachments"><span class="attach-label">附件</span>']
    for a in attachments:
        fn = a.get("file_name", "") or "未命名文件"
        ft = a.get("file_type", "") or ""
        ec = a.get("extracted_content", "") or ""
        size = a.get("file_size", 0) or 0
        size_str = f"{size} bytes" if size else ""
        meta = " · ".join(x for x in [ft, size_str] if x)
        parts.append(
            f'<div class="attach-item"><div class="attach-name">{esc(fn)}'
            f'<span class="attach-meta">{esc(meta)}</span></div>'
        )
        if ec:
            if len(ec) > 2500:
                parts.append(
                    f'<details><summary>内容</summary><pre class="tool-code attach-content">{esc(ec)}</pre></details>'
                )
            else:
                parts.append(
                    f'<pre class="tool-code attach-content">{esc(ec)}</pre>'
                )
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


def render_content_blocks(content):
    if not content:
        return ""
    parts = []
    for b in content:
        btype = b.get("type")
        if btype == "text":
            text = b.get("text", "")
            parts.append(f'<div class="text-block">{md_to_html(text)}</div>')
            cit = b.get("citations") or []
            if cit:
                parts.append(render_citations(cit))
        elif btype == "tool_use":
            parts.append(render_tool_use(b))
        elif btype == "tool_result":
            parts.append(render_tool_result(b))
        else:
            parts.append(
                f'<details><summary>未知块类型: {esc(btype)}</summary>'
                f'<pre class="tool-code">{esc(json.dumps(b, ensure_ascii=False, indent=2)[:3000])}</pre></details>'
            )
    return "".join(parts)


# ============================================================
# 页面渲染
# ============================================================

def render_message(m, idx):
    sender = m.get("sender", "unknown")
    role_cls = "human" if sender == "human" else "assistant"
    role_label = "你" if sender == "human" else "AI"
    time_str = fmt_time(m.get("created_at"))
    body_html = render_content_blocks(m.get("content"))
    att_html = render_attachments(m.get("attachments"))

    if role_cls == "human":
        # 右对齐气泡
        return f"""
<article class="msg human" id="msg-{idx}">
  <div class="msg-head">
    <span class="role-name">{esc(role_label)}</span>
    <span class="msg-time">{esc(time_str)}</span>
  </div>
  <div class="bubble">
    {body_html}
    {att_html}
  </div>
</article>"""
    else:
        # AI 左对齐全宽
        return f"""
<article class="msg assistant" id="msg-{idx}">
  <div class="msg-head">
    <span class="role-badge">✦</span>
    <span class="role-name">{esc(role_label)}</span>
    <span class="msg-time">{esc(time_str)}</span>
  </div>
  <div class="msg-body">
    {body_html}
    {att_html}
  </div>
</article>"""


def render_conversation_html(conv, idx):
    name = conv.get("name", "") or "未命名对话"
    summary = conv.get("summary", "") or ""
    created = fmt_time(conv.get("created_at"))
    updated = fmt_time(conv.get("updated_at"))
    messages = conv.get("chat_messages", []) or []
    msgs_html = "\n".join(render_message(m, i) for i, m in enumerate(messages))
    n_human = sum(1 for m in messages if m.get("sender") == "human")
    n_ai = sum(1 for m in messages if m.get("sender") == "assistant")

    summary_html = ""
    if summary:
        summary_html = (
            '<div class="summary"><div class="label">摘要</div>'
            f'<div class="body">{md_to_html(summary)}</div></div>'
        )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(shorten(name, 50))}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;500;600&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<header class="topbar">
  <a class="back" href="index.html">← 目录</a>
  <span class="brand"><span class="mark">✳</span></span>
  <span class="title" title="{esc(name)}">{esc(name)}</span>
  <span class="meta">{esc(fmt_date(updated))}</span>
  <span class="actions">
    <a onclick="toggleAllToolDetails('expand')">展开</a>
    <a onclick="toggleAllToolDetails('collapse')">折叠</a>
  </span>
</header>
<div class="container">
{summary_html}
<div class="stats-bar">
  <span class="stat"><b>{len(messages)}</b> 条消息</span>
  <span class="stat"><b>{n_human}</b> 条提问</span>
  <span class="stat"><b>{n_ai}</b> 条回复</span>
</div>
{msgs_html}
</div>
<footer class="page-footer">克劳德回忆录 · 创建于 {esc(created)} · 更新于 {esc(updated)}</footer>
<script>{JS_TOGGLE}</script>
</body>
</html>"""


def render_index(convs, file_infos):
    rows = []
    for idx, (conv, fname) in enumerate(zip(convs, file_infos)):
        name = conv.get("name", "") or "未命名对话"
        summary = conv.get("summary", "") or ""
        updated = fmt_time(conv.get("updated_at"))
        n_msgs = len(conv.get("chat_messages", []) or [])
        summary_plain = re.sub(r"[#*`>\-\[\]()!]", "", summary)
        summary_plain = re.sub(r"\s+", " ", summary_plain).strip()
        if len(summary_plain) > 140:
            summary_plain = summary_plain[:140] + "…"
        rows.append(
            f'<tr><td class="col-idx">{idx + 1}</td>'
            f'<td class="col-title"><a href="{esc(fname)}">{esc(name)}</a></td>'
            f'<td class="col-summary">{esc(summary_plain)}</td>'
            f'<td class="col-msgs">{n_msgs}</td>'
            f'<td class="col-date">{esc(fmt_date(updated))}</td></tr>'
        )
    rows_html = "\n".join(rows)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>克劳德回忆录</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;500;600&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<header class="idx-header">
  <h1><span class="mark">✳</span> 克劳德回忆录</h1>
  <p>共 {len(convs)} 个对话 · 点击标题查看详情</p>
</header>
<div class="idx-container">
  <input class="search-box" type="text" id="search" placeholder="搜索标题或摘要…" oninput="filterTable()">
  <table id="conv-table" class="idx-table">
    <thead><tr><th>#</th><th>标题</th><th>摘要</th><th>消息</th><th>日期</th></tr></thead>
    <tbody>{rows_html}</tbody>
  </table>
</div>
<script>{JS_FILTER}</script>
</body>
</html>"""


# ============================================================
# 主流程
# ============================================================

def resolve_io(args):
    """确定输入文件与输出目录。"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if args.input:
        src = os.path.abspath(args.input)
    else:
        src = os.path.join(script_dir, "conversations.json")
    if args.output:
        out_dir = os.path.abspath(args.output)
    else:
        base = os.path.splitext(os.path.basename(src))[0]
        out_dir = os.path.join(os.path.dirname(src), f"html_{base}")
    return src, out_dir


def main():
    parser = argparse.ArgumentParser(
        description="克劳德回忆录 — 将 AI 对话记录 JSON 解析为 Claude 风格 HTML"
    )
    parser.add_argument("input", nargs="?", help="输入 JSON 文件路径（默认: 脚本目录/conversations.json）")
    parser.add_argument("output", nargs="?", help="输出目录（默认: 输入文件同目录/html_<文件名>）")
    parser.add_argument("--sanitize", action="store_true", help="开启隐私脱敏：遮蔽本地路径、邮箱、API 密钥等（适合公开分享导出结果时使用）")
    args = parser.parse_args()

    src, out_dir = resolve_io(args)
    if not os.path.isfile(src):
        print(f"错误：找不到输入文件 {src}", file=sys.stderr)
        sys.exit(1)

    with open(src, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 兼容：顶层可能是 dict（含 conversations 列表）或直接 list
    if isinstance(data, dict):
        if "conversations" in data:
            data = data["conversations"]
        elif "chat_messages" in data:
            data = [data]
        else:
            print("错误：无法识别的 JSON 结构", file=sys.stderr)
            sys.exit(1)
    if not isinstance(data, list):
        print("错误：JSON 顶层不是列表", file=sys.stderr)
        sys.exit(1)

    sanitize = args.sanitize
    os.makedirs(out_dir, exist_ok=True)

    file_infos = []
    used = {}
    for idx, conv in enumerate(data):
        if sanitize:
            # 脱敏：移除账号字段，处理消息文本
            conv = {k: v for k, v in conv.items() if k not in ("account",)}
            conv = sanitize_obj(conv)

        name = conv.get("name", "") or "未命名对话"
        updated = conv.get("updated_at", "") or ""
        date_part = fmt_date(updated)
        title_part = safe_filename(name, 50)
        fname = f"{idx + 1:02d}_{title_part}"
        if date_part:
            fname += f"_{date_part}"
        fname += ".html"
        base = fname
        n = 2
        while fname in used:
            fname = f"{base[:-5]}_{n}.html"
            n += 1
        used[fname] = True

        html_content = render_conversation_html(conv, idx)
        with open(os.path.join(out_dir, fname), "w", encoding="utf-8") as f:
            f.write(html_content)
        file_infos.append(fname)
        print(f"[{idx + 1:2d}/{len(data)}] {fname}  ({len(conv.get('chat_messages', []))} msgs)")

    index_path = os.path.join(out_dir, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(render_index(data, file_infos))

    print(f"\n索引 : {index_path}")
    print(f"目录 : {out_dir}")
    print(f"共生成 {len(data)} 个对话 + 1 个索引" + ("（已脱敏）" if sanitize else ""))


if __name__ == "__main__":
    main()
