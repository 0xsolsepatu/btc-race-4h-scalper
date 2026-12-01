"""Fresh simulator for the btc-race-4h dev window.

Exact integer replica of the harness fill model, derived from the kit's
harness source (sim/bars/engine.ts: barsBuyFill / barsSellFill / BarsPool)
and RULES.txt — NOT copied from any earlier bot's simulator:
  buy : spend = notional * 9996/10000 (fee 4 bps)
        price = open * 10002/10000 * (D + spend)/D   (2 bps slip + impact)
        qty   = spend * 10^13 // (price * 10^6)
  sell: value = qty * open * 10^6 // 10^13
        price = max(1, open * 9998/10000 * D/(D + value))
        gross = qty * price * 10^6 // 10^13 ; proceeds = gross * 9996/10000
  fills land at the NEXT bar's open; flatten at the last close vs close depth.
  max_slippage check vs the close the order was decided on (100 bps).
Scales: price 5, qty 8, quote 6. One order per reply max (our bots send <=1).
"""
import gzip
import json
import math

KIT = "/home/hatch/workspace/makefun-watch/kits/btc-race-4h-20261201-1000-kit/btc-race-4h-20261201-1000-kit/dataset"
START_CASH = 1_000_000_000  # quote units (micro-USDC)
CHUNK = 100_000_000         # $100
FEE_BPS = 4
SLIP_BPS = 2


def load_bars():
    rows = []
    with gzip.open(f"{KIT}/bars/CBBTC.ndjson.gz", "rt") as f:
        for line in f:
            rows.append(json.loads(line))
    bars = []
    for r in rows:
        bars.append({
            "t": r["t"],
            "o": int(r["o"]), "h": int(r["h"]), "l": int(r["l"]), "c": int(r["c"]),
            "o_depth": int(r["o_depth"][0]), "c_depth": int(r["c_depth"][0]),
        })
    return bars


def buy_fill(notional, open_px, depth):
    spend = notional * (10000 - FEE_BPS) // 10000
    price = open_px * (10000 + SLIP_BPS) * (depth + spend) // (10000 * depth)
    qty = spend * 10**13 // (price * 10**6)
    return price, spend, notional - spend, qty


def sell_fill(qty, open_px, depth):
    value = qty * open_px * 10**6 // 10**13
    price = open_px * (10000 - SLIP_BPS) * depth // (10000 * (depth + value))
    if price < 1:
        price = 1
    gross = qty * price * 10**6 // 10**13
    proceeds = gross * (10000 - FEE_BPS) // 10000
    return price, gross, gross - proceeds, proceeds


def value_at(qty, price):
    return qty * price * 10**6 // 10**13


class Sim:
    """Run a decision function over bars. decide(i, ctx) -> ('buy', amt) |
    ('sell', qty) | None. Decisions on bar i fill at bar i+1 open."""

    def __init__(self, bars):
        self.bars = bars

    def run(self, decide, start=0, end=None):
        bars = self.bars
        n = len(bars) if end is None else end
        cash = START_CASH
        qty = 0
        pending = None  # (kind, amount, decided_close)
        trades = 0
        fees = 0
        peak_eq = START_CASH
        max_dd = 0.0
        equity_curve = []
        for i in range(start, n):
            b = bars[i]
            # resolve pending order at this bar's open
            if pending is not None:
                kind, amt, dec_close = pending
                pending = None
                if kind == "buy":
                    price, spend, fee, q = buy_fill(amt, b["o"], b["o_depth"])
                    if price * 10000 > dec_close * (10000 + 100):
                        pass  # rejected: max_slippage
                    else:
                        cash -= amt
                        qty += q
                        fees += fee
                        trades += 1
                else:
                    q = min(amt, qty)
                    price, gross, fee, proceeds = sell_fill(q, b["o"], b["o_depth"])
                    if price * 10000 < dec_close * (10000 - 100):
                        pass
                    else:
                        cash += proceeds
                        qty -= q
                        fees += fee
                        trades += 1
            # equity mark at close
            eq = cash + value_at(qty, b["c"])
            equity_curve.append(eq)
            if eq > peak_eq:
                peak_eq = eq
            dd = (peak_eq - eq) / peak_eq
            if dd > max_dd:
                max_dd = dd
            if i == n - 1:
                break  # last bar: no new decisions (after_end)
            order = decide(i, cash, qty, eq)
            if order is not None:
                kind, amt = order
                if kind == "buy":
                    amt = min(amt, cash)
                    if amt >= CHUNK:
                        pending = ("buy", amt, b["c"])
                else:
                    if amt > 0 and qty > 0:
                        pending = ("sell", amt, b["c"])
        # flatten at last close vs close depth
        if qty > 0:
            price, gross, fee, proceeds = sell_fill(qty, bars[n - 1]["c"], bars[n - 1]["c_depth"])
            cash += proceeds
            fees += fee
            qty = 0
        pnl = (cash - START_CASH) / 1e6
        return {
            "pnl": pnl, "trades": trades, "fees": fees / 1e6,
            "max_dd": max_dd, "equity_curve": equity_curve,
        }
