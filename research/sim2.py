"""Fresh simulator v2 for the btc-race-4h dev window.

Exact integer replica of the harness fill model, derived from the kit's
harness source (sim/bars/engine.ts: barsBuyFill / barsSellFill / BarsPool)
and RULES.txt. Supports several fills at one bar's open against one pool
whose state carries across them (BarsPool semantics, single hop):
  pool state y (quote units), starts at D = open depth each bar.
  buy : spend = notional * 9996/10000; factor = y*(y+spend)/D^2
        price = open * 10002/10000 * factor; y += spend
        qty   = spend * 10^13 // (price * 10^6)
  sell: value = qty * open * 10^6 // 10^13
        price = max(1, open * 9998/10000 * y^2/(D^2 + value*y))
        y     = D^2*y // (D^2 + value*y)   (exact fraction kept as float-free
                rational via numerator/denominator pair)
        gross = qty * price * 10^6 // 10^13; proceeds = gross * 9996/10000
Fills land at the NEXT bar's open; flatten at the last close vs close depth.
max_slippage 100 bps vs the close the order was decided on.
decide() returns a LIST of orders (possibly empty).
"""
import gzip
import json
from fractions import Fraction

KIT = "/home/hatch/workspace/makefun-watch/kits/btc-race-4h-20261201-1000-kit/btc-race-4h-20261201-1000-kit/dataset"
START_CASH = 1_000_000_000
CHUNK = 100_000_000
FEE_BPS = 4
SLIP_BPS = 2


def load_bars():
    rows = []
    with gzip.open(f"{KIT}/bars/CBBTC.ndjson.gz", "rt") as f:
        for line in f:
            rows.append(json.loads(line))
    return [{"t": r["t"], "o": int(r["o"]), "h": int(r["h"]), "l": int(r["l"]),
             "c": int(r["c"]), "o_depth": int(r["o_depth"][0]),
             "c_depth": int(r["c_depth"][0])} for r in rows]


def value_at(qty, price):
    return qty * price * 10**6 // 10**13


class Pool:
    """Single-hop constant-product pool at one open. y as exact Fraction."""

    def __init__(self, depth):
        self.D = depth
        self.y = Fraction(depth, 1)

    def buy(self, notional, open_px):
        spend = notional * (10000 - FEE_BPS) // 10000
        # price = open * 10002/10000 * y*(y+spend)/D^2  (exact, then floor)
        num = open_px * (10000 + SLIP_BPS) * self.y * (self.y + spend)
        den = 10000 * self.D * self.D
        price = int(num // den)
        qty = spend * 10**13 // (price * 10**6) if price > 0 else 0
        self.y += spend
        return price, spend, notional - spend, qty

    def sell(self, qty, open_px):
        value = value_at(qty, open_px)
        # price = open * 9998/10000 * y^2/(D^2 + value*y), floored, min 1
        num = open_px * (10000 - SLIP_BPS) * self.y * self.y
        den = 10000 * (self.D * self.D + value * self.y)
        price = int(num // den)
        if price < 1:
            price = 1
        gross = value_at(qty, price)
        proceeds = gross * (10000 - FEE_BPS) // 10000
        # y' = D^2 * y / (D^2 + value*y)
        self.y = Fraction(self.D * self.D * self.y, self.D * self.D + value * self.y)
        return price, gross, gross - proceeds, proceeds


class Sim:
    def __init__(self, bars):
        self.bars = bars

    def run(self, decide, start=0, end=None):
        bars = self.bars
        n = len(bars) if end is None else end
        cash = START_CASH
        qty = 0
        pending = []  # list of (kind, amount, decided_close)
        trades = 0
        fees = 0
        peak_eq = START_CASH
        max_dd = 0.0
        for i in range(start, n):
            b = bars[i]
            if pending:
                pool = Pool(b["o_depth"])
                for kind, amt, dec_close in pending:
                    if kind == "buy":
                        price, spend, fee, q = pool.buy(amt, b["o"])
                        if price * 10000 <= dec_close * 10100 and q > 0:
                            cash -= amt
                            qty += q
                            fees += fee
                            trades += 1
                    else:
                        q = min(amt, qty)
                        if q > 0:
                            # below_min_notional: a sell worth < $100 at the
                            # close it was decided on is rejected unless it
                            # empties the position.
                            if q < qty and value_at(q, dec_close) < CHUNK:
                                continue
                            price, gross, fee, proceeds = pool.sell(q, b["o"])
                            if price * 10000 >= dec_close * 9900:
                                cash += proceeds
                                qty -= q
                                fees += fee
                                trades += 1
                pending = []
            eq = cash + value_at(qty, b["c"])
            if eq > peak_eq:
                peak_eq = eq
            dd = (peak_eq - eq) / peak_eq
            if dd > max_dd:
                max_dd = dd
            if i == n - 1:
                break
            orders = decide(i, cash, qty, eq) or []
            for kind, amt in orders:
                if kind == "buy":
                    amt = min(amt, cash)
                    if amt >= CHUNK:
                        pending.append(("buy", amt, b["c"]))
                elif amt > 0 and qty > 0:
                    pending.append(("sell", amt, b["c"]))
        if qty > 0:
            pool = Pool(bars[n - 1]["c_depth"])
            price, gross, fee, proceeds = pool.sell(qty, bars[n - 1]["c"])
            cash += proceeds
            fees += fee
            qty = 0
        return {"pnl": (cash - START_CASH) / 1e6, "trades": trades,
                "fees": fees / 1e6, "max_dd": max_dd}
