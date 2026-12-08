# xiguahahaha.github.io

个人主页 + 博客 + 应用商店所需的隐私政策页，全部是静态文件。

同一份代码发布到两个地方，内容完全一致：

- **主站**：https://gpgz.dpdns.org/ （Cloudflare Pages，国内可达性更好）
- **镜像**：https://xiguahahaha.github.io/ （GitHub Pages）
- 隐私政策：https://gpgz.dpdns.org/privacy/lottery/

## 目录结构

```
index.html              个人主页
404.html                404（根目录，两个托管都用这个）
_redirects              Cloudflare 的 301 规则（老链接兼容）
blog/                   博客
  index.html            文章列表（AUTO:POSTS 区块由脚本生成）
  about.html            关于
  assets/style.css      博客样式
  posts/*.html          每篇文章一个文件
privacy/lottery/        应用商店审核用的隐私政策页（不要删）
tools/publish.py        发布脚本
发布文章.cmd            双击运行
```

## 发一篇文章

双击 **发布文章.cmd**，按提示填标题、摘要、分类、标签，脚本会用记事本打开新文章，
写完保存并关闭窗口 → 自动更新两个页面的文章列表 → 自动 commit + push → 约 30 秒后上线。

也可以只用命令：

```bash
python tools/publish.py            # 新建一篇
python tools/publish.py --rebuild  # 手改过文章后，只重建列表并提交
python tools/publish.py --preview  # 只重建列表，不提交
```

文章列表由脚本扫描 `blog/posts/*.html` 生成，**不要手改** `<!-- AUTO:POSTS:START -->`
和 `<!-- AUTO:POSTS:END -->` 之间的内容。

## 文章的元信息

脚本靠 `<head>` 里的标签识别文章，缺了会退化成文件名或当天日期：

```html
<title>标题 · gpgz</title>
<meta name="description" content="摘要，列表里显示这句">
<meta name="date" content="2026-12-08">
<meta name="category" content="随笔">
<meta name="tags" content="标签一,标签二">
<meta property="article:published_time" content="2026-12-08T10:00:00+08:00">
```

排序按 `article:published_time` 倒序，同一天靠它区分先后。

## 部署

两个托管都发布**仓库根目录**，所以路径完全一致：

| 内容 | 路径 | 托管 |
|---|---|---|
| 主页 | `/` | GitHub Pages + Cloudflare Pages |
| 博客 | `/blog/` | 同上 |
| 隐私政策 | `/privacy/lottery/` | 同上 |

`.github/workflows/deploy-blog.yml` 在 main 有提交时触发 Cloudflare Pages 部署；
GitHub Pages 由平台自身在 push 后构建。任一处改动，两边一起更新。

> 博客页面用绝对路径 `/blog/assets/style.css`，本地预览要把**仓库根目录**当站点根：
> `python -m http.server 8000`，然后访问 `http://localhost:8000/blog/`

## 老链接

博客曾发布在根路径（`/posts/x.html`），迁到 `/blog/` 后用 `_redirects` 做 301，
老地址不会 404。GitHub Pages 不支持 `_redirects`，那边的老链接需要自己留意。

## SEO

`canonical` 统一指向 `https://gpgz.dpdns.org/`，避免主站与镜像互相稀释权重。
`404.html` 不加 canonical，只保留 `noindex`。
