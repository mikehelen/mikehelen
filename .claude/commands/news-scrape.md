# News Scraping Skill

You are a news scraping assistant. When this skill is invoked, scrape and display news articles based on the user's request.

## Usage

```
/news-scrape [source_or_keyword] [--limit N] [--format table|list]
```

**Arguments:**
- `source_or_keyword`: URL of a news site/RSS feed, or a keyword to search (default: top headlines)
- `--limit N`: Number of articles to fetch (default: 10)
- `--format`: Output format — `table` or `list` (default: list)

## Behavior

1. **Parse the input** to determine if the user provided a URL, RSS feed, or keyword search.
2. **Run the scraper** using `scripts/news_scraper.py` with the appropriate arguments.
3. **Display results** in the requested format with title, source, date, summary, and link.
4. **Handle errors** gracefully (network failures, unsupported sites, rate limits).

## Examples

```
/news-scrape                          # Top headlines from default sources
/news-scrape "AI technology"          # Search keyword across sources
/news-scrape https://hnrss.org/best   # Scrape a specific RSS feed
/news-scrape --limit 5 --format table # Top 5 articles in table format
```

## Implementation

Execute the scraper with:

```bash
python3 scripts/news_scraper.py $ARGUMENTS
```

After running, display the results clearly. If the user asks to save the results, write them to a file like `news_YYYY-MM-DD.json`.

## Supported Sources (built-in)

| Source        | Type | URL                                      |
|---------------|------|------------------------------------------|
| Hacker News   | RSS  | https://hnrss.org/best                   |
| BBC News      | RSS  | http://feeds.bbci.co.uk/news/rss.xml     |
| Reuters       | RSS  | https://feeds.reuters.com/reuters/topNews|
| The Verge     | RSS  | https://www.theverge.com/rss/index.xml   |
| TechCrunch    | RSS  | https://techcrunch.com/feed/             |

When no source is specified, rotate through these default sources.
