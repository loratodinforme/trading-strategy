"""Самодостаточный график: цена, средняя, покупки и продажи, капитал."""

from strategy import WINDOW, equity_curve, moving_average, signals, trades


def render(prices, window=WINDOW):
    series = signals(prices, window)
    averages = moving_average(prices, window)
    curve = equity_curve(prices, window)
    events = trades(series)
    hold = _hold_return(prices)
    return _html(prices, averages, series, curve, events, hold, window)


def _hold_return(prices):
    if len(prices) < 2 or prices[0] == 0:
        return 1.0
    return prices[-1] / prices[0]


def _html(prices, averages, series, curve, events, hold, window):
    width = 960
    price_top, price_height = 48, 320
    equity_top, equity_height = 420, 150
    height = 610
    left, right = 56, 20

    known_avg = [value for value in averages if value is not None]
    price_lo = min(prices + known_avg)
    price_hi = max(prices + known_avg)
    eq_lo = min(curve + [hold, 1.0])
    eq_hi = max(curve + [hold, 1.0])

    def x_at(i):
        if len(prices) == 1:
            return left
        return left + (width - left - right) * i / (len(prices) - 1)

    def y_at(value, lo, hi, top, plot_height):
        span = hi - lo or 1
        pad = span * 0.08
        lo -= pad
        hi += pad
        return top + plot_height - (value - lo) / (hi - lo) * plot_height

    price_pts = " ".join(
        f"{x_at(i):.1f},{y_at(p, price_lo, price_hi, price_top, price_height):.1f}"
        for i, p in enumerate(prices)
    )
    avg_pts = " ".join(
        f"{x_at(i):.1f},{y_at(a, price_lo, price_hi, price_top, price_height):.1f}"
        for i, a in enumerate(averages)
        if a is not None
    )
    eq_pts = " ".join(
        f"{x_at(i):.1f},{y_at(v, eq_lo, eq_hi, equity_top, equity_height):.1f}"
        for i, v in enumerate(curve)
    )

    bands = []
    start = None
    for i, signal in enumerate(series + [0]):
        if signal == 1 and start is None:
            start = i
        elif signal != 1 and start is not None:
            x0 = x_at(start)
            x1 = x_at(min(i, len(prices) - 1))
            bands.append(
                f'<rect x="{x0:.1f}" y="{price_top}" width="{max(x1 - x0, 1):.1f}" '
                f'height="{price_height}" fill="#16a34a" opacity="0.12"/>'
            )
            start = None

    markers = []
    for kind, i in events:
        x = x_at(i)
        y = y_at(prices[i], price_lo, price_hi, price_top, price_height)
        if kind == "buy":
            markers.append(
                f'<polygon points="{x:.1f},{y - 14:.1f} {x - 7:.1f},{y - 2:.1f} '
                f'{x + 7:.1f},{y - 2:.1f}" fill="#15803d"/>'
            )
        else:
            markers.append(
                f'<polygon points="{x:.1f},{y + 14:.1f} {x - 7:.1f},{y + 2:.1f} '
                f'{x + 7:.1f},{y + 2:.1f}" fill="#b91c1c"/>'
            )

    buys = sum(1 for kind, _ in events if kind == "buy")
    sells = sum(1 for kind, _ in events if kind == "sell")
    grid = _grid(width, left, right, price_top, price_height, equity_top, equity_height)

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <title>Цена и средняя</title>
  <style>
    body {{ margin: 0; font-family: system-ui, sans-serif; background: #f7f7f5; color: #1c1917; }}
    main {{ max-width: 1000px; margin: 0 auto; padding: 28px 20px 48px; }}
    h1 {{ font-size: 22px; font-weight: 600; margin: 0 0 8px; }}
    p {{ margin: 0 0 16px; line-height: 1.45; }}
    .legend {{ display: flex; flex-wrap: wrap; gap: 16px; margin: 0 0 12px; font-size: 14px; }}
    .swatch {{ display: inline-block; width: 14px; height: 3px; margin-right: 6px; vertical-align: middle; }}
    svg {{ width: 100%; height: auto; background: #fff; border: 1px solid #e7e5e4; }}
    dl {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin: 16px 0 0; }}
    dt {{ font-size: 13px; color: #57534e; }}
    dd {{ margin: 2px 0 0; font-size: 20px; font-weight: 600; }}
  </style>
</head>
<body>
<main>
  <h1>Цена выше средней — держим, ниже — в кэше</h1>
  <p>Скользящая средняя за {window} дней. Треугольник вверх — покупка на этом закрытии, вниз — продажа. Зелёная полоса — дни, когда стратегия в позиции.</p>
  <div class="legend">
    <span><i class="swatch" style="background:#1c1917"></i>Цена</span>
    <span><i class="swatch" style="background:#2563eb"></i>Средняя {window} дней</span>
    <span><i class="swatch" style="background:#7c3aed"></i>Капитал стратегии</span>
  </div>
  <svg viewBox="0 0 {width} {height}" role="img" aria-label="Цена, скользящая средняя и капитал стратегии">
    {grid}
    <text x="{left}" y="28" font-size="13" fill="#57534e">Цена</text>
    {''.join(bands)}
    <polyline fill="none" stroke="#2563eb" stroke-width="2" points="{avg_pts}"/>
    <polyline fill="none" stroke="#1c1917" stroke-width="2" points="{price_pts}"/>
    {''.join(markers)}
    <text x="{left}" y="{equity_top - 12}" font-size="13" fill="#57534e">Капитал, старт = 1</text>
    <polyline fill="none" stroke="#7c3aed" stroke-width="2" points="{eq_pts}"/>
  </svg>
  <dl>
    <div><dt>Покупок</dt><dd>{buys}</dd></div>
    <div><dt>Продаж</dt><dd>{sells}</dd></div>
    <div><dt>Капитал стратегии</dt><dd>{curve[-1]:.3f}</dd></div>
    <div><dt>Если просто держать</dt><dd>{hold:.3f}</dd></div>
  </dl>
</main>
</body>
</html>
"""


def _grid(width, left, right, price_top, price_height, equity_top, equity_height):
    lines = []
    for step in range(5):
        y = price_top + price_height * step / 4
        lines.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{width - right}" y2="{y:.1f}" stroke="#e7e5e4"/>'
        )
    for step in range(3):
        y = equity_top + equity_height * step / 2
        lines.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{width - right}" y2="{y:.1f}" stroke="#e7e5e4"/>'
        )
    return "".join(lines)
