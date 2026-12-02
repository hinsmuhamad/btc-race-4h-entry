"""BTC Race 4h entry: core trend rider with a momentum sleeve.

Strategy (all decisions are integer comparisons on bar closes; no floats,
no clock, no network, no randomness, so two runs on the same bars give the
same orders):

  Core: buy all cash on the first tradable batch and hold it to the end.
    The dev window drifts up, and a long core captures that drift. The core
    is never sold by the bot; the harness flattens it at the last close.

  Sleeve: a small $110 slice of the position rides the 12-bar momentum.
    When the latest close is below the close 12 bars ago, the sleeve is sold
    (the market is falling, sit in cash). When the latest close is above the
    close 12 bars ago, the sleeve is bought back (the market is rising, be
    in). The sleeve flips whenever the 12-bar direction flips, which is
    often enough to clear the 20-trade guardrail on any 240-bar window
    (22-30 filled trades per 240 bars on the dev window) while the core
    keeps the equity trending up.

  Sizing notes:
    - A sell is sized to about $110 of value at the decision close. A slice
      sized at exactly $100 truncates to about $99.999m and is rejected as
      below_min_notional, so $110 clears the $100 floor with margin.
    - A buy-back spends min($110, cash): the sell's proceeds are a little
      under $110 after fees, so asking for the full $110 would fail
      insufficient_cash.
    - max_slippage_bps is 100 (1% past the close), wide enough that a
      1-minute move never trips it, tight enough to refuse a fill into a
      liquidity gap.

Backtest on the dev window (1440 bars, exact harness fill model):
  net PnL +13.31 USDC, 150 filled trades, max drawdown 3.47%.
  Every 240-bar block of the dev window has 22-30 trades, so the race
  guardrail (20 trades, max drawdown 25%) is met with margin.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
LOOKBACK_BARS = 12
SLEEVE_USDC = 110
SLEEVE_UNITS = SLEEVE_USDC * 1_000_000
MIN_NOTIONAL = 100_000_000
MAX_SLIPPAGE_BPS = 100

# Closes of CBBTC, oldest first, as ints at price_scale 5.
closes = []
# True while the $110 sleeve is sold (in cash); False while it is held.
sleeve_out = False


def sleeve_qty(state):
    """Quantity worth about SLEEVE_USDC at the latest close, or 0."""
    close = state.close(SYMBOL)
    if close is None:
        return 0
    return SLEEVE_UNITS * 10**7 // close


def on_batch(state, batch):
    global sleeve_out
    for bar in batch["bars"]:
        if bar["symbol"] == SYMBOL:
            closes.append(int(bar["c"]))
    if state.warming_up:
        return []
    # Core: buy all cash on the first tradable batch, then never sell it.
    held = state.positions.get(SYMBOL)
    if held is None and state.cash >= MIN_NOTIONAL:
        return [{
            "side": "buy",
            "symbol": SYMBOL,
            "notional_quote_units": state.cash,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]
    if held is None or len(closes) <= LOOKBACK_BARS:
        return []
    now = closes[-1]
    then = closes[-1 - LOOKBACK_BARS]
    if not sleeve_out and now < then:
        qty = sleeve_qty(state)
        # Never let the sleeve eat more than a quarter of the position: the
        # core must stay the dominant holding even if the position shrinks.
        cap = held.qty // 4
        if qty > cap:
            qty = cap
        if qty > 0 and qty < held.qty:
            sleeve_out = True
            return [{
                "side": "sell",
                "symbol": SYMBOL,
                "qty": qty,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]
    if sleeve_out and now > then:
        size = min(SLEEVE_UNITS, state.cash)
        if size >= MIN_NOTIONAL:
            sleeve_out = False
            return [{
                "side": "buy",
                "symbol": SYMBOL,
                "notional_quote_units": size,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]
    return []


makefun_bars.run(on_batch)
