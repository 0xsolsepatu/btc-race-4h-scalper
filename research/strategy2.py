"""Parameterized scalper strategy v2 (Python mirror of the TS bot).
decide() returns a LIST of orders; up to OPB chunks per reply.

State machine: FLAT -> ENTER (chunked buys) -> HOLD -> {EXIT (chunked sells)
-> COOL, ROT_SELL -> ROT_WAIT -> ROT_BUY -> HOLD}.
Score = EMA5-EMA20 divergence (bps) + 0.5 * 30-bar return (bps).
All decisions use closes seen so far only; fills land next bar (handled by sim).
"""
import math

CHUNK = 100_000_000


class Strategy:
    def __init__(self, bars, p):
        self.bars = bars
        self.p = p
        self.closes = []
        self.ema5 = None
        self.ema20 = None
        self.mode = "flat"
        self.n = 0
        self.chunks_now = 10
        self.entry = None
        self.peak = None
        self.cool = 0
        self.last_rot = -10**9
        self.bar = 0
        self.rot_sold = 0
        self.rot_bought = 0
        self.rot_peak = None

    def score(self, i):
        if self.ema5 is None or self.ema20 is None:
            return 0.0
        ema_diff = (self.ema5 / self.ema20 - 1) * 10000
        ret30 = (self.closes[i] / self.closes[i - 30] - 1) * 10000 if i >= 30 else 0.0
        return ema_diff + 0.5 * ret30

    def value_at(self, qty, price):
        return qty * price * 10**6 // 10**13

    def qty_for_value(self, value, price):
        # qty (base units) worth `value` quote units at `price`: ceiling
        # division + 1% margin, so the chunk clears the $100 min notional.
        q = -(-value * 10**13 // (price * 10**6))
        return q * 101 // 100 + 1

    def decide(self, i, cash, qty, eq):
        p = self.p
        opb = p.get("opb", 1)
        out = []
        b = self.bars[i]
        close = b["c"] / 1e5
        self.closes.append(close)
        self.ema5 = close if self.ema5 is None else (2 / 6) * close + (4 / 6) * self.ema5
        self.ema20 = close if self.ema20 is None else (2 / 21) * close + (19 / 21) * self.ema20
        j = len(self.closes) - 1
        self.bar = j
        if j < 1:
            return out
        s = self.score(j)
        if qty > 0:
            self.peak = close if self.peak is None else max(self.peak, close)
        else:
            self.peak = close

        if self.mode == "hold" and qty == 0:
            self.mode = "cool"
            self.cool = p["cooldown"]

        if self.mode == "rot_sell":
            if qty == 0:
                self.mode = "rot_wait"
                return out
            for _ in range(opb):
                if self.rot_sold >= p["rot_chunks"]:
                    break
                q = self.qty_for_value(CHUNK, b["c"])
                if q >= qty:
                    # rotation would empty the position: full exit instead
                    self.mode = "cool"
                    self.cool = p["cooldown"]
                    out.append(("sell", qty))
                    return out
                self.rot_sold += 1
                if self.rot_sold >= p["rot_chunks"]:
                    self.mode = "rot_wait"
                    self.rot_peak = close
                out.append(("sell", q))
                qty -= q
            return out

        if self.mode == "rot_wait":
            pulled = self.rot_peak is not None and (self.rot_peak / close - 1) * 10000 >= p["rot_pull"]
            timed_out = self.bar - self.last_rot >= p["rot_timeout"]
            if (pulled or timed_out) and s >= p["rot_rescore"] and cash >= CHUNK:
                self.mode = "rot_buy"
                self.rot_bought = 0
            elif self.bar - self.last_rot >= p["rot_abandon"]:
                self.mode = "hold"
            return out

        if self.mode == "rot_buy":
            if self.rot_bought >= p["rot_chunks"] or cash < CHUNK:
                self.mode = "hold"
                return out
            for _ in range(opb):
                if self.rot_bought >= p["rot_chunks"] or cash < CHUNK:
                    break
                amt = min(cash, CHUNK)
                if amt >= CHUNK:
                    self.rot_bought += 1
                    if self.rot_bought >= p["rot_chunks"]:
                        self.mode = "hold"
                    out.append(("buy", amt))
                    cash -= amt
                else:
                    self.mode = "hold"
                    break
            return out

        if self.mode == "enter":
            if self.n == 0:
                self.chunks_now = min(p["chunks"], cash // CHUNK)
                if self.chunks_now <= 0:
                    self.mode = "hold"
                    return out
            for _ in range(opb):
                if self.n >= self.chunks_now:
                    break
                amt = min(cash, CHUNK)
                if amt >= CHUNK:
                    if self.entry is None:
                        self.entry = close
                    self.n += 1
                    if self.n >= self.chunks_now:
                        self.mode = "hold"
                    out.append(("buy", amt))
                    cash -= amt
                else:
                    self.mode = "hold"
                    break
            return out

        if self.mode == "hold":
            gain = 0 if self.entry is None else (close / self.entry - 1) * 10000
            dd = 0 if self.peak is None else (self.peak / close - 1) * 10000
            if dd >= p["trail"]:
                self.mode = "exit"
                self.n = 0
                return out
            if gain >= p["rot_gain"] and self.bar - self.last_rot >= p["rot_every"] and self.bar >= 30 and qty > 0:
                self.mode = "rot_sell"
                self.rot_sold = 0
                self.last_rot = self.bar
                return out
            return out

        if self.mode == "exit":
            if qty == 0:
                self.mode = "cool"
                self.cool = p["cooldown"]
                return out
            for _ in range(opb):
                if qty <= 0:
                    break
                q = self.qty_for_value(CHUNK, b["c"])
                if q >= qty:
                    self.mode = "cool"
                    self.cool = p["cooldown"]
                    out.append(("sell", qty))
                    return out
                self.n += 1
                out.append(("sell", q))
                qty -= q
            return out

        if self.mode == "cool":
            if self.cool > 0:
                self.cool -= 1
                return out
            if s >= p["reenter"]:
                self.mode = "enter"
                self.n = 0
                self.entry = None
            return out

        # flat
        if s >= p["entry_score"]:
            self.mode = "enter"
            self.n = 0
            self.entry = None
            return out
        return out


def run_config(bars, p, start=0, end=None):
    from sim2 import Sim
    st = Strategy(bars, p)
    sim = Sim(bars)
    return sim.run(st.decide, start=start, end=end)
