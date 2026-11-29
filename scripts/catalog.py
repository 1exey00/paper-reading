"""列出站点现有的分类、标签和文章，写新文章前先跑一遍。

用法：python scripts/catalog.py            # 全部
      python scripts/catalog.py evoroute   # 只看匹配关键词（缩写/arXiv 号/标题）的文章
"""

import io
import os
import re
import sys
from collections import Counter

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONT_MATTER = re.compile(r"\A﻿?---\s*\n(.*?)\n---\s*(\n|\Z)", re.S)


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    query = " ".join(sys.argv[1:]).lower()
    with open(os.path.join(ROOT, "categories.yml"), encoding="utf-8") as f:
        cats = yaml.safe_load(f) or []

    papers = []
    for c in cats:
        folder = os.path.join(ROOT, "docs", c["slug"])
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            if not name.endswith(".md") or name == "index.md":
                continue
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                m = FRONT_MATTER.match(f.read())
            meta = (yaml.safe_load(m.group(1)) or {}) if m else {}
            papers.append((c["slug"], name, meta))

    if not query:
        print("== 分类（slug / 名称 / 篇数 / 收录范围）==")
        for c in cats:
            n = sum(1 for p in papers if p[0] == c["slug"])
            print(f"{c['slug']:<20} {c['title']:<12} {n:>3}  {c.get('desc', '')}")
        tags = Counter(t for _, _, meta in papers for t in (meta.get("tags") or []))
        print("\n== 标签（出现次数）==")
        print("，".join(f"{t}({n})" for t, n in tags.most_common()) or "（暂无）")

    print("\n== 文章（阅读日期 / 路径 / 缩写 / arXiv / 原题）==")
    rows = sorted(papers, key=lambda p: str(p[2].get("date", "")), reverse=True)
    shown = 0
    for slug, name, meta in rows:
        line = f"{meta.get('date', '')}  docs/{slug}/{name}  {meta.get('short', '')}  {meta.get('arxiv', '')}  {meta.get('paper', '')}"
        if query and query not in line.lower() and query not in str(meta.get("title", "")).lower():
            continue
        print(line)
        shown += 1
    if not shown:
        print("（没有匹配的文章）" if query else "（暂无）")


if __name__ == "__main__":
    main()
