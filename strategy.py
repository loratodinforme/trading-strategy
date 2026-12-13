"""Стратегия «цена и средняя».

Если цена закрытия строго выше своей скользящей средней — держим актив.
Иначе сидим в кэше. Решение дня t применяется к ходу цены со следующего дня.
"""

WINDOW = 5


def moving_average(prices, window):
    if window < 1:
        raise ValueError("window must be >= 1")
    averages = [None] * len(prices)
    total = 0.0
    for i, price in enumerate(prices):
        total += price
        if i >= window:
            total -= prices[i - window]
        if i >= window - 1:
            averages[i] = total / window
    return averages


def signals(prices, window=WINDOW):
    """1 — в позиции, 0 — в кэше, None — средней ещё нет."""
    averages = moving_average(prices, window)
    result = []
    for price, average in zip(prices, averages):
        if average is None:
            result.append(None)
        elif price > average:
            result.append(1)
        else:
            result.append(0)
    return result


def trades(series):
    """Моменты входа и выхода: ('buy', i) и ('sell', i)."""
    events = []
    holding = False
    for i, signal in enumerate(series):
        if signal == 1 and not holding:
            holding = True
            events.append(("buy", i))
        elif signal != 1 and holding:
            holding = False
            events.append(("sell", i))
    return events


def equity_curve(prices, window=WINDOW):
    """Кривая капитала, старт = 1. Позиция вчерашнего сигнала."""
    series = signals(prices, window)
    equity = [1.0]
    for t in range(1, len(prices)):
        position = series[t - 1]
        if position == 1 and prices[t - 1] != 0:
            change = prices[t] / prices[t - 1] - 1
        else:
            change = 0.0
        equity.append(equity[-1] * (1 + change))
    return equity


def demo_prices(n=72):
    """Волна с лёгким ростом: пересечения со средней хорошо видны."""
    import math

    prices = []
    for i in range(n):
        value = 100 + 0.35 * i + 14 * math.sin(2 * math.pi * i / 16)
        prices.append(round(value, 2))
    return prices
