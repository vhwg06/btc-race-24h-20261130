# btc-race-24h-20261130

[![make.fun · btc-race-24h-20261130-0200](https://make.fun/badge/btc-race-24h-20261130-0200.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![rank](https://make.fun/badge/btc-race-24h-20261130-0200/vhwg06/btc-race-24h-20261130/rank.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![reward](https://make.fun/badge/btc-race-24h-20261130-0200/vhwg06/btc-race-24h-20261130/reward.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)

Entry for make.fun bounty `btc-race-24h-20261130-0200`: a trading bot for
Coinbase Wrapped BTC (cbBTC) vs USDC on 1-minute bars, $1,000 paper money,
long only, no leverage. See the bounty: https://make.fun/bounty/btc-race-24h-20261130-0200

## Run it

```sh
python3 -P -s main.py
```

## Strategy

A Donchian channel breakout with pyramiding (`main.py`, Python 3.13,
standard library only):

1. **Channel:** on every close, take the previous 90 closes (excluding the
   current bar). Their maximum is the channel high, their minimum the
   channel low.
2. **Breakout entry:** when the close makes a new 90-bar high, buy a $150
   tranche. A rising trend prints successive new highs, so the bot pyramids
   into strength one tranche at a time, up to the full $1,000 of cash. It
   never buys on a flat or falling market.
3. **Breakdown exit:** when the close falls below the 90-bar low, sell the
   whole position. A broken channel means the trend that justified the
   entries is gone.
4. **Crash guard:** if the position's value falls 250 bps below its cost
   basis, sell half the position. This never fired on the dev window; it
   only caps the damage if the race window drops hard.
5. **Costs:** a $150 tranche costs ~13 bps round-trip (4 bps fee + 2 bps
   slippage + ~1.6 bps pool impact at ~$650k depth), so a breakout entry
   only pays when the move that follows it is larger than that.

This is structurally different from a grid: it holds nothing until the
market proves an uptrend with a new high, sizes in as the trend extends,
and exits whole on a breakdown instead of trading both sides of a
reference price.

## Local dev-window grade

Graded with the kit harness (`node cli/makefun.mjs grade-local --kit <kit>
--bot . --driver process --worktree`):

- **Net PnL: +$7.39** (dev gate needs > $0; at 2x fees still +$5.35)
- **Trades: 21** (race guardrail needs ≥ 1 per 24 h; the bot trades in
  every 6-hour block of the dev window)
- **Max drawdown: 0.88%** (guardrail ≤ 25%)

Robustness (official grades on the same dev window): lookback 120 /
$150 tranche → +$2.14, 20 trades; lookback 90 / $200 tranche → +$7.76,
19 trades; lookback 90 / $100 tranche → +$4.80, 27 trades. All four
settings clear the dev gate — a plateau, not a knife-edge. Out of sample,
the chosen setting also makes +$4.51 / 25 trades on the 4-hour race kit's
dev window.

## Files

- `main.py` — the bot (entrypoint, run as `python3 -P -s main.py`)
- `vendor/makefun_bars.py` — byte-identical copy of the kit's Python SDK shim
- `.makefun/owner.json` — claim file naming the payout wallet
