#!/usr/bin/env python3
"""
News Scraper - fetches and displays news articles from RSS feeds and web pages.

Usage:
    python3 news_scraper.py [source_or_keyword] [--limit N] [--format table|list] [--output FILE]
"""

import argparse
import json
import sys
import urllib.request
import urllib.parse
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime
from html.parser import HTMLParser


# Built-in RSS feed sources
DEFAULT_SOURCES = [
    ("Hacker News",  "https://hnrss.org/best"),
    ("BBC News",     "http://feeds.bbci.co.uk/news/rss.xml"),
    ("Reuters",      "https://feeds.reuters.com/reuters/topNews"),
    ("The Verge",    "https://www.theverge.com/rss/index.xml"),
    ("TechCrunch",   "https://techcrunch.com/feed/"),
]


class HTMLTextExtractor(HTMLParser):
    """Strip HTML tags from a string."""

    def __init__(self):
        super().__init__()
        self._parts = []

    def handle_data(self, data):
        self._parts.append(data)

    def get_text(self):
        return " ".join(self._parts).strip()


def strip_html(html: str) -> str:
    parser = HTMLTextExtractor()
    try:
        parser.feed(html or "")
    except Exception:
        return html or ""
    return parser.get_text()


def fetch_url(url: str, timeout: int = 10) -> bytes:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (compatible; NewsScraper/1.0; "
            "+https://github.com/mikehelen/news-scraper)"
        )
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def parse_rss(data: bytes, source_name: str) -> list[dict]:
    """Parse an RSS/Atom feed and return a list of article dicts."""
    articles = []
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        print(f"[warn] Failed to parse XML from {source_name}: {exc}", file=sys.stderr)
        return articles

    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "media": "http://search.yahoo.com/mrss/",
        "dc": "http://purl.org/dc/elements/1.1/",
        "content": "http://purl.org/rss/1.0/modules/content/",
    }

    # RSS 2.0
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        summary = strip_html(
            item.findtext("description")
            or item.findtext("content:encoded", namespaces=ns)
            or ""
        )
        pub_date = (
            item.findtext("pubDate")
            or item.findtext("dc:date", namespaces=ns)
            or ""
        ).strip()
        articles.append(
            {
                "title": title,
                "link": link,
                "summary": summary[:200] + "..." if len(summary) > 200 else summary,
                "date": pub_date,
                "source": source_name,
            }
        )

    # Atom feeds
    if not articles:
        for entry in root.findall("atom:entry", ns) or root.findall(
            "{http://www.w3.org/2005/Atom}entry"
        ):
            title_el = entry.find("atom:title", ns) or entry.find(
                "{http://www.w3.org/2005/Atom}title"
            )
            title = (title_el.text if title_el is not None else "") or ""

            link_el = entry.find("atom:link", ns) or entry.find(
                "{http://www.w3.org/2005/Atom}link"
            )
            link = (link_el.get("href") if link_el is not None else "") or ""

            summary_el = (
                entry.find("atom:summary", ns)
                or entry.find("{http://www.w3.org/2005/Atom}summary")
                or entry.find("atom:content", ns)
                or entry.find("{http://www.w3.org/2005/Atom}content")
            )
            summary = strip_html(
                (summary_el.text if summary_el is not None else "") or ""
            )

            date_el = entry.find("atom:updated", ns) or entry.find(
                "{http://www.w3.org/2005/Atom}updated"
            )
            pub_date = (date_el.text if date_el is not None else "") or ""

            articles.append(
                {
                    "title": title.strip(),
                    "link": link.strip(),
                    "summary": summary[:200] + "..." if len(summary) > 200 else summary,
                    "date": pub_date.strip(),
                    "source": source_name,
                }
            )

    return articles


def scrape_source(url: str, name: str) -> list[dict]:
    try:
        data = fetch_url(url)
        return parse_rss(data, name)
    except urllib.error.URLError as exc:
        print(f"[warn] Cannot reach {name} ({url}): {exc}", file=sys.stderr)
        return []
    except Exception as exc:
        print(f"[warn] Error fetching {name}: {exc}", file=sys.stderr)
        return []


def filter_by_keyword(articles: list[dict], keyword: str) -> list[dict]:
    kw = keyword.lower()
    return [
        a
        for a in articles
        if kw in a["title"].lower() or kw in a["summary"].lower()
    ]


def display_list(articles: list[dict]) -> None:
    for i, a in enumerate(articles, 1):
        print(f"\n[{i}] {a['title']}")
        print(f"    Source : {a['source']}")
        if a["date"]:
            print(f"    Date   : {a['date']}")
        if a["summary"]:
            print(f"    Summary: {a['summary']}")
        print(f"    Link   : {a['link']}")


def display_table(articles: list[dict]) -> None:
    col_w = {"n": 3, "title": 50, "source": 15, "date": 20}
    header = (
        f"{'#':<{col_w['n']}}  "
        f"{'Title':<{col_w['title']}}  "
        f"{'Source':<{col_w['source']}}  "
        f"{'Date':<{col_w['date']}}"
    )
    sep = "-" * len(header)
    print(sep)
    print(header)
    print(sep)
    for i, a in enumerate(articles, 1):
        title = a["title"]
        if len(title) > col_w["title"]:
            title = title[: col_w["title"] - 1] + "…"
        source = a["source"][: col_w["source"]]
        date = a["date"][: col_w["date"]]
        print(
            f"{i:<{col_w['n']}}  "
            f"{title:<{col_w['title']}}  "
            f"{source:<{col_w['source']}}  "
            f"{date:<{col_w['date']}}"
        )
    print(sep)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scrape news articles from RSS feeds.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "source",
        nargs="?",
        default="",
        help="URL of an RSS feed, news site, or a keyword to filter by",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        metavar="N",
        help="Maximum number of articles to display (default: 10)",
    )
    parser.add_argument(
        "--format",
        choices=["list", "table"],
        default="list",
        help="Output format: list or table (default: list)",
    )
    parser.add_argument(
        "--output",
        metavar="FILE",
        help="Save results to a JSON file",
    )
    args = parser.parse_args()

    source_arg = args.source.strip()
    keyword = None
    sources_to_fetch = []

    if source_arg.startswith("http://") or source_arg.startswith("https://"):
        # Treat as a direct URL
        name = urllib.parse.urlparse(source_arg).netloc or source_arg
        sources_to_fetch = [(name, source_arg)]
    elif source_arg:
        # Treat as a keyword — search all default sources
        keyword = source_arg
        sources_to_fetch = [(name, url) for name, url in DEFAULT_SOURCES]
    else:
        # No argument — fetch all default sources
        sources_to_fetch = [(name, url) for name, url in DEFAULT_SOURCES]

    all_articles: list[dict] = []
    for name, url in sources_to_fetch:
        articles = scrape_source(url, name)
        all_articles.extend(articles)

    if keyword:
        all_articles = filter_by_keyword(all_articles, keyword)

    if not all_articles:
        print("No articles found.", file=sys.stderr)
        return 1

    # Deduplicate by link
    seen: set[str] = set()
    unique: list[dict] = []
    for a in all_articles:
        key = a["link"] or a["title"]
        if key not in seen:
            seen.add(key)
            unique.append(a)
    all_articles = unique[: args.limit]

    # Display
    print(
        f"\n=== News Articles ({len(all_articles)} results) ==="
        + (f" — keyword: '{keyword}'" if keyword else "")
    )

    if args.format == "table":
        display_table(all_articles)
    else:
        display_list(all_articles)

    # Optionally save
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(all_articles, f, ensure_ascii=False, indent=2)
        print(f"\nResults saved to {args.output}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
