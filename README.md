# Polymarket Bot

A small Polymarket bot in Python that trades on paper. It reads live order books, subtracts the real fees and shows how close each market is to a risk-free profit.

**No account, no private key, no orders.** The code can't place a trade, and it never asks for a key. You can check that yourself: it's about 200 lines.

New to this? Start with the [Polymarket bot guide](https://polymarket.college/polymarket-bot).

## Quick start

You need Python 3.10 or newer.

```bash
git clone https://github.com/casatricktech/polymarket-bot.git
cd polymarket-bot
pip install -r requirements.txt
python bot.py
```

Real output from December 25, 2026 (shortened):

```text
23:14:38  80 markets, closest to a profit first
market                                                  pair    fees     edge    pairs
Trump out as President before 2027?                   1.0010  0.0000  -0.0010   185118
Will China invade Taiwan by end of 2026?              1.0010  0.0000  -0.0010   116711
Will the U.S. invade Iran before 2027?                1.0010  0.0000  -0.0010     1000
paper trades 0, paper profit $0.00, paper cash $1000.00
```

Zero trades is the honest result. No pair cost less than $1, so the bot bought nothing.

## How it works

Every Polymarket market has two outcomes, and exactly one of them pays $1. If one share of each costs less than $1 **after fees**, the difference is profit whatever happens.

1. Load the 100 markets with the most volume, plus the current 15-minute crypto markets.
2. Read both order books for each one.
3. Add the price and the taker fee of both sides: `rate × price × (1 − price)` per share, using each market's own rate.
4. If a pair costs less than $1 by at least `--min-edge`, buy it on paper and log it to `paper_trades.jsonl`.

These gaps are rare and close fast. Treat this as a way to learn and measure, not as a money machine. [Are Polymarket bots profitable?](https://polymarket.college/blog/are-polymarket-bots-profitable) has the numbers.

## Options

| Option | Default | What it does |
|---|---|---|
| `--loop SECONDS` | off | Keep scanning |
| `--markets` | 100 | How many top-volume markets to scan |
| `--min-edge` | 0.005 | Profit per pair required after fees, in dollars |
| `--max-sets` | 100 | Most pairs in one paper trade |
| `--cash` | 1000 | Paper money to start with |

## Which top traders are bots?

`bot_scan.py` reads Polymarket's profit leaderboard and measures how each wallet trades. It needs no extra packages.

```bash
python bot_scan.py 10 month
```

For the full ranking, see the [Bot Index](https://polymarket.college/bots): the top 1,000 Polymarket bots, updated through the day.

## Files

| File | Job |
|---|---|
| `bot.py` | The scan loop and the printed table |
| `strategy.py` | Fees, and walking the order books |
| `paper.py` | The paper account and trade log |
| `api.py` | Public market data |
| `bot_scan.py` | Finds bots among the top traders |

Run the tests with `python -m unittest discover -s tests`.

## Limits to know about

- Paper fills assume you get every offer you see. Real orders compete with faster bots.
- It checks prices every few seconds. Competitive bots use the WebSocket feed.
- A real bot places two separate orders. If only one fills, you hold a one-sided bet.

## Guides

- [Build a Polymarket bot in Python, step by step](https://polymarket.college/blog/build-a-polymarket-bot-python)
- [Build a Polymarket bot in Rust](https://polymarket.college/blog/polymarket-bot-rust)
- [Polymarket fees explained](https://polymarket.college/blog/polymarket-fees-explained)
- [How to spot a scam Polymarket bot](https://polymarket.college/blog/spot-a-scam-polymarket-bot)
- Trading Kalshi too? See [kalshi-bot](https://github.com/casatricktech/kalshi-bot)

## Need a custom bot?

I build Polymarket and Kalshi bots that run on your server with your keys. [See my work and how it runs](https://polymarket.college/hire), or message me on [Telegram](https://t.me/casatrick).

Follow: [X](https://x.com/casatrick) · [Medium](https://casatrick.medium.com) · [dev.to](https://dev.to/casatrick) · [Substack](https://substack.com/@casatrick)

---

MIT license. Educational only, not financial advice. Not affiliated with Polymarket.
