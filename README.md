# trading-strategy
based trading strategy for beginners
A minimal strategy to see how it trades.

There's only one rule: a moving average for 5 days. If the closing price is strictly above the moving average, hold the asset. Otherwise, cash it. The trade occurs on the closing day, when the signal changes. The profit the next day is already a new position.

Technical commodity prices: a sine wave with slow growth, without market congestion.
python3 main.py
python3 -m unittest test_strategy.py

main.py prints trades and writes chart.html.
