import re

from textblob import TextBlob

# One match sets the headline. Checked before TextBlob so legal and
# market phrases are not scored as ordinary English.
_SEVERE_NEGATIVE = (
    "lawsuit",
    "class action",
    "lawsuits",
    "investor suit",
    "securities fraud",
    "fraud",
    "sec charges",
    "indicted",
    "indictment",
    "criminal",
    "bankrupt",
    "bankruptcy",
    "ponzi",
    "embezzlement",
    "money laundering",
    "accounting scandal",
    "delisted",
    "going out of business",
    "workers die",
    "fatality",
    "killed",
    "elder abuse",
    "fined",
    "fine of",
    "probe",
    "hack",
    "hacks",
    "depeg",
)

_MILD_NEGATIVE = (
    "shareholder alert",
    "deadline alert",
    "underperforms",
    "price target cut",
    "price target lowered",
    "lowers target",
    "cuts target",
    "guidance cut",
    "rated \"reduce\"",
    "reduce rating",
    "downgrade",
    "cuts rating",
    "cut rating",
    "recall",
    "slump",
    "investigation",
    "investigations",
    "fallen",
    "crash",
    "drop",
    "drops",
    "decline",
    "declines",
    "sell-off",
    "downgrades",
    "strong sell",
    "misses",
    "miss estimates",
    "earnings miss",
    "growth miss",
    "52-week low",
    "insider selling",
    "insider sells",
    "sells shares",
    "moved down",
    "shares down",
    "costs rise",
    "slide",
    "slides",
    "plunges",
    "plunge",
    "tumbles",
    "tumble",
    "dipped",
    "edges lower",
    "target cuts",
    "pt lowered",
    "facility cuts",
    "losers",
    "pulls back",
    "share price weakness",
    "price weakness",
    "sinks",
    "suspend",
    "suspends",
    "slips",
    "slipped",
    "battered",
    "steer clear",
    "breaks below",
    # Downward financial-news cues (FinBERT / financial phrase style).
    "fell",
    "profit warning",
    "profit fell",
    "profits fell",
    "profit decreased",
    "operating loss",
    "sales fell",
    "sales declined",
    "net sales decreased",
    "lowered guidance",
    "cut guidance",
    "cuts guidance",
    "job cuts",
    "laid off",
    "layoffs",
    "weak demand",
    "fell short",
    "write-down",
    "writedown",
    "impairment",
    "discontinue",
    "warning signs",
    "lose signal",
    "contamination",
    "gambling ban",
    "hit from",
    "shares sold",
    "stock sold",
    "position lessened",
    "dividend cut",
    "downgraded",
    "sell rating",
    "decreases stake",
    "lags consensus",
    "weaker earnings",
    "costs rose",
    "expenses rose",
    "losses rose",
    "record loss",
    "awarded damages",
    "net loss",
    "million loss",
    "investor losses",
    "worries hit",
    "outlook tightens",
    "app outage",
    "holdings lowered",
    "under pressure",
    "q3 miss",
    "drift lower",
    "failed to",
    "under attack",
    "crackdown",
    "reduces stake",
    "loss concerns",
    "sliding",
    "scrutiny",
    "moves lower",
    "weaker returns",
    "lag estimates",
    "lags estimates",
    "loss-making",
    "borrowed time",
    "demand weakens",
    "disconnected",
    "911 calls",
    "breakdown",
    "death cross",
    "overselling",
    "oversold",
    "bearish",
    "fear levels",
    "trimming",
    "trade war",
    "overvalued",
    "above fair value",
    "significant dip",
    "losses in focus",
    "theft",
    "warning on",
    "warns",
    "outage",
    "threat to",
    "downturn",
)

_STRONG_POSITIVE = (
    "earnings beat",
    "tops estimates",
    "top estimates",
    "topped estimates",
    "price target raised",
    "raises target",
    "lifts target",
    "target raised",
    "upgrade",
    "outperforms",
    "dividend increase",
    "raises guidance",
    "raised guidance",
    "raised earnings guidance",
    "raises full-year guidance",
    "raised full-year guidance",
    "raised outlook",
    "raised revenue outlook",
    "raises outlook",
    "eps beat",
    "beats estimates",
    "revenue topped",
    "revenues increase",
    "revenue gain",
    "margin expands",
    "margins improving",
    "guidance reaffirmed",
    "fda approval",
    "met primary endpoint",
    "positive data",
    # Upward financial-news cues (FinBERT / financial phrase style).
    "profit rose",
    "profits rose",
    "profit increased",
    "profits increased",
    "earnings rose",
    "earnings increased",
    "sales rose",
    "sales increased",
    "net sales increased",
    "margin rose",
    "orders rose",
    "guidance raise",
    "raised to buy",
    "upbeat",
    "upgraded",
    "upgrades",
    "outperforming",
    "raised to outperform",
)

_MILD_POSITIVE = (
    "buy rating",
    "maintains buy",
    "awarded",
    "rises",
    "gains",
    "jumps",
    "jump",
    "pumps",
    "rallies",
    "climbs",
    "closed up",
    "buyback",
    "buybacks",
    "buys back",
    "buy back",
    "repurchases",
    "shareholders approve",
    "shareholders back",
    "adding jobs",
    "makes new investment",
    "rose",
    "signed an agreement",
    "cooperation agreement",
    "new contract",
    "contract worth",
    "won a contract",
    "joint venture",
    "partnership",
    "expansion",
    "to rise",
    "revenues rise",
    "shareholder return",
    "month high",
    "52-week high",
    "more branches",
    "opening date",
    "in grants",
    "shares bought",
    "stock bought",
    "shares purchased",
    "stock purchased",
    "shares acquired",
    "stock acquired",
    "moved up",
    "maintained at overweight",
    "partner of the year",
    "profits rise",
    "revenue edges up",
    "restores power",
    "remains a buy",
    "stake raised",
    "increases holdings",
    "headed higher",
    "soaring",
    "advances",
    "issuer bid",
    "reports record",
    "strong third quarter",
    "strong results",
    "sales growth",
    "profit growth",
    "growth story",
    "dividend is up",
    "stronger profit",
    "forecasts explode",
    "transaction in own shares",
    "holdings raised",
    "loaded up",
    "bets big",
    "jumped",
    "shares rise",
    "conviction list",
    "lifeline",
    "trust charter",
    "team up",
    "buying opportunity",
    "rated buy",
    "fueling growth",
    "doesn't run afoul",
    "exempts",
    "gaining strength",
    "gaining strengh",
    "bullishness",
    "supported by",
    "raises dividend",
    "raised its payout",
    "poised for growth",
    "whales are buying",
    "are exploding",
    "expands crypto",
)

_BOOST_WORDS = ("surge", "rally", "record", "breakout")


def _has_phrase(text: str, phrase: str) -> bool:
    if " " in phrase:
        return phrase in text
    return re.search(rf"\b{re.escape(phrase)}\b", text) is not None


def _declares_dividend(text: str) -> bool:
    return "dividend" in text and re.search(r"\bdeclar\w*\b", text) is not None


def _sells_shares(text: str) -> bool:
    holding = re.search(r"\b(shares|stock)\b", text) is not None
    if not holding:
        return False
    if re.search(r"\bsells\b|\bsold\b|\bselling\b", text):
        return True
    return re.search(r"\b(planned|proposed)\b.{0,48}\bsale\b", text) is not None


def _rose_but_lagged(text: str) -> bool:
    """'Stock rises, still underperforms' is a mixed day, not a rating cut."""
    return "underperforms" in text and re.search(r"\b(rises|rose|rising)\b", text) is not None


def _acquires_business(text: str) -> bool:
    return re.search(r"\bacquires\b", text) is not None and not re.search(
        r"\b(shares|stake|stock)\b", text
    )


def _dividend_payment(text: str) -> bool:
    """A scheduled dividend date is not a cut or a miss."""
    return "dividend" in text and re.search(r"\bpayment\b|\bdue\b", text) is not None and not re.search(
        r"\b(cut|miss|suspend)", text
    )


def _institutions_bought(text: str) -> bool:
    """'Shares in X Purchased' is a filing buy even when the words are not adjacent."""
    bought = re.search(r"\b(bought|purchased|purchases|acquired|acquires|buys)\b", text)
    if bought and re.search(r"\b(shares|stock|holdings)\b", text):
        return True
    return bought is not None and "new position" in text


def _protocol_exploit(text: str) -> bool:
    """A drained protocol is not a company that 'exploits' demand."""
    return re.search(r"\bexploits?\b", text) is not None and re.search(
        r"\$|attack|hack|stolen|drained|protocol", text
    ) is not None


def _penalty_fine(text: str) -> bool:
    """A regulatory fine. The adjective 'fine' is not a penalty."""
    return re.search(r"\b(million|billion|the|a)\s+fine\b", text) is not None


def _price_fall(text: str) -> bool:
    """A price fall. 'This fall' is the season."""
    text = re.sub(r"\b(this|next|in the|into the)\s+fall\b", " ", text)
    return re.search(r"\bfalls?\b", text) is not None


def _declines_to_act(text: str) -> bool:
    """'Declined to comment' is not a drop in results."""
    return re.search(r"\bdeclin\w*\s+to\b", text) is not None


def _tops_estimates(text: str) -> bool:
    """'Tops estimates' is a beat. 'Revenue tops $1 billion' is a level, not a beat."""
    return re.search(r"\btops?\b", text) is not None and re.search(
        r"\b(estimate|estimates|eps|earnings)\b", text
    ) is not None


def _raises_outlook(text: str) -> bool:
    return "outlook" in text and re.search(r"\braises?\b|\braised\b|\blifts?\b|\blifted\b", text) is not None


def _cuts_outlook(text: str) -> bool:
    return "outlook" in text and re.search(r"\bcuts?\b", text) is not None


def _lifts_guidance(text: str) -> bool:
    return "guidance" in text and re.search(r"\blifts?\b|\blifted\b", text) is not None


def _reaffirms_guidance(text: str) -> bool:
    return "guidance" in text and re.search(r"\breaffirm\w*\b", text) is not None


def _announces_dividend(text: str) -> bool:
    return "dividend" in text and "announc" in text


def _loses_customers(text: str) -> bool:
    return re.search(r"\blose\b|\bloses\b|\blosing\b", text) is not None and re.search(
        r"\b(customers|subscribers)\b", text
    ) is not None


def _plaintiff_alert(text: str) -> bool:
    return re.search(r"\balert\b", text) is not None and "remind" in text


def _filing_notice(text: str) -> bool:
    if "seasonal return" in text or "appropriate steps" in text:
        return True
    return re.search(r"\bform\s+(4|8\.3|8-?k|10-q|424b2|424b3|fwp|f-10)\b", text) is not None


def _raises_forecast(text: str) -> bool:
    return "forecast" in text and re.search(r"\braises?\b|\braised\b|\braising\b", text) is not None


def _beats_results(text: str) -> bool:
    return re.search(r"\b(beats?|surpasses)\b", text) is not None and re.search(
        r"\b(earnings|revenue|revenues|guidance|profit|forecast|estimates)\b", text
    ) is not None


def _quoted_percent_up(text: str) -> float | None:
    """'Stock: $367, Up 1.48%' is a gain. 'Up 0.00%' is flat, not a rally."""
    if "share" not in text and "stock" not in text:
        return None
    match = re.search(r"\bup\s+(\d+(?:\.\d+)?)%", text)
    if match is None:
        return None
    return 0.2 if float(match.group(1)) > 0 else 0.0


_BENIGN_DROP = re.compile(
    r"\b(wait times?|vacanc(?:y|ies)|costs?|expenses?|unemployment|complaints?)\b"
    r".{0,40}\b(decline|declines|declined|fall|falls|fell|drop|drops)\b"
    r"|"
    r"\b(decline|declines|declined|fall|falls|fell|drop|drops)\b"
    r".{0,24}\b(wait times?|vacanc(?:y|ies)|costs?|expenses?)\b"
)


def _without_benign_drops(text: str) -> str:
    """A drop in wait times, vacancy, or costs is not a falling share price."""
    if not _BENIGN_DROP.search(text):
        return text
    return re.sub(r"\b(decline|declines|declined|fall|falls|fell|drop|drops)\b", " ", text)


def _cuts_jobs(text: str) -> bool:
    return re.search(r"\bcut\b", text) is not None and re.search(
        r"\b(jobs|workforce|employees)\b", text
    ) is not None


def _mentions_target(text: str) -> bool:
    return "target" in text and "stake" not in text


def _cuts_target(text: str) -> bool:
    return _mentions_target(text) and re.search(r"\bcuts?\b|\blowers?\b|\blowered\b", text) is not None


def _raises_target(text: str) -> bool:
    if _cuts_target(text) or not _mentions_target(text):
        return False
    return re.search(r"\braises?\b|\braised\b", text) is not None


def _raises_price_target(text: str) -> bool:
    """'to $525 from $518' is a raise even without the word raised."""
    if "price target" not in text or " from " not in text:
        return False
    amounts = [
        float(number.replace(",", ""))
        for number in re.findall(r"\$(\d[\d,]*(?:\.\d+)?)", text)
    ]
    return len(amounts) >= 2 and amounts[0] > amounts[1]


def _axes_jobs(text: str) -> bool:
    return "jobs" in text and re.search(r"\baxe[sd]?\b", text) is not None


def _how_low_can_it_go(text: str) -> bool:
    return "how low can" in text and " go" in text


def _rejects_merger(text: str) -> bool:
    return bool(re.search(r"\b(reject|rejects|oppose|opposes|opposed)\b", text)) and "merger" in text


def _bullish_outlook(text: str) -> bool:
    return "outlook" in text and ("bullish" in text or "stronger" in text)


def _boosts_forecasts(text: str) -> bool:
    return "forecast" in text and "boost" in text


def _secures_funding(text: str) -> bool:
    return "funding" in text and re.search(r"\bsecur\w*\b", text) is not None


def _price_down_percent(text: str) -> bool:
    return re.search(r"\b(lost|down)\s+\d", text) is not None


def _lowers_price_target(text: str) -> bool:
    """'Adjusts price target to $330 from $368' is a cut even without the word cut."""
    if "price target" not in text or " from " not in text:
        return False
    amounts = [
        float(number.replace(",", ""))
        for number in re.findall(r"\$(\d[\d,]*(?:\.\d+)?)", text)
    ]
    return len(amounts) >= 2 and amounts[0] < amounts[1]


def _creates_jobs(text: str) -> bool:
    return "jobs" in text and re.search(r"\b(adding|create|creates|creating)\b", text) is not None


def _commercial_win(text: str) -> bool:
    """Contract, plant, or revenue-scale headlines that read as ordinary English."""
    if re.search(r"\b(decline|declines|loss|losses|lower|weak)\b", text):
        return False
    if re.search(r"\brevenues?\b", text) and re.search(r"\b(billion|million)\b", text):
        return True
    if re.search(r"\b(helping|helps)\b", text) and re.search(r"\bbuild\w*\b", text):
        return True
    return "world's largest" in text


def _selloff_is_the_story(text: str) -> bool:
    """A selloff called a buying opportunity is the bullish call, not the drop."""
    return "selloff" in text and "buying opportunity" not in text


def _stock_is_falling(text: str) -> bool:
    """'Stock is falling' is a drop. 'Falling profit' beside a guidance raise is mixed."""
    return re.search(r"\bfalling\b", text) is not None and re.search(
        r"\b(stock|stocks|shares|share)\b", text
    ) is not None


def _secures_deal(text: str) -> bool:
    return re.search(r"\bsecur(?:es|ed|ing)\b", text) is not None and (
        re.search(r"\$", text) is not None or re.search(r"\b(deal|contract)\b", text) is not None
    )


def _priced_contract(text: str) -> bool:
    return "contract" in text and "$" in text


def _holders_up_percent(text: str) -> bool:
    """'Investors are up 54%' is a gain. 'Up 0.00%' stays flat."""
    match = re.search(r"\bare\s+up\s+(\d+(?:\.\d+)?)%", text)
    return match is not None and float(match.group(1)) > 0


def _gift_to_charity(text: str) -> bool:
    return "charity" in text


def _early_warning_filing(text: str) -> bool:
    """A Canadian early-warning release is a holding notice, not a profit warning."""
    return "early warning" in text


def _analyst_cut(text: str) -> bool:
    return "cut it" in text or bool(re.search(r"\bwhy did\b", text) and re.search(r"\bcut\b", text))


def _loses_ground(text: str) -> bool:
    return re.search(r"\blose\b|\bloses\b|\blosing\b", text) is not None and "ground" in text


def _avoid_the_stock(text: str) -> bool:
    return re.search(r"\bavoid\b", text) is not None and re.search(r"\bstocks?\b", text) is not None


def _kursziel_cut(text: str) -> bool:
    """German 'Kursziel ... gesenkt' is a lowered price target."""
    return "kursziel" in text and "gesenkt" in text


def _cuts_to_sell(text: str) -> bool:
    return re.search(r"\bcuts?\b", text) is not None and "to sell" in text


def _not_that_strong(text: str) -> bool:
    return re.search(r"\b(don't|doesn't|do not)\s+make\b", text) is not None


def _invests(text: str) -> bool:
    return re.search(r"\binvests\b", text) is not None


def _quote_page(text: str) -> bool:
    """A quote, chart, or reference page is not a market call."""
    return any(
        phrase in text
        for phrase in (
            "stock quote",
            "price and data",
            "advanced charts",
            "volatility & greeks",
            "volatility and greeks",
            "mine guide",
        )
    )


def _volatility_eases(text: str) -> bool:
    return "volatility" in text and re.search(r"\b(drop|drops|dropped)\b", text) is not None


def _ranking(text: str) -> bool:
    """'Rank X lower than Y' is an ordering, not a price decline."""
    return re.search(r"\brank\b", text) is not None


def _hands_over(text: str) -> bool:
    return "hands its" in text or "hands it over" in text


def _executive_appointment(text: str) -> bool:
    return re.search(r"\bappoints\b", text) is not None and re.search(
        r"\b(cfo|ceo|chair|director)\b", text
    ) is not None


def _best_stock_list(text: str) -> bool:
    return "best" in text and re.search(r"\bstocks\b", text) is not None


def _announces_distribution(text: str) -> bool:
    return "distribution" in text and "announc" in text


def _rebounds(text: str) -> bool:
    """A rebound is the event. The earlier slump or low is the setup."""
    return re.search(r"\brebounds?\b", text) is not None


def _soars(text: str) -> bool:
    """'Crypto soars, oil tumbles' is the rally. The other asset's drop is not the call."""
    return re.search(r"\bsoars?\b", text) is not None


def _cheap_despite_the_drop(text: str) -> bool:
    """A bargain or 'undervalued despite the fall' is the bullish claim."""
    if "bargain" in text:
        return True
    return "undervalued" in text and "despite" in text


def _assesses_a_risk(text: str) -> bool:
    """A board launched to assess a threat is not the threat itself."""
    return "assess" in text and "threat" in text


def _comparison_question(text: str) -> bool:
    """Horse-race headlines. The word 'better' is not a rating change."""
    if "?" not in text:
        return False
    return " vs" in text or "which " in text or "should you" in text


def headline_is_severe(headline: str) -> bool:
    """True when a headline should remove the name from the Top 10."""
    text = (headline or "").lower()
    return any(_has_phrase(text, phrase) for phrase in _SEVERE_NEGATIVE) or _protocol_exploit(text)


def _is_severe(score: float) -> bool:
    return score <= -0.99


def story_polarity(title: str, summary: str = "", ticker_sentiment: float | None = None) -> float:
    """Score one story for the headline shown to the reader.

    The title is scored on its own. A clear title score wins, including a
    severe title. A severe word in the summary cannot force -1 unless the
    title itself is severe. When the title is flat, non-severe summary rules
    apply, then the provider's per-ticker sentiment. Alpha Vantage supplies
    that score today. When an EODHD key is used for Crypto, TSX, and LSE,
    keep this same structure.
    """
    title_score = headline_polarity(title or "")
    if _is_severe(title_score) or abs(title_score) >= 0.05:
        return title_score

    summary = (summary or "").strip()
    if summary:
        summary_score = headline_polarity(summary)
        if not _is_severe(summary_score) and abs(summary_score) >= 0.05:
            return summary_score

    if ticker_sentiment is None:
        return title_score
    try:
        score = float(ticker_sentiment)
    except (TypeError, ValueError):
        return title_score
    return max(min(score, 1.0), -1.0)


def ruled_polarity(headline: str) -> float | None:
    """Phrase-list score, or None when the headline would fall through to TextBlob."""
    text = (headline or "").lower().replace("\u2019", "'").replace("\u2018", "'")
    if any(_has_phrase(text, phrase) for phrase in _SEVERE_NEGATIVE) or _penalty_fine(text) or _protocol_exploit(text):
        return -1.0
    if _beats_results(text) and re.search(r"\bloss\b", text):
        return 0.0
    scored = _without_benign_drops(text)
    scored = re.sub(r"\bdeclin\w*\s+to\b", " ", scored) if _declines_to_act(scored) else scored
    if _volatility_eases(scored):
        return 0.2
    if _rose_but_lagged(text):
        return 0.0
    if _rebounds(text) or _soars(text) or _cheap_despite_the_drop(text):
        return 0.2
    if _assesses_a_risk(text):
        scored = scored.replace("threat to", " ")
    negative_phrases = () if "?" in text else _MILD_NEGATIVE
    if (
        any(_has_phrase(scored, phrase) for phrase in negative_phrases)
        or _price_fall(scored)
        or _sells_shares(scored)
        or _lowers_price_target(text)
        or _cuts_target(text)
        or _axes_jobs(text)
        or _cuts_jobs(text)
        or _price_down_percent(text)
        or _how_low_can_it_go(text)
        or _rejects_merger(text)
        or _cuts_outlook(text)
        or _loses_customers(text)
        or _plaintiff_alert(text)
        or _protocol_exploit(text)
        or _selloff_is_the_story(scored)
        or _stock_is_falling(scored)
        or _analyst_cut(text)
        or _loses_ground(text)
        or _avoid_the_stock(text)
        or _kursziel_cut(text)
        or _cuts_to_sell(text)
        or _not_that_strong(text)
    ):
        return -0.5
    if (
        any(_has_phrase(text, phrase) for phrase in _STRONG_POSITIVE)
        or _raises_outlook(text)
        or _tops_estimates(text)
        or _raises_target(text)
        or _raises_price_target(text)
        or _boosts_forecasts(text)
        or _raises_forecast(text)
        or _beats_results(text)
        or _lifts_guidance(text)
        or _reaffirms_guidance(text)
    ):
        return 0.5
    quoted_up = _quoted_percent_up(text)
    if quoted_up:
        return quoted_up
    if _declares_dividend(text) or _announces_dividend(text) or _announces_distribution(text) or _creates_jobs(text) or _commercial_win(text) or _bullish_outlook(text) or _secures_funding(text) or _secures_deal(text) or _priced_contract(text) or _institutions_bought(text) or _holders_up_percent(text) or _acquires_business(text) or _invests(text) or _best_stock_list(text) or any(
        _has_phrase(text, phrase) for phrase in _MILD_POSITIVE
    ):
        return 0.2
    if quoted_up == 0.0 or _comparison_question(text) or "?" in text or _assesses_a_risk(text) or _dividend_payment(text) or _filing_notice(text) or _gift_to_charity(text) or _early_warning_filing(text) or _quote_page(text) or _ranking(text) or _hands_over(text) or _executive_appointment(text):
        return 0.0
    return None


def headline_polarity(headline: str) -> float:
    """Score one headline from -1 to 1.

    Severe legal or fraud language wins outright. A target cut in the same
    headline as a buy rating stays negative. Ordinary wording still uses TextBlob.
    """
    ruled = ruled_polarity(headline)
    if ruled is not None:
        return ruled
    text = (headline or "").lower().replace("\u2019", "'").replace("\u2018", "'")
    polarity = TextBlob(headline or "").sentiment.polarity
    if any(_has_phrase(text, word) for word in _BOOST_WORDS):
        polarity += 0.1
    return max(min(polarity, 1.0), -1.0)


class SentimentEngine:
    def __init__(self):
        pass

    def analyze_headlines(self, ticker, headlines):
        """Analyzes a list of headlines and returns an aggregated sentiment report."""
        if not headlines or "No current news" in headlines[0]:
            return {"score": 0.0, "label": "neutral", "total": 0, "headline_scores": []}

        headline_scores = []
        total_polarity = 0.0
        for headline in headlines:
            if isinstance(headline, dict):
                label = str(headline.get("title") or "")
                polarity = story_polarity(
                    label,
                    str(headline.get("summary") or ""),
                    headline.get("ticker_sentiment"),
                )
            else:
                label = headline
                polarity = headline_polarity(headline)
            total_polarity += polarity
            headline_scores.append((label, round(polarity, 2)))

        avg_polarity = total_polarity / len(headlines)
        if avg_polarity > 0.05:
            label = "bullish"
        elif avg_polarity < -0.05:
            label = "bearish"
        else:
            label = "neutral"

        return {
            "score": round(avg_polarity, 4),
            "label": label,
            "total": len(headlines),
            "headline_scores": headline_scores,
        }
