import unittest

from strategy import demo_prices, equity_curve, moving_average, signals, trades


class MovingAverageTest(unittest.TestCase):
    def test_known_window(self):
        self.assertEqual(
            moving_average([1, 2, 3, 4, 5], 3),
            [None, None, 2, 3, 4],
        )

    def test_window_must_be_positive(self):
        with self.assertRaises(ValueError):
            moving_average([1, 2], 0)


class SignalTest(unittest.TestCase):
    def test_long_only_strictly_above_average(self):
        prices = [1, 1, 1, 1, 1, 2]
        self.assertEqual(signals(prices, 5), [None, None, None, None, 0, 1])

    def test_flat_when_price_is_not_above_average(self):
        prices = [5, 5, 5, 5, 5, 3]
        self.assertEqual(signals(prices, 5)[-1], 0)

    def test_trades_mark_entry_and_exit(self):
        series = [None, 0, 1, 1, 0, 1]
        self.assertEqual(trades(series), [("buy", 2), ("sell", 4), ("buy", 5)])


class EquityTest(unittest.TestCase):
    def test_cash_does_not_follow_the_price(self):
        prices = [10, 10, 10, 10, 10, 12]
        self.assertEqual(equity_curve(prices, 5), [1.0] * 6)

    def test_long_position_earns_the_next_move(self):
        prices = [10, 10, 10, 10, 10, 12, 18]
        curve = equity_curve(prices, 5)
        self.assertAlmostEqual(curve[-1], 1.5)

    def test_demo_series_has_both_sides_of_the_trade(self):
        events = trades(signals(demo_prices()))
        kinds = {kind for kind, _ in events}
        self.assertIn("buy", kinds)
        self.assertIn("sell", kinds)


if __name__ == "__main__":
    unittest.main()
