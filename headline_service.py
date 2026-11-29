"""Headline fetch + sentiment enrichment without Streamlit."""

from __future__ import annotations

import re

from market_data import MarketData
from sentiment_engine import story_polarity

_LEGAL_SUFFIX = re.compile(
    r",?\s+\b(inc|incorporated|corp|corporation|ltd|limited|llc|plc|co|company|etf|etn)\.?\b",
    re.IGNORECASE,
)


def _fold(text: str) -> str:
    cleaned = (text or "").replace("'", "").replace("’", "").replace(".", "")
    return re.sub(r"[^a-z0-9]+", " ", cleaned.lower()).strip()


def asset_mention_labels(ticker: str, company_name: str = "") -> list[str]:
    """Ticker symbols and cleaned company name that a headline must contain."""
    labels: list[str] = []
    raw = (ticker or "").strip().upper()
    exchange_listing = raw.endswith((".LON", ".TRT"))
    ticker_tokens = () if exchange_listing else (raw, raw.split(".", 1)[0], raw.replace("-USD", ""), raw.replace("=F", ""))
    for token in ticker_tokens:
        token = token.strip()
        if len(token) >= 2 and token not in labels:
            labels.append(token)
    name = company_name or ""
    for inner in re.findall(r"\(([^)]+)\)", name):
        inner = inner.strip().upper()
        if len(inner) >= 2 and inner not in labels and " " not in inner:
            labels.append(inner)
    name = re.sub(r"\([^)]*\)", " ", name)
    name = _LEGAL_SUFFIX.sub("", name)
    name = re.sub(r"\s+", " ", name).strip(" .,-")
    if name.lower().startswith("the "):
        name = name[4:].strip()
    if len(_fold(name)) >= 3:
        labels.append(name)
    generic = {
        "group", "holdings", "company", "corporation", "limited", "international",
        "financial", "property", "properties", "resources", "services", "capital",
        "energy", "mining", "power", "global", "brands", "communications",
        "industries", "partners", "bank", "canadian", "british", "american",
        "national", "general", "united", "royal", "first",
    }
    for token in _fold(name).split():
        if len(token) >= 5 and token not in generic and token not in {_fold(label) for label in labels}:
            labels.append(token)
    return labels


def _listing_close_match(title: str, company_name: str) -> bool:
    """True when a London or Toronto headline nearly spells the company name."""
    from difflib import SequenceMatcher

    generic = {
        "group", "holdings", "company", "corporation", "limited", "international",
        "financial", "property", "properties", "resources", "services", "capital",
        "energy", "mining", "power", "global", "brands", "communications",
        "industries", "partners", "bank", "canadian", "british", "american",
        "national", "general", "united", "royal", "first",
    }
    tokens = [token for token in _fold(company_name).split() if len(token) >= 5 and token not in generic]
    words = _fold(title).split()
    if not tokens or not words:
        return False
    for token in tokens:
        for word in words:
            if abs(len(word) - len(token)) > 2:
                continue
            if SequenceMatcher(None, token, word).ratio() >= 0.84:
                return True
    if len(tokens) >= 2:
        phrase = " ".join(tokens)
        width = len(tokens)
        for index in range(0, len(words) - width + 1):
            window = " ".join(words[index:index + width])
            if SequenceMatcher(None, phrase, window).ratio() >= 0.8:
                return True
    return False


_CRYPTO_GENERIC = {
    "flow", "turbo", "cash", "rate", "rates", "bank", "dollar", "growth", "market",
    "price", "prices", "stock", "stocks", "share", "shares", "earnings",
}


def title_mentions_asset(title: str, ticker: str, company_name: str = "") -> bool:
    folded = _fold(title)
    if not folded:
        return False
    raw = (ticker or "").strip().upper()
    if raw.endswith("-USD"):
        symbol = raw[:-4]
        if symbol and re.search(rf"(?<![A-Z0-9]){re.escape(symbol)}(?![A-Z0-9])", title or ""):
            return True
    padded = f" {folded} "
    for label in asset_mention_labels(ticker, company_name):
        needle = _fold(label)
        if len(needle) < 2:
            continue
        if raw.endswith("-USD") and needle in _CRYPTO_GENERIC:
            continue
        if f" {needle} " in padded:
            return True
    if raw.endswith((".LON", ".TRT")) and _listing_close_match(title, company_name):
        return True
    if raw.endswith("-USD"):
        kept = [
            token for token in _fold(company_name).split()
            if len(token) >= 5 and token not in _CRYPTO_GENERIC
        ]
        if kept and _listing_close_match(title, " ".join(kept)):
            return True
    return False


def story_mentions_asset(item: dict, ticker: str, company_name: str, title: str) -> bool:
    """The asset must be named in the headline or the article text."""
    summary = str(item.get("summary") or "")
    return title_mentions_asset(title, ticker, company_name) or title_mentions_asset(
        summary, ticker, company_name
    )


def row_company_name(row: dict) -> str:
    for key in ("Company", "Commodity", "Name"):
        value = str(row.get(key) or "").strip()
        if value:
            return value
    return ""


def headline_identity(title: str) -> str:
    """Same wording is one headline, even when the feed repeats it on another URL."""
    return " ".join(str(title or "").lower().split())


def headlines_from_news_items(
    news_items: list,
    *,
    ticker: str = "",
    company_name: str = "",
) -> tuple[list[str], list[str]]:
    matched: list[tuple[float, int, str, str]] = []
    require_mention = bool(ticker or company_name)
    for index, item in enumerate(news_items):
        title = item.get("title", "")
        url = item.get("url", "")
        if not title or (not url and str(title).startswith("No current news found")):
            continue
        if require_mention and not story_mentions_asset(item, ticker, company_name, title):
            continue
        try:
            relevance = float(item.get("relevance") or 0)
        except (TypeError, ValueError):
            relevance = 0.0
        matched.append((relevance, -index, title, url))
    matched.sort(reverse=True)
    seen_titles: set[str] = set()
    unique: list[tuple[str, str]] = []
    for _relevance, _index, title, url in matched:
        identity = headline_identity(title)
        if not identity or identity in seen_titles:
            continue
        seen_titles.add(identity)
        unique.append((title, url))
        if len(unique) >= 10:
            break
    return [title for title, _url in unique], [url for _title, url in unique]


def _items_for_titles(news_items: list, headlines: list[str]) -> list[dict]:
    pool = [item for item in news_items if isinstance(item, dict)]
    chosen = []
    for title in headlines:
        found = None
        for index, item in enumerate(pool):
            if item.get("title") == title:
                found = pool.pop(index)
                break
        chosen.append(found or {"title": title})
    return chosen


def polarity_from_headlines(headlines: list[str]) -> float:
    if not headlines:
        return 0.0
    return sum(story_polarity(headline) for headline in headlines) / len(headlines)


def polarity_from_news_items(items: list[dict]) -> float:
    if not items:
        return 0.0
    return sum(
        story_polarity(
            str(item.get("title") or ""),
            str(item.get("summary") or ""),
            item.get("ticker_sentiment"),
        )
        for item in items
    ) / len(items)


def fetch_news_items(ticker: str, *, fail_fast: bool = False) -> list[dict]:
    try:
        return MarketData().get_news_items(ticker, fail_fast=fail_fast)
    except Exception:
        return []


def scrub_stored_headlines(row: dict) -> dict:
    """Drop saved headlines that do not name this asset, and rescore the rest."""
    texts = list(row.get("_headline_texts") or [])
    if not texts:
        return row
    urls = list(row.get("_headline_urls") or [])
    summaries = list(row.get("_headline_summaries") or [])
    av_scores = list(row.get("_headline_av_scores") or [])
    ticker = str(row.get("_source_ticker") or row.get("Ticker") or "")
    company_name = row_company_name(row)
    stored = [
        {
            "title": title,
            "url": urls[idx] if idx < len(urls) else "",
            "summary": summaries[idx] if idx < len(summaries) else "",
            "ticker_sentiment": av_scores[idx] if idx < len(av_scores) else None,
        }
        for idx, title in enumerate(texts)
    ]
    headlines, headline_urls = headlines_from_news_items(
        stored,
        ticker=ticker,
        company_name=company_name,
    )
    if headlines == texts and headline_urls == urls[: len(texts)]:
        return row
    chosen = _items_for_titles(stored, headlines)
    updated = dict(row)
    updated["_headline_texts"] = headlines
    updated["_headline_urls"] = headline_urls
    updated["_headline_summaries"] = [str(item.get("summary") or "") for item in chosen]
    updated["_headline_av_scores"] = [item.get("ticker_sentiment") for item in chosen]
    updated["Headlines"] = len(headlines)
    updated["Headline Sentiment"] = round(polarity_from_news_items(chosen), 3) if chosen else 0.0
    return updated


def enrich_result_row(row: dict) -> dict:
    """Return a copy of a screener row with headline fields populated."""
    enriched = dict(row)
    ticker = enriched.get("_source_ticker") or enriched.get("Ticker")
    if not ticker:
        return enriched

    company_name = row_company_name(enriched)
    news_items = fetch_news_items(ticker)
    headlines, urls = headlines_from_news_items(
        news_items,
        ticker=str(ticker),
        company_name=company_name,
    )
    chosen = _items_for_titles(news_items, headlines)
    polarity = polarity_from_news_items(chosen)

    enriched["Headline Sentiment"] = round(polarity, 3)
    enriched["Headlines"] = len(headlines)
    enriched["_headline_texts"] = headlines[:10]
    enriched["_headline_urls"] = urls[:10]
    enriched["_headline_summaries"] = [str(item.get("summary") or "") for item in chosen]
    enriched["_headline_av_scores"] = [item.get("ticker_sentiment") for item in chosen]
    return enriched


def enrich_result_rows(rows: list[dict]) -> list[dict]:
    return [enrich_result_row(row) for row in rows]
