"""Public Polymarket market data. No account and no key."""
import json
import time
from decimal import Decimal as D

import requests

GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
http = requests.Session()


def call(method, url, **kw):
    for attempt in range(5):
        r = http.request(method, url, timeout=20, **kw)
        if r.status_code not in (429, 503):
            r.raise_for_status()
            return r.json()
        time.sleep(0.5 * 2 ** attempt)
    raise RuntimeError("still rate limited: " + url)


def parse(m):
    """Keep only what the bot needs. None if the market can't be traded right now."""
    ids, outcomes = json.loads(m.get("clobTokenIds") or "[]"), json.loads(m.get("outcomes") or "[]")
    if len(ids) != 2 or m.get("closed") or not m.get("acceptingOrders"):
        return None
    fee = (m.get("feeSchedule") or {}) if m.get("feesEnabled") else {}
    if fee.get("exponent", 1) != 1:
        return None                         # a fee formula this bot doesn't know
    return {"slug": m["slug"], "question": m["question"], "ids": ids, "outcomes": outcomes,
            "rate": D(str(fee.get("rate", 0))), "min_size": D(str(m.get("orderMinSize") or 5))}


def top_markets(limit):
    """Open markets with the most volume in the last 24 hours."""
    data = call("GET", GAMMA + "/markets", params={"closed": "false", "active": "true", "limit": limit,
                                                   "order": "volume24hr", "ascending": "false"})
    return [p for p in map(parse, data) if p]


def crypto_markets(assets, minutes=15):
    """The Up/Down markets for the current window, for example btc-updown-15m-<start>."""
    start = int(time.time()) // (minutes * 60) * (minutes * 60)
    data = call("GET", GAMMA + "/events", params={"slug": [f"{a}-updown-{minutes}m-{start}" for a in assets]})
    return [p for e in data for p in map(parse, e["markets"]) if p]


def asks(token_ids):
    """Asks for many outcomes in few requests: {token_id: [(price, size), ...]}."""
    books = {}
    for i in range(0, len(token_ids), 100):
        for b in call("POST", CLOB + "/books", json=[{"token_id": t} for t in token_ids[i:i + 100]]):
            books[b["asset_id"]] = [(D(a["price"]), D(a["size"])) for a in b["asks"]]
    return books
