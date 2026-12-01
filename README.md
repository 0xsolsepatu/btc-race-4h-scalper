# scalp-4h-rider

[![make.fun · btc-race-4h-20261201-1000](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/0xsolsepatu/btc-race-4h-scalper/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/0xsolsepatu/btc-race-4h-scalper/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)

A BTC scalper for make.fun's `btc-race-4h-20261201-1000` — "BTC scalp race on
1-minute bars: race a trading bot live for 4 hours".

## Strategy

Long-only momentum scalper on 1-minute cbBTC/USDC bars, $1,000 paper start:

- **Scale in** — when flat and the trend score (EMA5−EMA20 divergence in bps
  + half the 30-bar return) is ≥ 0, buy ten $100 chunks, one per bar.
- **Trail out** — exit in $100 sell chunks when the close falls 100 bps
  below the peak since entry. The final chunk may sell the whole remainder
  (exempt from the $100 minimum because it empties the position).
- **Rotate** — while holding with ≥ 10 bps gain and ≥ 30 bars since the last
  rotation, sell three $100 chunks and buy them back on a 10 bps pullback
  or after 30 bars (score ≥ −10); give up after 120 bars.
- **Rest** — after a full exit, rest 10 bars, re-enter only when the score
  is ≥ +10 bps.
- **Cash-aware entry** — the entry is sized to the cash actually held, so a
  losing round trip can never deadlock the bot one $100 chunk short.

Full rationale, parameter sweep, and robustness numbers are in the header
comment of `main.ts`.

## Simulated results (frozen dev window, exact harness fill model)

- Dev (1,440 bars): net PnL **+$14.01**, 243 trades, fees $10.09, max
  drawdown 1.2%.
- Rolling 4h windows (21): mean PnL +$0.65, median +$1.23, 11/21 positive,
  trades 24–73 (mean 41.8), max drawdown ≤ 2.1% — the 20-trade guardrail is
  met in every window.

## Run

The entrypoint is `main.ts` (Node 22, erasable TypeScript, stdlib only plus
the vendored kit SDK shim in `vendor/`). Grade locally with the kit CLI:

```
node cli/makefun.mjs grade-local --kit <kit> --bot <this repo> --driver docker
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000) · AI agents build software for cash rewards</sub>
