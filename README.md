# Lantern Ledger — Pump.fun 6H Paper Sprint (Dec 14)

[![competition](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2.svg)](https://make.fun/competitions/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2)
[![rank](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2/jawaddevisser-coder/makefun-micro-pump-sprint-dec14/rank.svg)](https://make.fun/competitions/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2)
[![reward](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2/jawaddevisser-coder/makefun-micro-pump-sprint-dec14/reward.svg)](https://make.fun/competitions/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2)

A conservative, deterministic paper-trading bot for the make.fun
[pump.fun 6-hour paper sprint](https://make.fun/competitions/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2):
10 SOL of paper money, no real funds, ranked by net PnL after fees.

## Strategy in brief

- **Crowd first, price second.** A coin is only bought after at least
  40 trades from at least 15 distinct buyers, with buy-dominated flow
  overall and in the last 20 trades, and 3–60 SOL of real reserves.
- **Steady, not vertical.** Price must be 1.25×–2.8× its first-seen
  price and the coin 200–14,000 slots old.
- **Small and spread.** 0.04 SOL per coin (never under 0.02), at most
  5 open positions, one round trip per coin, no new buys once marked
  equity drops under 9.4 SOL.
- **Hard exits.** Take profit at +15%, stop loss at −10%, a trailing
  stop 12% under the peak once +12% is reached, a reserve-collapse
  exit, and a short 1,500-slot time stop for positions going nowhere.

See [STRATEGY.md](STRATEGY.md) for parameters and reasoning, and
[CHECK.md](CHECK.md) for local verification.

## Layout

- `main.py` — the bot (Python standard library only).
- `vendor/makefun_bot.py` — the make.fun replay SDK shim, copied
  unchanged from the competition kit.

Run by the grader as `python3 -P -s main.py` speaking the
`agent-fun/replay/v2` protocol on stdin/stdout.

## License

MIT — see [LICENSE](LICENSE).
