# bot_scan.py: which Polymarket winners are bots? (public Data API v2, no key)
import json, statistics, sys, time, urllib.parse, urllib.request
from collections import Counter
from datetime import datetime, timezone

API = "https://data-api.polymarket.com/v2"
WINDOW_DAYS = 7          # how much recent history to read per wallet
MAX_FILLS = 5000         # stop paging after this many fills per wallet
AUTOMATED, LIKELY = 150, 40   # fills/day, same thresholds as the Bot Index

def get(path, **params):
    url = f"{API}/{path}?{urllib.parse.urlencode(params)}"
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "bot-scan/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 503):           # rate limited or busy: back off
                time.sleep(int(e.headers.get("Retry-After", 2 ** attempt)))
                continue
            raise
    raise RuntimeError(f"gave up on {url}")

def leaderboard(limit, period):
    return get("leaderboard", time_period=period, sort_by="PNL", limit=limit)["data"]

def recent_fills(wallet, days):
    """Every fill (taker and maker) in the last `days` days, newest first."""
    start = int(time.time()) - days * 86400
    params = dict(user=wallet, taker_only="false", start=start, limit=1000)
    fills = []
    while len(fills) < MAX_FILLS:
        page = get("trades", **params)
        fills += page["data"]
        cursor = page["pagination"]["next_cursor"]
        if not cursor:
            break
        params["cursor"] = cursor               # same filters, next page
    return fills

def profile(wallet, days):
    fills = recent_fills(wallet, days)
    if not fills:
        return None
    first, last = fills[-1]["timestamp"], fills[0]["timestamp"]
    capped = len(fills) >= MAX_FILLS
    span = (last - first) / 86400 if capped else days
    hours = {datetime.fromtimestamp(f["timestamp"], timezone.utc).hour for f in fills}
    events = Counter(f["event_slug"].rsplit("-", 1)[0] for f in fills if f.get("event_slug"))
    return {
        "fills_per_day": len(fills) / max(span, 1 / 24),
        "capped": capped,
        "active_hours": len(hours),
        "median_fill_usd": statistics.median(f["size"] * f["price"] for f in fills),
        "top_market": events.most_common(1)[0][0] if events else "-",
    }

def label(per_day):
    return "BOT" if per_day >= AUTOMATED else "likely" if per_day >= LIKELY else "manual"

limit = int(sys.argv[1]) if len(sys.argv) > 1 else 10
period = sys.argv[2] if len(sys.argv) > 2 else "month"
for row in leaderboard(limit, period):
    p = profile(row["user_id"], WINDOW_DAYS)
    name = (row["user_name"] or row["user_id"])[:22]
    if p is None:
        print(f"{row['rank']:>3} {name:<22} no fills in {WINDOW_DAYS} days")
        continue
    fpd = f"{p['fills_per_day']:,.0f}" + ("+" if p["capped"] else "")
    print(f"{row['rank']:>3} {name:<22} ${row['pnl']:>11,.0f} {fpd:>7}/day "
          f"{p['active_hours']:>2}h  ${p['median_fill_usd']:>5,.0f}  "
          f"{label(p['fills_per_day']):<7} {p['top_market'][:34]}")
