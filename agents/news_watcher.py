"""
24/7 News Watcher Agent

Monitors Indian & global market news round the clock via RSS feeds and APIs.
Classifies news by impact level and alerts other agents/human.

Runs as a Paperclip agent with heartbeat every 3 minutes.
"""
import logging
import hashlib
import json
import os
from datetime import datetime

import feedparser
import requests

from config.settings import LOG_DIR

logger = logging.getLogger(__name__)

# ─── News Sources ───────────────────────────────────────────────

RSS_FEEDS = {
    # Indian Market News
    "moneycontrol_latest": "http://www.moneycontrol.com/rss/latestnews.xml",
    "moneycontrol_markets": "http://www.moneycontrol.com/rss/marketreports.xml",
    "et_markets": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
    "et_stocks": "https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms",
    "et_economy": "https://economictimes.indiatimes.com/news/economy/rssfeeds/1373380680.cms",
    "business_std_markets": "https://www.business-standard.com/rss/markets-106.rss",
    "livemint_markets": "https://www.livemint.com/rss/markets",

    # RBI Official
    "rbi_press": "https://www.rbi.org.in/pressreleases_rss.xml",
    "rbi_notifications": "https://www.rbi.org.in/notifications_rss.xml",

    # Google News (India market topics)
    "google_nifty": "https://news.google.com/rss/search?q=NIFTY+stock+market&hl=en-IN&gl=IN&ceid=IN:en",
    "google_sensex": "https://news.google.com/rss/search?q=Sensex+BSE&hl=en-IN&gl=IN&ceid=IN:en",
    "google_rbi": "https://news.google.com/rss/search?q=RBI+monetary+policy&hl=en-IN&gl=IN&ceid=IN:en",
    "google_fii": "https://news.google.com/rss/search?q=FII+DII+India+market&hl=en-IN&gl=IN&ceid=IN:en",

    # Global Markets
    "google_us_markets": "https://news.google.com/rss/search?q=US+stock+market+Wall+Street&hl=en&gl=US&ceid=US:en",
    "google_global_economy": "https://news.google.com/rss/search?q=global+economy+recession+inflation&hl=en&gl=US&ceid=US:en",
}

# Keywords that indicate high-impact news
HIGH_IMPACT_KEYWORDS = [
    "rbi", "repo rate", "interest rate", "monetary policy",
    "fed", "federal reserve", "powell",
    "crash", "circuit", "halt", "black swan",
    "war", "sanctions", "geopolitical",
    "fii", "dii", "foreign investor",
    "earnings", "quarterly results",
    "scam", "fraud", "sebi ban",
    "merger", "acquisition", "takeover",
    "ipo", "listing",
    "inflation", "cpi", "gdp",
    "ban", "regulation", "policy change",
    "budget", "fiscal deficit",
    "crude oil", "gold", "dollar rupee",
]

MEDIUM_IMPACT_KEYWORDS = [
    "nifty", "sensex", "bank nifty",
    "support", "resistance", "breakout",
    "rally", "correction", "pullback",
    "bullish", "bearish",
    "upgrade", "downgrade", "target price",
    "dividend", "bonus", "split", "buyback",
    "mutual fund", "etf",
    "sector", "rotation",
]

# Track seen articles to avoid duplicates
SEEN_FILE = os.path.join(LOG_DIR, "news_seen.json")


class NewsWatcher:
    def __init__(self):
        self.seen_ids = self._load_seen()

    def _load_seen(self) -> set:
        """Load previously seen article IDs."""
        try:
            os.makedirs(LOG_DIR, exist_ok=True)
            if os.path.exists(SEEN_FILE):
                with open(SEEN_FILE, "r") as f:
                    data = json.load(f)
                    return set(data.get("seen", []))
        except Exception:
            pass
        return set()

    def _save_seen(self):
        """Persist seen article IDs (keep last 5000)."""
        try:
            os.makedirs(LOG_DIR, exist_ok=True)
            recent = list(self.seen_ids)[-5000:]
            with open(SEEN_FILE, "w") as f:
                json.dump({"seen": recent, "updated": datetime.now().isoformat()}, f)
        except Exception as e:
            logger.warning(f"Failed to save seen articles: {e}")

    def _article_id(self, title: str, link: str) -> str:
        """Generate unique ID for an article."""
        raw = f"{title}:{link}"
        return hashlib.md5(raw.encode()).hexdigest()

    def classify_impact(self, title: str) -> str:
        """Classify news impact: HIGH / MEDIUM / LOW."""
        title_lower = title.lower()
        for keyword in HIGH_IMPACT_KEYWORDS:
            if keyword in title_lower:
                return "HIGH"
        for keyword in MEDIUM_IMPACT_KEYWORDS:
            if keyword in title_lower:
                return "MEDIUM"
        return "LOW"

    def fetch_rss_news(self) -> list:
        """Fetch news from all RSS feeds."""
        all_news = []

        for source_name, url in RSS_FEEDS.items():
            try:
                feed = feedparser.parse(url)
                for entry in feed.entries[:10]:
                    title = entry.get("title", "").strip()
                    link = entry.get("link", "")
                    article_id = self._article_id(title, link)

                    if article_id in self.seen_ids:
                        continue

                    self.seen_ids.add(article_id)
                    impact = self.classify_impact(title)

                    all_news.append({
                        "source": source_name,
                        "title": title,
                        "link": link,
                        "published": entry.get("published", ""),
                        "impact": impact,
                        "fetched_at": datetime.now().isoformat(),
                    })
            except Exception as e:
                logger.warning(f"Failed to fetch {source_name}: {e}")

        return all_news

    def fetch_nse_announcements(self) -> list:
        """Fetch NSE corporate announcements (requires `nse` library)."""
        announcements = []
        try:
            from nse import NSE
            with NSE(download_folder="/tmp") as nse:
                data = nse.announcements()
                if data and isinstance(data, list):
                    for item in data[:20]:
                        subject = item.get("desc", item.get("subject", ""))
                        symbol = item.get("symbol", "Unknown")
                        article_id = self._article_id(subject, symbol)

                        if article_id in self.seen_ids:
                            continue

                        self.seen_ids.add(article_id)
                        announcements.append({
                            "source": "nse_announcements",
                            "title": f"[{symbol}] {subject}",
                            "symbol": symbol,
                            "impact": self.classify_impact(subject),
                            "fetched_at": datetime.now().isoformat(),
                        })
        except ImportError:
            logger.debug("NSE library not installed, skipping announcements")
        except Exception as e:
            logger.warning(f"Failed to fetch NSE announcements: {e}")

        return announcements

    def scan(self) -> dict:
        """
        Run a full news scan. Returns categorized results.
        Called by Paperclip heartbeat or scheduler.
        """
        logger.info("Starting news scan...")

        rss_news = self.fetch_rss_news()
        nse_news = self.fetch_nse_announcements()

        all_news = rss_news + nse_news

        # Categorize
        high_impact = [n for n in all_news if n["impact"] == "HIGH"]
        medium_impact = [n for n in all_news if n["impact"] == "MEDIUM"]
        low_impact = [n for n in all_news if n["impact"] == "LOW"]

        self._save_seen()

        result = {
            "scan_time": datetime.now().isoformat(),
            "total_new_articles": len(all_news),
            "high_impact": high_impact,
            "high_impact_count": len(high_impact),
            "medium_impact": medium_impact,
            "medium_impact_count": len(medium_impact),
            "low_impact_count": len(low_impact),
            "escalate": len(high_impact) > 0,
        }

        if high_impact:
            logger.warning(f"HIGH IMPACT NEWS ({len(high_impact)} articles):")
            for article in high_impact:
                logger.warning(f"  -> {article['title']} [{article['source']}]")

        logger.info(
            f"Scan complete: {len(all_news)} new | "
            f"{len(high_impact)} HIGH | {len(medium_impact)} MED | {len(low_impact)} LOW"
        )

        return result

    def get_daily_summary(self) -> dict:
        """Generate a summary of today's news for pre-market brief."""
        result = self.scan()
        return {
            "type": "daily_summary",
            "date": datetime.now().strftime("%Y-%m-%d"),
            "high_impact_headlines": [n["title"] for n in result["high_impact"][:10]],
            "medium_impact_headlines": [n["title"] for n in result["medium_impact"][:10]],
            "total_articles": result["total_new_articles"],
            "recommendation": "CAUTION" if result["high_impact_count"] > 3 else "NORMAL",
        }
