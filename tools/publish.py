#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键发布博客文章。

用法：
    双击 发布文章.cmd          -> 新建一篇（写完自动更新列表并推送）
    python tools/publish.py --rebuild   -> 只重建列表（手改过文章后使用）
    python tools/publish.py --preview   -> 只重建列表，不提交

约定：
    blog/posts/*.html   每篇文章一个文件，头部用 <meta> 描述元信息
    <!-- AUTO:POSTS:START --> ... <!-- AUTO:POSTS:END -->   列表自动生成区，勿手改
"""
import html
import os
import re
import subprocess
import sys
import unicodedata
from datetime import date, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS_DIR = os.path.join(ROOT, "blog", "posts")
BLOG_INDEX = os.path.join(ROOT, "blog", "index.html")
HOME_INDEX = os.path.join(ROOT, "index.html")
HOME_LIMIT = 3
SITE = "https://gpgz.dpdns.org"

START = "<!-- AUTO:POSTS:START -->"
END = "<!-- AUTO:POSTS:END -->"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


# ---------------------------------------------------------------- 元信息解析
def meta(html_text, name):
    m = re.search(r'<meta\s+name="%s"\s+content="([^"]*)"' % re.escape(name), html_text, re.I)
    return m.group(1).strip() if m else ""


def parse_post(path):
    with open(path, "r", encoding="utf-8") as f:
        t = f.read()
    title = ""
    m = re.search(r"<title>(.*?)</title>", t, re.S | re.I)
    if m:
        title = re.split(r"\s+·\s+", m.group(1).strip())[0].strip()
    slug = os.path.splitext(os.path.basename(path))[0]

    # 排序用完整时间戳；显示只用日期
    pub = ""
    m = re.search(r'<meta\s+property="article:published_time"\s+content="([^"]*)"', t, re.I)
    if m:
        pub = m.group(1).strip()
    d = meta(t, "date")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d or ""):
        d = pub[:10] if re.match(r"\d{4}-\d{2}-\d{2}", pub or "") else ""
    if not d:
        d = datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d")
    if len(pub) < 16:
        pub = d + "T00:00:00"

    tags = [x.strip() for x in meta(t, "tags").replace("，", ",").split(",") if x.strip()]
    return {
        "slug": slug,
        "title": title or slug,
        "date": d,
        "ts": pub,
        "category": meta(t, "category") or "随笔",
        "tags": tags,
        "summary": meta(t, "description"),
        "file": path,
    }


def load_posts():
    if not os.path.isdir(POSTS_DIR):
        return []
    items = [parse_post(os.path.join(POSTS_DIR, f))
             for f in os.listdir(POSTS_DIR) if f.lower().endswith(".html")]
    items.sort(key=lambda p: (p["ts"], p["slug"]), reverse=True)
    return items


# ---------------------------------------------------------------- 列表渲染
def render_blog_list(posts):
    if not posts:
        return '<p class="posts-empty">还没有文章。</p>'
    out = ['<ul class="post-list">']
    for p in posts:
        tags = "".join('<span class="tag">%s</span>' % html.escape(t) for t in p["tags"])
        out.append(
            '  <li class="post-item">\n'
            '    <div class="meta">%s · %s</div>\n'
            '    <h2><a href="/blog/posts/%s.html">%s</a></h2>\n'
            '    <p class="excerpt">%s</p>\n'
            '    <div class="tags">%s</div>\n'
            '  </li>' % (
                html.escape(p["date"]), html.escape(p["category"]),
                html.escape(p["slug"]), html.escape(p["title"]),
                html.escape(p["summary"]), tags))
    out.append("</ul>")
    return "\n".join(out)


def render_home_list(posts):
    sel = posts[:HOME_LIMIT]
    if not sel:
        return '<p class="posts-empty">还没有文章，去 <a href="%s/blog/">博客</a> 看看。</p>' % SITE
    out = ['<ul class="posts">']
    for p in sel:
        out.append(
            '  <li class="post reveal">\n'
            '    <time datetime="%s">%s</time>\n'
            '    <div>\n'
            '      <a class="t" href="%s/blog/posts/%s.html">%s</a>\n'
            '      <p class="d">%s</p>\n'
            '    </div>\n'
            '    <span class="arrow" aria-hidden="true">→</span>\n'
            '  </li>' % (
                html.escape(p["date"]), html.escape(p["date"]), SITE,
                html.escape(p["slug"]), html.escape(p["title"]),
                html.escape(p["summary"])))
    out.append("</ul>")
    return "\n".join(out)


def inject(path, block, label):
    with open(path, "r", encoding="utf-8") as f:
        t = f.read()
    if START not in t or END not in t:
        print("  !! %s 缺少 AUTO:POSTS 标记，已跳过" % label)
        return False
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    new = "%s\n%s\n%s" % (START, block, END)
    out = pattern.sub(lambda _: new, t, count=1)
    if out == t:
        print("  -  %s 无变化" % label)
        return False
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    print("  +  %s 已更新" % label)
    return True


def rebuild():
    posts = load_posts()
    print("扫描到 %d 篇文章：" % len(posts))
    for p in posts:
        print("   %s  %s" % (p["date"], p["title"]))
    changed = False
    changed |= inject(BLOG_INDEX, render_blog_list(posts), "blog/index.html")
    changed |= inject(HOME_INDEX, render_home_list(posts), "index.html（首页博客栏）")
    return changed


# ---------------------------------------------------------------- 新建文章
TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · gpgz</title>
<meta name="description" content="{summary}">
<link rel="canonical" href="{site}/blog/posts/{slug}.html">
<meta name="date" content="{date}">
<meta name="category" content="{category}">
<meta name="tags" content="{tags}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="gpgz · 西瓜的博客">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{summary}">
<meta property="og:url" content="{site}/blog/posts/{slug}.html">
<meta property="og:locale" content="zh_CN">
<meta property="article:published_time" content="{date}T00:00:00+08:00">
<meta name="twitter:card" content="summary">
<meta name="theme-color" content="#fbfaf6" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0f0f11" media="(prefers-color-scheme: dark)">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%2317171a'/%3E%3Ccircle cx='16' cy='16' r='8.5' fill='none' stroke='%23edebe5' stroke-width='2'/%3E%3Ccircle cx='16' cy='16' r='2.8' fill='%23f0703f'/%3E%3C/svg%3E">
<link rel="stylesheet" href="/blog/assets/style.css">
</head>
<body>
<div class="wrap">
<a class="back" href="/blog/">← 返回文章列表</a>
<article>
<header class="hero">
  <div class="meta">{date} · {category}</div>
  <h1>{title}</h1>
  <p class="lead">{summary}</p>
</header>

<!-- ↓↓↓ 正文从这里开始写，支持普通 HTML 标签 ↓↓↓ -->
<p>在这里写正文。</p>

<h2>小标题</h2>
<p>段落。</p>

<pre><code>代码块</code></pre>
<!-- ↑↑↑ 正文结束 ↑↑↑ -->

</article>
<footer>© {year} xiguahaha · <a href="/blog/">文章列表</a></footer>
</div>
</body>
</html>
"""


def ask(prompt, default=""):
    tip = " [%s]" % default if default else ""
    val = input("%s%s: " % (prompt, tip)).strip()
    return val or default


def slugify(text):
    text = unicodedata.normalize("NFKD", text)
    text = re.sub(r"[^\w\s-]", "", text, flags=re.A).strip().lower()
    return re.sub(r"[\s_-]+", "-", text).strip("-")


def new_post():
    print("=" * 46)
    print(" 新建一篇文章")
    print("=" * 46)
    title = ask("标题")
    if not title:
        print("标题不能为空。")
        return 1
    today = date.today().isoformat()
    default_slug = "%s-%s" % (today, slugify(title) or "post")
    slug = ask("文件名（英文/数字/连字符）", default_slug)
    slug = re.sub(r"[^A-Za-z0-9\-_]", "-", slug).strip("-") or default_slug
    summary = ask("摘要（会显示在列表里）", "")
    category = ask("分类", "随笔")
    tags = ask("标签（逗号分隔）", "")

    path = os.path.join(POSTS_DIR, slug + ".html")
    if os.path.exists(path):
        print("文件已存在：%s" % path)
        return 1

    os.makedirs(POSTS_DIR, exist_ok=True)
    body = TEMPLATE.format(
        title=html.escape(title), summary=html.escape(summary), slug=slug,
        date=today, category=html.escape(category),
        tags=html.escape(tags.replace("，", ",")), site=SITE,
        year=today[:4])
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(body)
    print("\n已创建：blog/posts/%s.html" % slug)

    print("\n即将用记事本打开，写完正文后保存并关闭窗口，会自动继续…")
    input("按回车打开记事本…")
    try:
        if os.name == "nt":
            subprocess.run(["notepad.exe", path], check=False)
        else:
            subprocess.run([os.environ.get("EDITOR", "vi"), path], check=False)
    except Exception as e:
        print("打开编辑器失败：%s（可以手动编辑该文件）" % e)

    # 用文件里的实际内容覆盖用户输入（可能刚改过标题/摘要）
    p = parse_post(path)
    print("\n读回：%s ｜ %s" % (p["title"], p["summary"] or "<无摘要>"))
    rebuild()
    return push("post: %s" % p["title"])


# ---------------------------------------------------------------- Git
def git(*args, check=True):
    return subprocess.run(["git"] + list(args), cwd=ROOT, check=check,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def push(message):
    print("\n--- 提交并推送 ---")
    try:
        git("add", "-A")
        st = git("status", "--porcelain", check=False).stdout.strip()
        if not st:
            print("没有需要提交的改动。")
            return 0
        git("commit", "-m", message)
        print("已提交：%s" % message)
        r = git("push", "origin", "HEAD", check=False)
        if r.returncode != 0:
            print("推送失败：\n%s" % (r.stderr or r.stdout))
            return 1
        print("已推送，Cloudflare Pages 约 30 秒后自动上线。")
        return 0
    except FileNotFoundError:
        print("找不到 git 命令，请确认已安装 Git 并加入 PATH。")
        return 1
    except subprocess.CalledProcessError as e:
        print("git 执行失败：%s" % (e.stderr or e.stdout))
        return 1


def main():
    args = sys.argv[1:]
    if "--rebuild" in args:
        rebuild()
        return push("chore: 重建文章列表")
    if "--preview" in args:
        rebuild()
        return 0
    return new_post()


if __name__ == "__main__":
    sys.exit(main())
