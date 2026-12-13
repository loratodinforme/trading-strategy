"""Загрузка OHLCV по тикеру с Yahoo Finance.

Тикер — как на Yahoo: AAPL, BTC-USD, SBER.ME, EURUSD=X.
Ключ не нужен. Свечи приходят одним ответом; у минутных интервалов
Yahoo отдаёт только короткую недавнюю историю.
"""

import csv
import json
import os
import ssl
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

INTERVALS = (
    "1m",
    "2m",
    "5m",
    "15m",
    "30m",
    "60m",
    "90m",
    "1h",
    "1d",
    "5d",
    "1wk",
    "1mo",
    "3mo",
)
_ENDPOINT = "https://query1.finance.yahoo.com/v8/finance/chart/"


class DataError(Exception):
    """Источник не отдал котировки по этому запросу."""


@dataclass(frozen=True)
class Bar:
    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class OHLCV:
    symbol: str
    interval: str
    currency: str | None
    exchange: str | None
    bars: tuple[Bar, ...]


def download_ohlcv(symbol, interval="1d", start=None, end=None):
    """Скачать свечи. start/end — дата YYYY-MM-DD или datetime. Дата включена целиком."""
    symbol = _symbol(symbol)
    interval = _interval(interval)
    url = build_url(symbol, interval, start, end)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=30, context=_ssl_context()) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        raise DataError(f"HTTP {exc.code} для {symbol}") from exc
    except urllib.error.URLError as exc:
        raise DataError(f"нет ответа для {symbol}: {exc.reason}") from exc
    bars, meta = parse_chart(payload)
    return OHLCV(
        symbol=meta.get("symbol") or symbol,
        interval=interval,
        currency=meta.get("currency"),
        exchange=meta.get("exchangeName"),
        bars=bars,
    )


def build_url(symbol, interval="1d", start=None, end=None):
    symbol = _symbol(symbol)
    interval = _interval(interval)
    params = {"interval": interval, "includeAdjustedClose": "false"}
    if start is None and end is None:
        params["range"] = "1y"
    else:
        period1, period2 = _period(start, end)
        params["period1"] = str(period1)
        params["period2"] = str(period2)
    query = urllib.parse.urlencode(params)
    return _ENDPOINT + urllib.parse.quote(symbol, safe="") + "?" + query


def parse_chart(payload):
    chart = payload.get("chart") or {}
    error = chart.get("error")
    if error:
        message = error.get("description") or error.get("code") or "неизвестная ошибка"
        raise DataError(message)
    results = chart.get("result") or []
    if not results:
        raise DataError("пустой ответ")
    result = results[0]
    timestamps = result.get("timestamp") or []
    quotes = ((result.get("indicators") or {}).get("quote") or [{}])[0]
    opens = quotes.get("open") or []
    highs = quotes.get("high") or []
    lows = quotes.get("low") or []
    closes = quotes.get("close") or []
    volumes = quotes.get("volume") or []
    bars = []
    for i, stamp in enumerate(timestamps):
        values = (
            _at(opens, i),
            _at(highs, i),
            _at(lows, i),
            _at(closes, i),
        )
        if any(value is None for value in values):
            continue
        volume = _at(volumes, i)
        bars.append(
            Bar(
                time=datetime.fromtimestamp(stamp, timezone.utc),
                open=float(values[0]),
                high=float(values[1]),
                low=float(values[2]),
                close=float(values[3]),
                volume=0.0 if volume is None else float(volume),
            )
        )
    return tuple(bars), result.get("meta") or {}


def write_csv(series, path):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["time", "open", "high", "low", "close", "volume"])
        for bar in series.bars:
            writer.writerow(
                [
                    bar.time.isoformat(),
                    bar.open,
                    bar.high,
                    bar.low,
                    bar.close,
                    int(bar.volume) if bar.volume.is_integer() else bar.volume,
                ]
            )


def _symbol(symbol):
    text = str(symbol).strip()
    if not text:
        raise ValueError("нужен тикер")
    return text


def _interval(interval):
    if interval not in INTERVALS:
        raise ValueError(f"интервал {interval!r} не поддерживается")
    return interval


def _period(start, end):
    now = datetime.now(timezone.utc)
    if end is None:
        period2 = int(now.timestamp())
    else:
        period2 = _bound(end, inclusive_date=True)
    if start is None:
        period1 = period2 - 365 * 24 * 60 * 60
    else:
        period1 = _bound(start, inclusive_date=False)
    if period1 >= period2:
        raise ValueError("start должен быть раньше end")
    return period1, period2


def _bound(value, inclusive_date):
    if isinstance(value, datetime):
        moment = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return int(moment.timestamp())
    text = str(value).strip()
    if "T" in text:
        moment = datetime.fromisoformat(text)
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        return int(moment.timestamp())
    day = datetime.strptime(text, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    if inclusive_date:
        day += timedelta(days=1)
    return int(day.timestamp())


def _at(values, index):
    if index >= len(values):
        return None
    return values[index]


def _ssl_context():
    context = ssl.create_default_context()
    candidates = []
    if os.environ.get("SSL_CERT_FILE"):
        candidates.append(os.environ["SSL_CERT_FILE"])
    candidates.append("/etc/ssl/cert.pem")
    for path in candidates:
        if path and os.path.isfile(path):
            context.load_verify_locations(path)
            break
    return context


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Скачать OHLCV по тикеру Yahoo Finance")
    parser.add_argument("symbol", help="тикер, например AAPL, BTC-USD, SBER.ME")
    parser.add_argument("--interval", default="1d", choices=INTERVALS)
    parser.add_argument("--start", help="начало, YYYY-MM-DD")
    parser.add_argument("--end", help="конец, YYYY-MM-DD, день включён")
    parser.add_argument("--out", help="куда писать CSV; по умолчанию <тикер>.csv")
    args = parser.parse_args()

    series = download_ohlcv(args.symbol, args.interval, args.start, args.end)
    path = args.out or f"{series.symbol.replace('/', '_')}.csv"
    write_csv(series, path)
    if series.bars:
        first = series.bars[0].time.date().isoformat()
        last = series.bars[-1].time.date().isoformat()
        span = f"{first} .. {last}"
    else:
        span = "пусто"
    place = " ".join(part for part in (series.exchange, series.currency) if part)
    print(f"{series.symbol} {series.interval} {place}: {len(series.bars)} свечей, {span}")
    print(path)


if __name__ == "__main__":
    main()
