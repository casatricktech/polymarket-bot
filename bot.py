"""Polymarket paper-trading bot: looks for Yes + No pairs that cost less than $1 after fees.

    python bot.py                scan once
    python bot.py --loop 10      scan every 10 seconds

It reads public data only. It has no order code and never asks for a private key.
"""
import argparse
import sys
import time
from decimal import Decimal as D

import requests

import api
from paper import PaperAccount
from strategy import fill, top_of_book


def scan(args, account):
    markets = {m["slug"]: m for m in api.crypto_markets(["btc", "eth", "sol", "xrp"]) + api.top_markets(args.markets)}
    books = api.asks([t for m in markets.values() for t in m["ids"]])
    rows = []
    for m in markets.values():
        legs = [books.get(t, []) for t in m["ids"]]
        top = top_of_book(legs, m["rate"])
        if top is None:
            continue
        rows.append((top.edge, m, top))
        quote = fill(legs, m["rate"], args.min_edge, args.max_sets)
        if quote and account.buy(m["slug"], quote, m["min_size"]):
            print(f"PAPER BUY {quote.sets:.0f} pairs at {quote.cost:.4f}, profit ${quote.edge * quote.sets:.2f}: {m['question']}")
    rows.sort(key=lambda r: r[0], reverse=True)
    print(f"\n{time.strftime('%H:%M:%S')}  {len(rows)} markets, closest to a profit first")
    print(f"{'market':<52}{'pair':>8}{'fees':>8}{'edge':>9}{'pairs':>9}")
    for edge, m, q in rows[:args.show]:
        print(f"{m['question'][:50]:<52}{q.price:>8.4f}{q.fees:>8.4f}{edge:>+9.4f}{q.sets:>9.0f}")
    print(f"paper trades {account.trades}, paper profit ${account.profit:.2f}, paper cash ${account.cash:.2f}")


def main():
    p = argparse.ArgumentParser(description="Polymarket paper-trading bot (public data, no orders)")
    p.add_argument("--markets", type=int, default=100, help="how many top-volume markets to scan")
    p.add_argument("--min-edge", type=D, default=D("0.005"), help="profit per pair required after fees, in dollars")
    p.add_argument("--max-sets", type=D, default=D(100), help="most pairs to buy in one paper trade")
    p.add_argument("--cash", type=D, default=D(1000), help="paper money to start with")
    p.add_argument("--show", type=int, default=10, help="rows to print")
    p.add_argument("--loop", type=float, default=0, metavar="SECONDS", help="repeat every SECONDS (default: scan once)")
    args = p.parse_args()
    sys.stdout.reconfigure(errors="replace", line_buffering=True)    # safe in any terminal or log file
    account = PaperAccount(args.cash, "paper_trades.jsonl")
    while True:
        try:
            scan(args, account)
        except (requests.RequestException, RuntimeError) as e:
            if not args.loop:
                raise SystemExit(f"Could not read Polymarket: {e}")
            print("skipped a scan:", e)
        if not args.loop:
            return
        time.sleep(args.loop)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
