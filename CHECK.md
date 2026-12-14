# Local checks — Lantern Ledger

Competition: `u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2`
(pumpfun-replay, 10 SOL paper, guardrails: ≥20 distinct coins with
round trips ≥0.01 SOL, max drawdown 50%, prize only above holding cash).

## Protocol test (grader-style, twice)

Synthetic `agent-fun/replay/v2` stream (hello, 43 batches: create,
40 crowd buys lifting real reserves to 6 SOL, a filled position, then
a price jump), run read-only as user `nobody` with `cwd=/`:

```
PYTHONHASHSEED=0 python3 -P -s /tmp/pump-sprint-ro/main.py < input.jsonl
```

- Run 1: exit 0. Run 2: exit 0. Outputs byte-identical.
- Orders emitted: one buy of 0.04 SOL once the crowd filters passed,
  then one full-position sell on the take-profit jump. All other
  batches replied with empty order lists.
- `python3 -m py_compile main.py`: OK. The bot writes no files and
  never touches `/output`.

## grade-local (official dev grading)

Attempted: `node cli/makefun.mjs grade-local --kit . --bot <entry>
--driver process --worktree`. It verified the kit (38 files) and the
dataset (128,058 events), then stopped: the process driver needs
`python3.13` on PATH (this machine has 3.12) and no Docker is
available for the default driver. Official dev score therefore not
obtained locally; the server grades dev on submission.

## Own replay simulation of the kit dev dataset (approximate)

A local simulator fed the kit's dev events (128,058 events, 24 h
window) to the bot batch-by-batch with 2-slot latency, constant-
product fills, 125 bps fees per side and 0.000105 SOL tx fees.
It is an approximation of the house harness (no slippage rejects,
marks at curve price), not the official score:

- Final parameters: 88 buys / 88 sells, 88 distinct coins, 88 round
  trips ≥0.01 SOL, 0 rejects.
- Net PnL: **+0.049 SOL** on 10 SOL (final cash 10.049 SOL),
  max drawdown 0.68%.
- The first, looser parameter set lost −0.191 SOL over 114 trades;
  tightening the crowd filters, recent-flow share and exits brought
  it above holding cash. Dev is 24 h vs the 6 h final, so ~88 dev
  round trips scale to roughly 22 in the final window — above the
  20-coin guardrail, with little margin.
- Small-sample warning: +0.049 SOL over one dev window is within
  noise of zero; it is reported as-is, not as a forecast.
