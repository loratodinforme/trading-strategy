"""Прогон стратегии на демонстрационных ценах и запись графика."""

from pathlib import Path

from chart import render
from strategy import WINDOW, demo_prices, equity_curve, signals, trades


def main():
    prices = demo_prices()
    series = signals(prices, WINDOW)
    events = trades(series)
    curve = equity_curve(prices, WINDOW)
    out = Path(__file__).with_name("chart.html")
    out.write_text(render(prices, WINDOW), encoding="utf-8")

    print(f"Дней: {len(prices)}")
    print(f"Сделок: {len(events)}")
    for kind, i in events:
        action = "покупка" if kind == "buy" else "продажа"
        print(f"  день {i:>2}: {action} по {prices[i]:.2f}")
    print(f"Капитал: {curve[-1]:.3f}")
    print(f"График: {out}")


if __name__ == "__main__":
    main()
