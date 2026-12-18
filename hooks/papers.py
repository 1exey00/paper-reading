"""MkDocs hook：分类导航 + 自动生成论文列表 + 文献信息块。

约定
- 论文文章放在 docs/<分类 slug>/<文件名>.md，分类在仓库根目录 categories.yml 里登记。
- 每个分类目录有 index.md，正文里放 <!-- papers:category --> 生成该分类的文章表。
- 首页可用 <!-- papers:recent N --> 和 <!-- papers:overview -->。
- 论文页的「文献信息」块由 front matter 自动生成，正文不用再写。

`mkdocs build --strict` 时，front matter 缺字段、分类没登记、arXiv 编号重复都会报错。
"""

from __future__ import annotations

import logging
import os
import posixpath
import re
from datetime import date, datetime

import yaml
from mkdocs.structure.nav import Section
from mkdocs.structure.pages import Page

log = logging.getLogger("mkdocs.hooks.papers")

FRONT_MATTER = re.compile(r"\A\ufeff?---\s*\n(.*?)\n---\s*(\n|\Z)", re.S)
MARKER = re.compile(r"<!--\s*papers:(recent|overview|category)(?:\s+(\d+))?\s*-->")
REQUIRED = ("title", "short", "paper", "authors", "published", "date", "tags", "tldr")
# 跨论文的专题对比页放 docs/topics/，不是论文页，不做 front matter 校验，导航里排在分类后面。
TOPICS_SLUG = "topics"
TOPICS_TITLE = "专题对比"

_categories: list[dict] = []
_cat_by_slug: dict[str, dict] = {}
_papers: list[dict] = []


def _read_front_matter(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        m = FRONT_MATTER.match(f.read())
    return (yaml.safe_load(m.group(1)) or {}) if m else {}


def _as_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip())
        except ValueError:
            return None
    return None


def _fmt(value) -> str:
    d = _as_date(value)
    if d:
        return d.isoformat()
    return "" if value is None else str(value)


def _cell(text) -> str:
    return str(text or "").replace("|", "\\|").replace("\n", " ").strip()


def _paper_url(meta: dict) -> str:
    if meta.get("url"):
        return str(meta["url"])
    if meta.get("arxiv"):
        return f"https://arxiv.org/abs/{meta['arxiv']}"
    return ""


def _is_paper(src_uri: str) -> bool:
    parts = src_uri.split("/")
    return len(parts) == 2 and parts[1].endswith(".md") and parts[1] != "index.md"


# ---------------------------------------------------------------- config / files

def on_config(config, **kwargs):
    global _categories, _cat_by_slug
    path = os.path.join(os.path.dirname(config.config_file_path), "categories.yml")
    with open(path, encoding="utf-8") as f:
        _categories = yaml.safe_load(f) or []
    _cat_by_slug = {c["slug"]: c for c in _categories}
    return config


def on_files(files, config, **kwargs):
    global _papers
    _papers = []
    seen_arxiv: dict[str, str] = {}
    for f in files.documentation_pages():
        src = f.src_uri
        parts = src.split("/")
        if parts[0] == TOPICS_SLUG:
            continue
        if len(parts) == 2 and parts[1] == "index.md" and parts[0] not in _cat_by_slug:
            log.warning(f"docs/{parts[0]}/ 不在 categories.yml 里，先登记分类")
        if not _is_paper(src):
            continue
        meta = _read_front_matter(f.abs_src_path)
        slug = parts[0]
        if slug not in _cat_by_slug:
            log.warning(f"{src}：分类目录 {slug} 不在 categories.yml 里")
            continue
        missing = [k for k in REQUIRED if not meta.get(k)]
        if missing:
            log.warning(f"{src}：front matter 缺少 {', '.join(missing)}")
        if not _paper_url(meta):
            log.warning(f"{src}：front matter 需要 arxiv 或 url")
        if not _as_date(meta.get("date")):
            log.warning(f"{src}：date（阅读日期）要写成 YYYY-MM-DD")
        arxiv = str(meta.get("arxiv") or "").strip()
        if arxiv:
            if arxiv in seen_arxiv:
                log.warning(f"{src}：arXiv {arxiv} 和 {seen_arxiv[arxiv]} 重复")
            seen_arxiv[arxiv] = src
        _papers.append({"src": src, "category": slug, "meta": meta})
    _papers.sort(key=lambda p: (_as_date(p["meta"].get("date")) or date.min, p["src"]), reverse=True)
    return files


# ---------------------------------------------------------------- navigation

def _section_slug(section: Section):
    for child in section.children:
        if isinstance(child, Page) and child.file:
            return child.file.src_uri.split("/")[0]
    return None


def _flatten(items):
    for item in items:
        if isinstance(item, Page):
            yield item
        elif isinstance(item, Section):
            yield from _flatten(item.children)


def on_nav(nav, config, files, **kwargs):
    order = {c["slug"]: i for i, c in enumerate(_categories)}
    paper_rank = {p["src"]: i for i, p in enumerate(_papers)}  # 新的在前

    home, sections, rest = [], [], []
    for item in nav.items:
        if isinstance(item, Section):
            slug = _section_slug(item)
            if slug in _cat_by_slug:
                item.title = _cat_by_slug[slug]["title"]
                item.children.sort(
                    key=lambda c: -1
                    if isinstance(c, Page) and c.file and c.file.src_uri.endswith("/index.md")
                    else paper_rank.get(c.file.src_uri if isinstance(c, Page) and c.file else "", 10**6)
                )
                sections.append((order[slug], item))
                continue
            if slug == TOPICS_SLUG:
                item.title = TOPICS_TITLE
        if isinstance(item, Page) and item.file and item.file.src_uri == "index.md":
            home.append(item)
        else:
            rest.append(item)
    sections.sort(key=lambda t: t[0])
    nav.items = home + [s for _, s in sections] + rest

    pages = list(_flatten(nav.items))
    for i, page in enumerate(pages):
        page.previous_page = pages[i - 1] if i > 0 else None
        page.next_page = pages[i + 1] if i + 1 < len(pages) else None
    nav.pages = pages
    return nav


# ---------------------------------------------------------------- page content

def _rel(target_src: str, page) -> str:
    base = posixpath.dirname(page.file.src_uri)
    return posixpath.relpath(target_src, base or ".")


def _recent(n: int, page) -> str:
    if not _papers:
        return "_还没有文章。_"
    rows = ["| 阅读日期 | 论文 | 分类 | 一句话 |", "| --- | --- | --- | --- |"]
    for p in _papers[:n]:
        m, cat = p["meta"], _cat_by_slug[p["category"]]
        rows.append(
            f"| {_fmt(m.get('date'))} | [{_cell(m.get('short') or m.get('title'))}]({_rel(p['src'], page)}) "
            f"| [{_cell(cat['title'])}]({_rel(p['category'] + '/index.md', page)}) | {_cell(m.get('tldr'))} |"
        )
    return "\n".join(rows)


def _overview(page) -> str:
    rows = ["| 分类 | 收录范围 | 篇数 |", "| --- | --- | --- |"]
    for c in _categories:
        n = sum(1 for p in _papers if p["category"] == c["slug"])
        rows.append(f"| [{_cell(c['title'])}]({_rel(c['slug'] + '/index.md', page)}) | {_cell(c.get('desc'))} | {n} |")
    return "\n".join(rows)


def _category(page) -> str:
    slug = page.file.src_uri.split("/")[0]
    cat = _cat_by_slug.get(slug, {})
    papers = [p for p in _papers if p["category"] == slug]
    out = [cat.get("desc", ""), ""]
    if not papers:
        out.append("_这个分类下还没有文章。_")
        return "\n".join(out)
    out += ["| 论文 | 一句话 | 论文发布 | 阅读日期 |", "| --- | --- | --- | --- |"]
    for p in papers:
        m = p["meta"]
        out.append(
            f"| [{_cell(m.get('short') or m.get('title'))}]({_rel(p['src'], page)}) | {_cell(m.get('tldr'))} "
            f"| {_fmt(m.get('published'))} | {_fmt(m.get('date'))} |"
        )
    return "\n".join(out)


def _info_block(meta: dict) -> str:
    def join(v):
        return "，".join(map(str, v)) if isinstance(v, (list, tuple)) else str(v)

    lines = []
    fields = [
        ("论文题目", meta.get("paper")),
        ("作者团队", meta.get("authors")),
        ("机构", meta.get("affiliations")),
        ("发表平台", meta.get("venue")),
        ("发布时间", _fmt(meta.get("published")) if meta.get("published") else None),
    ]
    for label, value in fields:
        if value:
            lines.append(f"- **{label}**：{join(value)}")
    url = _paper_url(meta)
    links = []
    if url:
        label = f"arXiv:{meta['arxiv']}" if meta.get("arxiv") and not meta.get("url") else url
        links.append(f"[{label}]({url})")
    if meta.get("code"):
        links.append(f"[代码]({meta['code']})")
    if links:
        lines.append(f"- **论文链接**：{' · '.join(links)}")
    if meta.get("date"):
        lines.append(f"- **阅读日期**：{_fmt(meta.get('date'))}（Claude 带读整理）")
    if meta.get("tldr"):
        lines.append(f"- **一句话**：{meta['tldr']}")
    body = "\n".join("    " + line for line in lines)
    return f'!!! abstract "文献信息"\n\n{body}\n'


def on_page_markdown(markdown, page, config, files, **kwargs):
    if page.file and _is_paper(page.file.src_uri):
        info = _info_block(page.meta)
        if markdown.lstrip().startswith("# "):
            head, _, tail = markdown.lstrip().partition("\n")
            markdown = f"{head}\n\n{info}\n{tail}"
        else:
            markdown = f"{info}\n{markdown}"

    def replace(m):
        kind, n = m.group(1), m.group(2)
        if kind == "recent":
            return _recent(int(n or 10), page)
        if kind == "overview":
            return _overview(page)
        return _category(page)

    return MARKER.sub(replace, markdown)
