import os
import sys
import tempfile
import unittest
from decimal import Decimal as D

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import api
from paper import PaperAccount
from strategy import Quote, fill, taker_fee, top_of_book

R = D("0.05")


def book(*levels):
    return [(D(p), D(s)) for p, s in levels]


class Strategy(unittest.TestCase):
    def test_fee(self):
        self.assertEqual(taker_fee(R, D("0.5")), D("0.0125"))
        self.assertEqual(taker_fee(R, D("0.1")), taker_fee(R, D("0.9")))

    def test_fees_remove_a_small_gap(self):
        legs = [book(("0.49", 50)), book(("0.49", 50))]       # 98c before fees
        self.assertIsNone(fill(legs, R, D("0.005"), D(100)))
        self.assertIsNotNone(fill(legs, D(0), D("0.005"), D(100)))

    def test_walks_the_book_and_stops(self):
        legs = [book(("0.60", 100), ("0.40", 10), ("0.42", 5)), book(("0.50", 12), ("0.51", 100))]
        q = fill(legs, D(0), D("0.05"), D(100))               # 10 at .90, 2 at .92, 3 at .93, then 1.11
        self.assertEqual(q.sets, D(15))
        self.assertEqual(q.price * q.sets, D("13.63"))

    def test_size_limit_and_empty_books(self):
        self.assertEqual(fill([book(("0.4", 50)), book(("0.4", 50))], R, D("0.01"), D(7)).sets, D(7))
        self.assertIsNone(fill([book(("0.4", 50)), []], R, D("0.01"), D(7)))
        self.assertIsNone(top_of_book([book(("0.4", 50)), []], R))
        self.assertIsNone(fill([], R, D("0.01"), D(7)))


class Paper(unittest.TestCase):
    def test_counts_an_offer_once_and_respects_cash(self):
        with tempfile.TemporaryDirectory() as d:
            a = PaperAccount(D(100), os.path.join(d, "log.jsonl"))
            q = Quote(D(10), D("0.95"), D("0.02"))
            self.assertTrue(a.buy("m", q))
            self.assertFalse(a.buy("m", q))
            self.assertEqual((a.trades, a.profit, a.cash), (1, D("0.30"), D("90.30")))
            self.assertFalse(a.buy("too big", Quote(D(1000), D("0.95"), D(0))))
            self.assertFalse(a.buy("too small", Quote(D(2), D("0.95"), D(0)), D(5)))


class Parse(unittest.TestCase):
    M = {"slug": "s", "question": "q", "clobTokenIds": '["1","2"]', "outcomes": '["Yes","No"]', "acceptingOrders": True,
         "feesEnabled": True, "feeSchedule": {"exponent": 1, "rate": 0.05}, "orderMinSize": 5}

    def test_parse(self):
        self.assertEqual(api.parse(self.M)["rate"], R)
        self.assertEqual(api.parse({**self.M, "feesEnabled": False})["rate"], 0)
        self.assertIsNone(api.parse({**self.M, "acceptingOrders": False}))
        self.assertIsNone(api.parse({**self.M, "feeSchedule": {"exponent": 2, "rate": 0.05}}))


if __name__ == "__main__":
    unittest.main()
