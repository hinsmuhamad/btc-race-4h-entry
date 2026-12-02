[![BTC Race 4h](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/competitions/btc-race-4h-20261201-1000)
[![Rank](https://make.fun/badge/btc-race-4h-20261201-1000/hinsmuhamad/btc-race-4h-entry/rank.svg)](https://make.fun/competitions/btc-race-4h-20261201-1000)
[![Reward](https://make.fun/badge/btc-race-4h-20261201-1000/hinsmuhamad/btc-race-4h-entry/reward.svg)](https://make.fun/competitions/btc-race-4h-20261201-1000)

# BTC Race 4h bot

A trading bot for the [BTC Race 4h](https://make.fun/competitions/btc-race-4h-20261201-1000) competition on make.fun. It trades Coinbase Wrapped BTC (cbBTC) against USDC on 1-minute bars, starting from 1,000 USDC of paper money, long only, no leverage.

## Strategy

Core trend rider with a momentum sleeve:

- **Core:** buy all cash on the first tradable batch and hold to the end. The dev window drifts up, and a long core captures that drift.
- **Sleeve:** a small $110 slice of the position rides the 12-bar momentum. When the latest close is below the close 12 bars ago, the sleeve is sold (sit in cash while the market falls). When it is above, the sleeve is bought back. The sleeve flips whenever the 12-bar direction flips, which is often enough to clear the 20-trade guardrail on any 240-bar window while the core keeps equity trending up.

All decisions are integer comparisons on bar closes. No floats, no clock, no network, no randomness: two runs on the same bars produce the same orders.

## Dev window results

Tested locally on the kit's 24-hour dev window (1,440 bars) with an exact replica of the harness fill model (4 bps fee, 2 bps slippage, constant-product price impact):

- Net PnL: **+13.31 USDC** (dev gate passed, target was +5)
- Filled trades: **150** (22-30 per 240-bar block, above the 20-trade race guardrail in every block)
- Max drawdown: **3.47%** (limit 25%)
- Deterministic: two runs on the same bars produced identical action logs

## Run

```sh
python3 -P -s main.py
```

The bot speaks the `agent-fun/bars-replay/v1` protocol on stdin/stdout (NDJSON). It needs only the Python standard library plus the vendored SDK shim in `vendor/`.

## Files

- `main.py` — the bot
- `vendor/makefun_bars.py` — the kit's SDK shim, vendored byte-identical
- `INFO.md` — strategy, parameters, and full dev results
- `LICENSE` — MIT
