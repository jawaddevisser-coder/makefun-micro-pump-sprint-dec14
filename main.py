"""Lantern Ledger: a conservative momentum paper bot for pump.fun replay.

Idea in one line: only buy coins that have already attracted a crowd
(many distinct buyers, buy-dominated flow, a few SOL of real reserves)
and are rising steadily rather than vertically, stake a small fixed
amount per coin, and leave on a hard take-profit, stop-loss, trailing
stop, reserve-collapse, or time stop. Capital is 10 SOL paper; the
guardrails ask for round trips of at least 0.01 SOL on at least 20
distinct coins with drawdown under 50%, and only a net PnL above
holding cash pays, so the bot trades often but small and cuts losers
before they can compound.

Deterministic: no clock, no environment, no randomness; every scan
follows batch event order or sorted mint order.
"""

import os
import sys
from collections import deque

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bot  # noqa: E402

SOL = makefun_bot.LAMPORTS_PER_SOL

# --- sizing -------------------------------------------------------------
STAKE_LAMPORTS = 40_000_000          # 0.04 SOL target stake per coin
MIN_STAKE_LAMPORTS = 20_000_000      # never below 0.02 (guardrail: 0.01)
BUY_SLIPPAGE_BPS = 800
SELL_SLIPPAGE_BPS = 1_200

# --- entry filters ------------------------------------------------------
MIN_REAL_RESERVE = 3 * SOL           # cap is 1% of real reserve -> >=0.03
MAX_REAL_RESERVE = 60 * SOL          # stay away from near-complete curves
MIN_AGE_SLOTS = 200                  # ~80 s after creation / first sight
MAX_AGE_SLOTS = 14_000               # ~1.5 h; older coins are stale here
MIN_TRADES = 40
MIN_BUYERS = 15                      # distinct buyer wallets seen
MIN_BUY_SHARE = 0.60                 # buys / all trades so far
MIN_RECENT_BUY_SHARE = 0.65          # over the last RECENT_WINDOW trades
RECENT_WINDOW = 20
MIN_PRICE_MULTIPLE = 1.25            # risen, but not vertical
MAX_PRICE_MULTIPLE = 2.8
EQUITY_FLOOR = 9_400_000_000         # stop opening below 9.4 SOL equity

# --- exit rules (value / cost ratios, before the sell fee) --------------
TAKE_PROFIT = 1.15
STOP_LOSS = 0.90
TRAIL_ARM = 1.12                     # trailing stop arms above +12%
TRAIL_GIVEBACK = 0.88                # exit 12% under the peak ratio
TIME_STOP_SLOTS = 1_500              # no progress -> leave, recycle the slot
TIME_STOP_MAX_RATIO = 1.08
RESERVE_COLLAPSE = 0.55              # real reserve under 55% of entry's


class Coin:
    """Per-mint flow statistics gathered from the event stream."""

    __slots__ = ("first_slot", "created", "first_price", "trades", "buys",
                 "buy_volume", "sell_volume", "buyers", "recent")

    def __init__(self, slot, created, price):
        self.first_slot = slot
        self.created = created
        self.first_price = price
        self.trades = 0
        self.buys = 0
        self.buy_volume = 0
        self.sell_volume = 0
        self.buyers = set()
        self.recent = deque(maxlen=RECENT_WINDOW)


coins = {}        # mint -> Coin, insertion ordered
traded = set()    # mints already bought (one round trip each, no re-entry)
entries = {}      # mint -> {"slot", "real_reserve", "peak_ratio"}


def curve_price(curve):
    if curve is None or curve.virtual_token_reserves <= 0:
        return 0.0
    return curve.virtual_quote_reserves / curve.virtual_token_reserves


def observe(state, batch):
    """Fold this batch's events into the per-coin statistics."""
    for event in batch["events"]:
        mint = event["mint"]
        curve = state.curves.get(mint)
        price = curve_price(curve)
        kind = event["event"]
        if kind == "CreateEvent":
            if mint not in coins:
                coins[mint] = Coin(event["slot"], True, price)
            continue
        if kind != "TradeEvent":
            continue
        coin = coins.get(mint)
        if coin is None:
            coin = Coin(event["slot"], False, price)
            coins[mint] = coin
        amount = int(event.get("quote_amount") or event.get("sol_amount") or 0)
        coin.trades += 1
        coin.recent.append(1 if event["is_buy"] else 0)
        if event["is_buy"]:
            coin.buys += 1
            coin.buy_volume += amount
            coin.buyers.add(event["user"])
        else:
            coin.sell_volume += amount
    for fill in batch["fills"]:
        if fill.get("status") == "rejected" and fill.get("side") == "buy":
            entries.pop(fill["mint"], None)


def equity_lamports(state):
    """Cash plus open positions marked at current curve prices."""
    total = state.cash
    for mint, holding in state.positions.items():
        total += int(holding.token_amount * curve_price(state.curves.get(mint)))
    return total


def exit_orders(state, batch):
    """Sell a whole position when any exit rule fires."""
    pending_sells = {p.order["mint"] for p in state.pending.values()
                     if p.order["side"] == "sell"}
    orders = []
    for mint in sorted(state.positions):
        if mint in pending_sells:
            continue
        holding = state.positions[mint]
        curve = state.curves.get(mint)
        if curve is None or curve.complete or holding.cost_lamports <= 0:
            continue
        ratio = holding.token_amount * curve_price(curve) / holding.cost_lamports
        entry = entries.setdefault(
            mint, {"slot": state.slot, "real_reserve": curve.real_quote_reserves,
                   "peak_ratio": ratio})
        entry["peak_ratio"] = max(entry["peak_ratio"], ratio)
        age = state.slot - entry["slot"]
        reason = (
            ratio >= TAKE_PROFIT
            or ratio <= STOP_LOSS
            or (entry["peak_ratio"] >= TRAIL_ARM
                and ratio <= entry["peak_ratio"] * TRAIL_GIVEBACK)
            or (age >= TIME_STOP_SLOTS and ratio < TIME_STOP_MAX_RATIO)
            or curve.real_quote_reserves < entry["real_reserve"] * RESERVE_COLLAPSE
        )
        if reason:
            orders.append({"side": "sell", "mint": mint,
                           "token_amount": holding.token_amount,
                           "max_slippage_bps": SELL_SLIPPAGE_BPS})
    return orders


def qualifies(state, mint):
    """True when a coin passes every conservative entry filter."""
    coin = coins.get(mint)
    curve = state.curves.get(mint)
    if coin is None or curve is None or curve.complete:
        return False
    age = state.slot - coin.first_slot
    if age < MIN_AGE_SLOTS or age > MAX_AGE_SLOTS:
        return False
    if not MIN_REAL_RESERVE <= curve.real_quote_reserves <= MAX_REAL_RESERVE:
        return False
    if coin.trades < MIN_TRADES or len(coin.buyers) < MIN_BUYERS:
        return False
    if coin.buys / coin.trades < MIN_BUY_SHARE:
        return False
    if coin.buy_volume <= coin.sell_volume:
        return False
    if len(coin.recent) >= RECENT_WINDOW:
        if sum(coin.recent) / len(coin.recent) < MIN_RECENT_BUY_SHARE:
            return False
    if coin.first_price <= 0:
        return False
    multiple = curve_price(curve) / coin.first_price
    return MIN_PRICE_MULTIPLE <= multiple <= MAX_PRICE_MULTIPLE


def entry_orders(state, batch, budget):
    """Buy qualifying coins named in this batch, in event order."""
    if budget <= 0 or equity_lamports(state) < EQUITY_FLOOR:
        return []
    caps = state.hello["caps"]
    tx = state.tx_fee_lamports()
    free = state.free_cash_lamports()
    slots = caps["max_open_positions"] - state.committed_position_count()
    orders = []
    seen = set()
    for event in batch["events"]:
        if len(orders) >= budget or slots <= 0:
            break
        mint = event["mint"]
        if mint in seen or mint in traded or mint in state.positions:
            continue
        seen.add(mint)
        if not qualifies(state, mint):
            continue
        amount = min(state.max_buy_lamports(mint), STAKE_LAMPORTS)
        if amount < MIN_STAKE_LAMPORTS or free < amount + tx:
            continue
        curve = state.curves[mint]
        orders.append({"side": "buy", "mint": mint, "quote_lamports": amount,
                       "max_slippage_bps": BUY_SLIPPAGE_BPS})
        traded.add(mint)
        entries[mint] = {"slot": state.slot,
                         "real_reserve": curve.real_quote_reserves,
                         "peak_ratio": 1.0}
        free -= amount + tx
        slots -= 1
    return orders


def on_batch(state, batch):
    observe(state, batch)
    exits = exit_orders(state, batch)
    budget = state.hello["caps"]["max_orders_per_batch"] - len(exits)
    return exits + entry_orders(state, batch, budget)


if __name__ == "__main__":
    makefun_bot.run(on_batch)
