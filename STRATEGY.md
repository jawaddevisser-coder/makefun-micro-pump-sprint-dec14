# Strategy — Lantern Ledger

## Scoring context

- 10 SOL paper capital, 6-hour final window of pump.fun bonding-curve
  events, ranked by net PnL after fees (95 bps protocol + 30 bps
  creator per side, plus 0.000105 SOL tx fee per order).
- Guardrails: round trips of at least 0.01 SOL on at least 20 distinct
  coins, maximum drawdown 50%; only net PnL above 0 (beating holding
  cash) is prize-eligible.
- Caps: at most 5 open positions, each buy at most 1% of the coin's
  real quote reserves, at most 16 orders per batch, 2-slot latency.

A round trip therefore costs roughly 2.5% in percentage fees plus the
tx fees, so entries need a real edge, not just activity; and with
only 5 slots, each position must be recycled to reach 20+ coins.

## Entry filters (all must hold)

| Filter | Value | Why |
|---|---|---|
| Age | 200–14,000 slots | skip the first ~80 s of chaos and stale coins |
| Real reserves | 3–60 SOL | 1% cap allows a ≥0.03 SOL stake; avoid near-complete curves |
| Trades / distinct buyers | ≥40 / ≥15 | a crowd, not one wallet wash-trading |
| Buy share | ≥60% overall, ≥65% of last 20 | sustained demand, still alive now |
| Net flow | buy volume > sell volume | money is entering, not leaving |
| Price multiple | 1.25×–2.8× first-seen | confirmed rise without chasing a vertical top |
| Equity floor | no new buys under 9.4 SOL marked equity | protect the beat-cash bar after a bad run |

## Sizing

- 0.04 SOL per coin, capped by the 1%-of-reserve rule, never below
  0.02 SOL (twice the 0.01 guardrail minimum).
- One round trip per coin; no averaging down, no re-entry.
- Slippage tolerance 800 bps on buys (2-slot latency on a moving
  curve), 1,200 bps on sells so exits actually fill.

## Exits (whole position, first rule that fires)

- Take profit: marked value ≥ 1.15× cost.
- Stop loss: marked value ≤ 0.90× cost.
- Trailing stop: once ≥1.12× was seen, exit 12% below the peak ratio.
- Reserve collapse: real reserves under 55% of their entry level.
- Time stop: held ≥1,500 slots and still under 1.08×, so
  the slot recycles into a fresher coin and the 20-coin guardrail is
  reachable inside 6 hours.

## Determinism

No clock, environment, or randomness. Buys follow batch event order;
exits scan mints in sorted order. The two graded executions therefore
produce byte-identical action logs.
