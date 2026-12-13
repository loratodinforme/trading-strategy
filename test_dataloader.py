import unittest
from datetime import datetime, timezone

from dataloader import DataError, build_url, parse_chart


class ParseChartTest(unittest.TestCase):
    def test_reads_ohlcv_and_skips_empty_bar(self):
        payload = {
            "chart": {
                "result": [
                    {
                        "meta": {"symbol": "AAPL", "currency": "USD", "exchangeName": "NMS"},
                        "timestamp": [1704067200, 1704153600],
                        "indicators": {
                            "quote": [
                                {
                                    "open": [10.0, None],
                                    "high": [12.0, 9.0],
                                    "low": [9.0, 8.0],
                                    "close": [11.0, 8.5],
                                    "volume": [100, None],
                                }
                            ]
                        },
                    }
                ],
                "error": None,
            }
        }
        bars, meta = parse_chart(payload)
        self.assertEqual(meta["symbol"], "AAPL")
        self.assertEqual(len(bars), 1)
        self.assertEqual(bars[0].time, datetime.fromtimestamp(1704067200, timezone.utc))
        self.assertEqual((bars[0].open, bars[0].high, bars[0].low, bars[0].close), (10.0, 12.0, 9.0, 11.0))
        self.assertEqual(bars[0].volume, 100.0)

    def test_missing_volume_becomes_zero(self):
        payload = {
            "chart": {
                "result": [
                    {
                        "timestamp": [1704067200],
                        "indicators": {
                            "quote": [
                                {
                                    "open": [1],
                                    "high": [2],
                                    "low": [0.5],
                                    "close": [1.5],
                                    "volume": [None],
                                }
                            ]
                        },
                    }
                ]
            }
        }
        bars, _meta = parse_chart(payload)
        self.assertEqual(bars[0].volume, 0.0)

    def test_api_error_is_raised(self):
        payload = {
            "chart": {
                "result": None,
                "error": {"code": "Not Found", "description": "No data found, symbol may be delisted"},
            }
        }
        with self.assertRaises(DataError) as caught:
            parse_chart(payload)
        self.assertIn("No data found", str(caught.exception))


class BuildUrlTest(unittest.TestCase):
    def test_default_range_is_one_year(self):
        url = build_url("btc-usd")
        self.assertIn("/BTC-USD?", url.upper())
        self.assertIn("range=1y", url)
        self.assertIn("interval=1d", url)

    def test_symbol_is_escaped_and_end_date_is_inclusive(self):
        url = build_url("^GSPC", "1d", start="2024-01-01", end="2024-01-02")
        self.assertIn("/%5EGSPC?", url)
        self.assertIn("period1=1704067200", url)
        self.assertIn("period2=1704240000", url)

    def test_empty_symbol_and_bad_interval(self):
        with self.assertRaises(ValueError):
            build_url("  ")
        with self.assertRaises(ValueError):
            build_url("AAPL", interval="2d")


if __name__ == "__main__":
    unittest.main()
