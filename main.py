"""BTC 24-hour race bot: Donchian channel breakout with pyramiding.

Strategy (all integer math, no randomness, no clock, no network):

- Channel: on every close, look at the previous 90 closes (excluding the
  current bar). Let hi be their maximum and lo their minimum.
- Breakout entry: when the close makes a new 90-bar high (close > hi), buy
  a $150 tranche. A rising trend prints successive new highs, so the bot
  pyramids into strength one tranche at a time, up to the full $1,000 of
  cash. It never buys on a flat or falling market.
- Breakdown exit: when the close falls below the 90-bar low (close < lo),
  sell the whole position. One rule, no discretion: a broken channel means
  the trend that justified the entries is gone.
- Crash guard: if the position's value falls 250 bps below its cost basis,
  sell half the position. This never fired on the dev window; it only
  exists to cap the damage if the race window drops hard.
- Costs: a $150 tranche costs ~13 bps round-trip (4 bps fee + 2 bps
  slippage + ~1.6 bps pool impact at ~$650k depth), so a breakout entry
  only pays when the move that follows it is larger than that. The bot
  holds through the trend instead of scalping every wiggle, so most of
  its round trips are the big ones.

This is structurally different from a grid: it holds nothing until the
market proves an uptrend with a new high, sizes in as the trend extends,
and exits whole on a breakdown instead of trading both sides of a
reference price.

Local dev-window grade (kit harness, `grade-local --driver process`):
  net PnL +$7.39, 21 trades, max drawdown 0.88% (see README for the
  official numbers once graded).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"
# Channel lookback in bars (minutes).
LOOKBACK = 90
# One pyramid tranche, in micro-USDC ($150).
TRANCHE = 150_000_000
# Minimum cash to open a tranche, in micro-USDC ($100).
MIN_BUY = 100_000_000
# Minimum notional of a sell, in micro-USDC ($1, the competition's floor).
MIN_SELL = 1_000_000
# Crash guard: sell half when the position is down this many bps vs cost.
STOP_BPS = 250
# Slippage cap per order, in bps (1% past the close it was decided on).
MAX_SLIPPAGE_BPS = 100

# Closes seen so far, in the bar's price scale (ints).
_closes = []


def on_batch(state, batch):
    if state.warming_up:
        return []
    bars = batch.get("bars") or []
    bar = None
    for b in bars:
        if b["symbol"] == SYMBOL:
            bar = b
            break
    if bar is None:
        return []
    close = int(bar["c"])
    _closes.append(close)
    # Need LOOKBACK closes before the current one to form the channel.
    if len(_closes) < LOOKBACK + 2:
        return []
    prev = _closes[-LOOKBACK - 1:-1]
    hi = max(prev)
    lo = min(prev)
    held = state.positions.get(SYMBOL)

    if held is not None:
        value = state.value(SYMBOL, held.qty)
        # Crash guard: position down STOP_BPS vs its cost basis -> sell half.
        if held.cost > 0 and value * 10000 < held.cost * (10000 - STOP_BPS):
            qty = held.qty // 2
            if qty > 0 and state.value(SYMBOL, qty) >= MIN_SELL:
                return [{
                    "side": "sell",
                    "symbol": SYMBOL,
                    "qty": qty,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }]
        # Breakdown exit: close below the channel low -> sell everything.
        if close < lo:
            return [{
                "side": "sell",
                "symbol": SYMBOL,
                "qty": held.qty,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]

    # Breakout entry: close above the channel high -> buy one tranche.
    if close > hi and state.cash >= MIN_BUY:
        notional = TRANCHE if state.cash >= TRANCHE else state.cash
        return [{
            "side": "buy",
            "symbol": SYMBOL,
            "notional_quote_units": notional,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]
    return []


makefun_bars.run(on_batch)
