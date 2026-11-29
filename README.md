# 论文阅读笔记

站点：<https://1exey00.github.io/paper-reading/>

前沿论文的带读笔记，用 [MkDocs Material](https://squidfunk.github.io/mkdocs-material/) 生成，推送到 `main` 后由 GitHub Actions 构建并发布到 GitHub Pages。

## 目录结构

```
categories.yml            分类目录（名称、收录范围、导航顺序）
docs/
  index.md                首页：最近阅读 + 分类总览（自动生成）
  tags.md                 标签索引（自动生成）
  <分类 slug>/index.md    分类页：该分类文章表（自动生成）
  <分类 slug>/<缩写>.md   一篇论文一篇文章
hooks/papers.py           分类导航、文章列表、「文献信息」块、front matter 校验
scripts/catalog.py        列出现有分类、标签、文章（写新文章前用来查重）
```

## 加一篇文章

1. `python scripts/catalog.py` 看已有分类和标签，确认没读过。
2. 在 `docs/<分类>/<缩写小写>.md` 写文章。front matter 字段：`title`、`short`、`paper`、`authors`、`affiliations`、`venue`、`published`、`arxiv`（或 `url`）、`code`（可选）、`date`（阅读日期）、`tags`、`tldr`。「文献信息」块由 front matter 自动生成，正文从「一、研究背景」开始。
3. 本地检查：`mkdocs build --strict`（缺字段、分类没登记、arXiv 重复都会报错）。
4. 提交并推送到 `main`。

新分类：在 `categories.yml` 加一项，再建 `docs/<slug>/index.md`（照抄已有分类页）。

## 本地预览

```
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
.venv/Scripts/mkdocs serve
```
