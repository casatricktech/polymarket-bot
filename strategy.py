"""Complete-set strategy: buy one share of every outcome for less than the $1 that exactly one of them pays."""
from dataclasses import dataclass
from decimal import Decimal as D


@dataclass
class Quote:
    sets: D      # complete sets you could buy
    price: D     # average price of one set, before fees
    fees: D      # average taker fees for one set

    @property
    def cost(self):
        return self.price + self.fees

    @property
    def edge(self):
        """Profit per set after fees. Usually negative."""
        return 1 - self.cost


def taker_fee(rate, price):
    """Fee per share. Highest at 50c, close to zero near 0c and $1."""
    return rate * price * (1 - price)


def top_of_book(legs, rate):
    """Price one set at the best ask of every leg. None if a leg has nothing for sale."""
    if not legs or any(not asks for asks in legs):
        return None
    best = [min(asks) for asks in legs]
    return Quote(min(size for _, size in best), sum(p for p, _ in best), sum(taker_fee(rate, p) for p, _ in best))


def fill(legs, rate, min_edge, max_sets):
    """Walk all the books together and stop when the next set earns less than min_edge.

    legs: one list of (price, size) asks per outcome. Returns a Quote, or None when there is no trade.
    """
    books = [sorted(asks) for asks in legs]
    if not books:
        return None
    level = [0] * len(books)
    left = [asks[0][1] if asks else D(0) for asks in books]
    sets = price = fees = D(0)
    while sets < max_sets and all(i < len(b) for i, b in zip(level, books)):
        prices = [b[i][0] for i, b in zip(level, books)]
        set_price, set_fees = sum(prices), sum(taker_fee(rate, p) for p in prices)
        if 1 - set_price - set_fees < min_edge:
            break
        take = min(*left, max_sets - sets)
        sets, price, fees = sets + take, price + take * set_price, fees + take * set_fees
        for k, book in enumerate(books):
            left[k] -= take
            if left[k] == 0:
                level[k] += 1
                left[k] = book[level[k]][1] if level[k] < len(book) else D(0)
    return Quote(sets, price / sets, fees / sets) if sets else None
