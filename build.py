#!/usr/bin/env python3
"""정적 블로그 빌드 스크립트.

posts/*.md 를 읽어서 dist/ 에 블로그 전체를 만듭니다.
  - dist/index.html            글 목록 (검색 + 태그)
  - dist/posts/<slug>/index.html   개별 글
  - dist/tags/index.html, dist/tags/<태그>/index.html
  - dist/feed.xml, dist/sitemap.xml, dist/404.html, dist/robots.txt

의존성은 requirements.txt 세 개뿐입니다. (markdown, pygments, pyyaml)
로컬 미리보기:  python3 build.py && python3 -m http.server -d dist 8000
"""

from __future__ import annotations

import html
import json
import re
import shutil
import sys
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from string import Template
from urllib.parse import quote

import markdown
import yaml
from pygments.formatters import HtmlFormatter

ROOT = Path(__file__).resolve().parent
POSTS_DIR = ROOT / "posts"
STATIC_DIR = ROOT / "static"
DIST = ROOT / "dist"
INBOX_ARCHIVE = ROOT / "inbox" / "archive"

KST = timezone(timedelta(hours=9))

# 읽는 속도: 한글 기준 분당 약 500자 (코드 블록 포함, 반올림)
CHARS_PER_MINUTE = 500

FRONTMATTER_RE = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)

MD_EXTENSIONS = ["extra", "sane_lists", "codehilite", "admonition"]
MD_CONFIGS = {
    "codehilite": {
        "css_class": "highlight",
        "guess_lang": False,
        "linenums": False,
        "pygments_style": "friendly",
    }
}


# ---------------------------------------------------------------- 유틸


def esc(value) -> str:
    """HTML 텍스트/속성용 이스케이프."""
    return html.escape(str(value), quote=True)


def load_site() -> dict:
    path = ROOT / "site.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    data.setdefault("url", "")
    data.setdefault("title", "dev log")
    data.setdefault("tagline", "")
    data.setdefault("description", "")
    data.setdefault("author", "")
    data.setdefault("language", "ko")
    return data


def parse_datetime(value) -> datetime:
    """frontmatter 의 date 를 KST aware datetime 으로."""
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, date):
        dt = datetime(value.year, value.month, value.day, 9, 0)
    elif isinstance(value, str):
        raw = value.strip().replace("Z", "+00:00")
        try:
            dt = datetime.fromisoformat(raw)
        except ValueError:
            dt = datetime.strptime(raw[:10], "%Y-%m-%d")
    else:
        dt = datetime.now(KST)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=KST)
    return dt.astimezone(KST)


def strip_markdown(text: str) -> str:
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[#>*_\-|]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def reading_minutes(body: str) -> int:
    length = len(strip_markdown(body))
    return max(1, round(length / CHARS_PER_MINUTE))


def date_label(dt: datetime) -> str:
    return f"{dt.year}. {dt.month:02d}. {dt.day:02d}."


def tag_slug(tag: str) -> str:
    """태그 → URL 경로 조각. 한글은 그대로 두고 링크에서만 인코딩합니다."""
    cleaned = re.sub(r"[\\/#?%&]+", "", tag).strip()
    return cleaned or "기타"


def tag_href(tag: str) -> str:
    return f"/tags/{quote(tag_slug(tag))}/"


# ---------------------------------------------------------------- 글 읽기


class Post:
    def __init__(self, path: Path, meta: dict, body: str):
        self.path = path
        self.meta = meta
        self.body = body
        self.title = str(meta.get("title") or path.stem)
        self.summary = str(meta.get("summary") or "")
        self.dt = parse_datetime(meta.get("date"))
        self.tags = [str(t).strip() for t in (meta.get("tags") or []) if str(t).strip()]
        self.ai_assisted = bool(meta.get("ai_assisted", False))
        self.source_repo = meta.get("source_repo")
        self.source_commit = meta.get("source_commit")
        self.project = meta.get("project")
        self.mode = meta.get("mode")
        # URL 은 파일명 그대로 씁니다 (2026-12-09-esp32-s3-ble-ams-music-info).
        # 날짜를 빼면 같은 슬러그의 글이 다른 날 겹칠 때 페이지가 덮어써집니다.
        self.slug = path.stem
        self.reading = reading_minutes(body)
        self.url_path = f"/posts/{self.slug}/"
        if not self.summary:
            self.summary = strip_markdown(body)[:120]

    @property
    def sort_key(self):
        return (self.dt, self.slug)


def load_posts() -> list[Post]:
    posts: list[Post] = []
    if not POSTS_DIR.exists():
        return posts
    for path in sorted(POSTS_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        match = FRONTMATTER_RE.match(text)
        if match:
            try:
                meta = yaml.safe_load(match.group(1)) or {}
            except yaml.YAMLError as exc:
                print(f"! frontmatter 오류: {path.name} — {exc}", file=sys.stderr)
                continue
            body = text[match.end():]
        else:
            meta, body = {}, text
        if str(meta.get("draft", "")).lower() in {"true", "yes"}:
            continue
        posts.append(Post(path, meta, body))
    posts.sort(key=lambda p: p.sort_key, reverse=True)
    return posts


def render_body(md_text: str) -> str:
    return markdown.Markdown(extensions=MD_EXTENSIONS, extension_configs=MD_CONFIGS).convert(md_text)


# ---------------------------------------------------------------- 템플릿


SHELL = Template(
    """<!doctype html>
<html lang="$lang" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>$page_title</title>
<meta name="description" content="$description">
<meta name="author" content="$author">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#fcfcfb" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#101112" media="(prefers-color-scheme: dark)">
<meta property="og:type" content="$og_type">
<meta property="og:title" content="$og_title">
<meta property="og:description" content="$description">
<meta property="og:url" content="$canonical">
<meta property="og:site_name" content="$site_title">
<meta name="twitter:card" content="summary">
<link rel="canonical" href="$canonical">
<link rel="alternate" type="application/rss+xml" title="$site_title" href="$root/feed.xml">
<link rel="stylesheet" href="$root/static/style.css">
<link rel="stylesheet" href="$root/static/code.css">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%231f6f5c'/%3E%3Cpath d='M9 22V10h3.2l3.8 7 3.8-7H23v12h-2.6v-7.6L17 21h-2l-3.4-6.6V22z' fill='%23fff'/%3E%3C/svg%3E">
<script>
(function () {
  try {
    var saved = localStorage.getItem("theme");
    var dark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    document.documentElement.dataset.theme = saved || (dark ? "dark" : "light");
  } catch (e) {}
})();
</script>
</head>
<body>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="$root/">$site_title</a>
    <nav class="nav">
      <a href="$root/">글</a>
      <a href="$root/tags/">태그</a>
      <a href="$root/feed.xml">RSS</a>
      <button class="theme-toggle" type="button" data-theme-toggle aria-label="테마 바꾸기"></button>
    </nav>
  </div>
</header>
<main class="wrap">
$content
</main>
<footer class="site-footer">
  <div class="wrap footer-inner">
    <p>$author · <a href="$root/feed.xml">RSS</a> · <a href="https://github.com/$author">GitHub</a></p>
    <p class="muted">GitHub Pages 와 Actions 로 돌아갑니다. 광고·추적 스크립트 없음.</p>
  </div>
</footer>
<script src="$root/static/app.js" defer></script>
</body>
</html>
"""
)


def page(
    site: dict,
    *,
    title: str,
    content: str,
    root: str,
    path: str,
    description: str | None = None,
    og_type: str = "website",
) -> str:
    base = site["url"].rstrip("/")
    return SHELL.substitute(
        lang=esc(site["language"]),
        page_title=esc(title),
        site_title=esc(site["title"]),
        description=esc(description or site["description"]),
        author=esc(site["author"]),
        og_type=esc(og_type),
        og_title=esc(title),
        canonical=esc(base + path),
        root=root,
        content=content,
    )


def tag_pills(tags: list[str], *, root: str, link: bool) -> str:
    if not tags:
        return ""
    items = []
    for tag in tags:
        label = f"#{esc(tag)}"
        if link:
            items.append(f'<a class="pill" href="{root}{tag_href(tag)}">{label}</a>')
        else:
            items.append(f'<span class="pill">{label}</span>')
    return f'<div class="tags">{"".join(items)}</div>'


def post_row(post: Post, root: str) -> str:
    search = " ".join([post.title, post.summary, " ".join(post.tags)]).lower()
    return f"""      <li class="post-row" data-search="{esc(search)}">
        <a class="row-link" href="{root}{post.url_path}">
          <div class="row-meta"><time datetime="{post.dt.isoformat()}">{date_label(post.dt)}</time><span aria-hidden="true">·</span><span>{post.reading}분</span></div>
          <h2 class="row-title">{esc(post.title)}</h2>
          <p class="row-summary">{esc(post.summary)}</p>
          {tag_pills(post.tags, root=root, link=False)}
        </a>
      </li>"""


# ---------------------------------------------------------------- 페이지들


def build_index(site: dict, posts: list[Post]) -> str:
    all_tags: dict[str, int] = {}
    for post in posts:
        for tag in post.tags:
            all_tags[tag] = all_tags.get(tag, 0) + 1
    tag_bar = "".join(
        f'<a class="pill" href="{tag_href(tag)}">#{esc(tag)} <span class="count">{count}</span></a>'
        for tag, count in sorted(all_tags.items(), key=lambda kv: (-kv[1], kv[0]))
    )
    rows = "\n".join(post_row(p, "") for p in posts)
    content = f"""  <section class="intro">
    <h1 class="intro-title">{esc(site["title"])}</h1>
    <p class="intro-text">{esc(site["tagline"])}</p>
  </section>

  <section class="filter-bar">
    <label class="search">
      <span class="sr-only">글 검색</span>
      <input id="post-search" type="search" placeholder="제목·요약·태그로 찾기 ( / )" autocomplete="off">
    </label>
    <div class="tag-bar">{tag_bar}</div>
  </section>

  <ol class="post-list" id="post-list">
{rows}
  </ol>
  <p class="empty" id="empty" hidden>해당하는 글이 없습니다.</p>
  <p class="list-foot">글 {len(posts)}개 · <a href="feed.xml">RSS로 구독</a></p>
"""
    return page(site, title=site["title"], content=content, root="", path="/")


def build_post(site: dict, post: Post, newer: Post | None, older: Post | None) -> str:
    body_html = render_body(post.body)
    meta_bits = [
        f'<time datetime="{post.dt.isoformat()}">{date_label(post.dt)}</time>',
        f"<span>{post.reading}분</span>",
    ]
    if post.project:
        meta_bits.append(f"<span>{esc(post.project)}</span>")
    ai_note = (
        '<p class="ai-note">커밋 기록과 메모를 바탕으로 자동으로 정리한 글입니다. 서술이 실제와 다를 수 있습니다.</p>'
        if post.ai_assisted
        else ""
    )
    source = ""
    if post.source_repo:
        short = str(post.source_commit or "")[:7]
        commit_link = (
            f' · <a href="https://github.com/{esc(post.source_repo)}/commit/{esc(post.source_commit)}">커밋 {esc(short)}</a>'
            if short
            else ""
        )
        source = (
            f'<p class="source-note">기록 출처: '
            f'<a href="https://github.com/{esc(post.source_repo)}">{esc(post.source_repo)}</a>{commit_link}</p>'
        )
    nav = ""
    if newer or older:
        newer_html = (
            f'<a class="nav-next" href="../../{newer.url_path.lstrip("/")}"><span>최근 글</span>{esc(newer.title)}</a>'
            if newer
            else "<span></span>"
        )
        older_html = (
            f'<a class="nav-prev" href="../../{older.url_path.lstrip("/")}"><span>이전 글</span>{esc(older.title)}</a>'
            if older
            else "<span></span>"
        )
        nav = f'<nav class="post-nav">{newer_html}{older_html}</nav>'
    content = f"""  <article class="post">
    <a class="back" href="../../">← 글 목록</a>
    <header class="post-header">
      <h1>{esc(post.title)}</h1>
      <div class="post-meta">{"".join(meta_bits)}</div>
      {tag_pills(post.tags, root="../..", link=True)}
    </header>
    <div class="prose">
{body_html}
    </div>
    {source}
    {ai_note}
    {nav}
  </article>
"""
    description = post.summary
    return page(
        site,
        title=f"{post.title} · {site['title']}",
        content=content,
        root="../..",
        path=post.url_path,
        description=description,
        og_type="article",
    )


def build_tag_pages(site: dict, posts: list[Post]) -> dict[str, str]:
    grouped: dict[str, list[Post]] = {}
    for post in posts:
        for tag in post.tags:
            grouped.setdefault(tag, []).append(post)

    pages: dict[str, str] = {}
    for tag, tag_posts in grouped.items():
        rows = "\n".join(post_row(p, "../..") for p in tag_posts)
        content = f"""  <section class="page-head">
    <a class="back" href="../../tags/">← 태그</a>
    <h1>#{esc(tag)}</h1>
    <p class="muted">글 {len(tag_posts)}개</p>
  </section>
  <ol class="post-list">
{rows}
  </ol>
"""
        pages[f"tags/{tag_slug(tag)}/index.html"] = page(
            site,
            title=f"#{tag} · {site['title']}",
            content=content,
            root="../..",
            path=tag_href(tag),
            description=f"{tag} 태그가 붙은 글 모음",
        )

    items = sorted(grouped.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    rows = "".join(
        f'<li><a class="pill" href="./{quote(tag_slug(tag))}/">#{esc(tag)}</a> <span class="muted">{len(ps)}개</span></li>'
        for tag, ps in items
    )
    content = f"""  <section class="page-head">
    <h1>태그</h1>
    <p class="muted">전체 {len(items)}개</p>
  </section>
  <ul class="tag-index">{rows}</ul>
"""
    pages["tags/index.html"] = page(
        site, title=f"태그 · {site['title']}", content=content, root="..", path="/tags/"
    )
    return pages


def build_feed(site: dict, posts: list[Post]) -> str:
    base = site["url"].rstrip("/")
    items = []
    for post in posts[:20]:
        items.append(
            f"""    <item>
      <title>{esc(post.title)}</title>
      <link>{esc(base + post.url_path)}</link>
      <guid isPermaLink="true">{esc(base + post.url_path)}</guid>
      <pubDate>{format_datetime(post.dt)}</pubDate>
      <description>{esc(post.summary)}</description>
    </item>"""
        )
    updated = posts[0].dt if posts else datetime.now(KST)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{esc(site["title"])}</title>
    <link>{esc(base + "/")}</link>
    <description>{esc(site["description"])}</description>
    <language>{esc(site["language"])}</language>
    <lastBuildDate>{format_datetime(updated)}</lastBuildDate>
    <atom:link href="{esc(base + "/feed.xml")}" rel="self" type="application/rss+xml"/>
{chr(10).join(items)}
  </channel>
</rss>
"""


def build_sitemap(site: dict, posts: list[Post], extra_paths: list[str]) -> str:
    base = site["url"].rstrip("/")
    urls = [("/", posts[0].dt if posts else datetime.now(KST))]
    urls += [(p.url_path, p.dt) for p in posts]
    urls += [("/tags/", posts[0].dt if posts else datetime.now(KST))]
    entries = "".join(
        f"  <url><loc>{esc(base + path)}</loc><lastmod>{dt.date().isoformat()}</lastmod></url>\n"
        for path, dt in urls
    )
    for path in extra_paths:
        entries += f"  <url><loc>{esc(base + path)}</loc></url>\n"
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}</urlset>\n"
    )


def build_404(site: dict) -> str:
    content = """  <section class="page-head notfound">
    <h1>404</h1>
    <p class="muted">주소가 바뀌었거나 글이 내려갔습니다.</p>
    <p><a class="back" href="/">← 글 목록으로</a></p>
  </section>
"""
    return page(site, title=f"찾을 수 없음 · {site['title']}", content=content, root="", path="/404.html")


def build_code_css() -> str:
    """라이트/다크 두 벌의 Pygments 스타일을 한 파일에 담습니다."""
    light = HtmlFormatter(style="friendly").get_style_defs(".highlight")
    dark = HtmlFormatter(style="github-dark").get_style_defs(".highlight")
    dark_scoped = "\n".join(
        f'[data-theme="dark"] {line}' if line.startswith(".highlight") else line
        for line in dark.splitlines()
    )
    return (
        "/* build.py 가 자동으로 만듭니다. 직접 고치지 마세요. */\n"
        f"{light}\n\n/* dark */\n{dark_scoped}\n\n"
        "/* 배경은 테마 변수를 따릅니다 */\n"
        ".highlight { background: var(--code-bg); }\n"
        '[data-theme="dark"] .highlight { background: var(--code-bg); }\n'
    )


# ---------------------------------------------------------------- main


def main() -> int:
    site = load_site()
    posts = load_posts()
    tag_pages = build_tag_pages(site, posts)

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    (DIST / "static").mkdir()

    (DIST / "index.html").write_text(build_index(site, posts), encoding="utf-8")

    for i, post in enumerate(posts):
        newer = posts[i - 1] if i > 0 else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        out_dir = DIST / "posts" / post.slug
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(build_post(site, post, newer, older), encoding="utf-8")

    for rel, markup in tag_pages.items():
        target = DIST / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(markup, encoding="utf-8")

    (DIST / "feed.xml").write_text(build_feed(site, posts), encoding="utf-8")
    (DIST / "404.html").write_text(build_404(site), encoding="utf-8")
    (DIST / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {site['url'].rstrip('/')}/sitemap.xml\n", encoding="utf-8"
    )
    (DIST / ".nojekyll").write_text("", encoding="utf-8")

    # static/ 아래 파일은 그대로 복사합니다. images/ 같은 하위 폴더도 포함합니다.
    for path in sorted(STATIC_DIR.rglob("*")):
        if not path.is_file():
            continue
        target = DIST / "static" / path.relative_to(STATIC_DIR)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    (DIST / "static" / "code.css").write_text(build_code_css(), encoding="utf-8")

    sitemap = build_sitemap(site, posts, ["/tags/"])
    (DIST / "sitemap.xml").write_text(sitemap, encoding="utf-8")

    pages_written = 2 + len(posts) + len(tag_pages)
    print(f"빌드 완료: 글 {len(posts)}개 → dist/ (html {pages_written}개, feed.xml, sitemap.xml)")
    for post in posts:
        print(f"  · {post.dt.date()}  {post.title}  ({post.reading}분)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
