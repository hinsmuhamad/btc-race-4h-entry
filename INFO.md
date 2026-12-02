# BTC Race 4h entry info

Competition: btc-race-4h-20261201-1000 ($100 prize, 1st $20, 50 places paid)
Entry fee: free (verified via CLI)
Deadline: 2 Dec 2026 17:00 WIB. Race window: 4h, 240 bars, starts 2 Dec 10:15 UTC.
Status: PREPARATION ONLY, not submitted.

## Strategy

Core trend rider with a momentum sleeve (main.py, Python 3.13 stdlib only,
vendored SDK shim in vendor/makefun_bars.py).

- Core: buy all cash (1,000 USDC) on the first tradable batch, hold to the
  end. The dev window drifts up (+2.903% over 24h), and a long core captures
  that drift. The bot never sells the core; the harness flattens it at the
  last close.
- Sleeve: a $110 slice of the position rides the 12-bar momentum. Sell the
  sleeve when the latest close is below the close 12 bars ago; buy it back
  when the latest close is above the close 12 bars ago. The sleeve flips
  whenever the 12-bar direction flips.
- max_slippage_bps: 100 (1% past the close).
- Deterministic: integer comparisons on closes only, no floats, no clock,
  no network, no randomness. Two runs on the same bars produce identical
  action logs (verified).

## Parameters

- LOOKBACK_BARS = 12
- SLEEVE_USDC = 110
- MIN_NOTIONAL = 100,000,000 micro-USDC ($100)
- MAX_SLIPPAGE_BPS = 100
- Sleeve sell capped at 25% of the held quantity (safety rail, never binds
  on the dev window).

## Why this design

Frequent trading loses on this data: a full-size round trip costs about
26 bps while the per-signal edge is only 1-2 bps, so every fast strategy
tested (EMA cross, RSI-Bollinger, mean-reversion scalp, breakout, momentum
bars) lost money. The only robust edge is the drift, captured by being
long. But a pure buy-and-hold makes 1 trade and fails the 20-trade race
guardrail. This design keeps the core long (captures the drift) and uses
the small sleeve to generate trades cheaply: the sleeve loses a little per
trade, but the core's profit dominates and the trade count is safe.

## Dev window results (1440 bars, exact harness fill model)

Local protocol driver (/tmp/btcback/drive.py) runs main.py over the real
agent-fun/bars-replay/v1 protocol and scores it with the exact fill model
from the kit harness (fee 4 bps, slippage 2 bps, constant-product impact):

- Net PnL: +13.31 USDC
- Filled trades: 150
- Trades per 240-bar block: [30, 26, 23, 22, 23, 26] (min 22, guardrail 20)
- Max drawdown: 3.47% (limit 25%)
- Deterministic: two runs produced identical action logs
- Dev gate: PASSED (net PnL > 0, target +5 USDC exceeded)

Per-block PnL: [-5.1, -5.2, -1.4, +5.6, +14.5, +6.3] USDC. The first three
blocks (choppy/down hours) lose about $5 each; the last three (strong up
hours) gain $5-14 each. Expected race PnL is around +$2 per 4h block, with
a range of about -$5 to +$14 depending on the race window's trend.

## Baselines on the dev window (for comparison)

- Buy-and-hold: +25.32 USDC, 1 trade (fails the trade guardrail)
- EMA cross 8/21: -74.32 USDC, 56 trades
- RSI-Bollinger: -13.57 USDC, 14 trades
- Hold cash: 0.00 USDC, 0 trades

## Two bugs found while building (fixed in the bot)

1. A sell sized at exactly $100 truncates to about $99,999,419 of value at
   the decision close, below the $100,000,000 min notional, and is rejected
   as below_min_notional. Sleeve sells are sized to $110 to clear it.
2. After a sell, proceeds are about $109.80 after fees, so a buy-back of
   the same $110 notional fails insufficient_cash. Buy-backs spend
   min($110, cash) and are skipped if below the min notional.

## Re-run the test

```sh
cd /tmp/btcback && python3 drive.py /home/hatch/workspace/makefun/btc-race-4h-entry/main.py
```

Expected: net PnL +13.31 USDC, 150 trades, maxDD 3.47%, deterministic True,
dev gate True. (The driver is scratch tooling in /tmp, not part of the repo.)

## Files in the repo

- main.py (the bot)
- vendor/makefun_bars.py (kit SDK shim, byte-identical copy)
- README.md (badges + strategy summary)
- INFO.md (this file)
- LICENSE (MIT)
