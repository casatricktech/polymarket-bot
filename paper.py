"""Paper account: records the trades the bot would have made. No real money and no orders."""
import json
import time
from decimal import Decimal as D


class PaperAccount:
    def __init__(self, cash, log_file, cooldown=900):
        self.cash, self.log_file, self.cooldown = D(cash), log_file, cooldown
        self.trades, self.profit, self.last = 0, D(0), {}

    def buy(self, market, quote, min_sets=D(0)):
        """Buy quote.sets complete sets on paper. Each set pays $1, so the profit is known at once."""
        # The same offer can sit in the book for many scans. Count it once per cooldown.
        if time.time() - self.last.get(market, 0) < self.cooldown:
            return False
        cost = quote.cost * quote.sets
        if quote.sets < min_sets or cost > self.cash:
            return False
        profit = quote.edge * quote.sets
        self.last[market] = time.time()
        self.trades, self.profit, self.cash = self.trades + 1, self.profit + profit, self.cash - cost
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps({"time": int(time.time()), "market": market, "sets": str(quote.sets),
                                "cost_per_set": f"{quote.cost:.4f}", "profit": f"{profit:.4f}"}) + "\n")
        return True
