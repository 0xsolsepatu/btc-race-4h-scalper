from sim import load_bars, buy_fill, sell_fill, value_at, CHUNK, START_CASH
from strategy import Strategy

bars = load_bars()
p = dict(trail=30, rot_every=90, rot_gain=12, rot_pull=8, rot_timeout=30,
         rot_abandon=120, rot_rescore=-10, reenter=10, entry_score=0, cooldown=10,
         chunks=10, rot_chunks=5)
# manual run with logging over window h06 (start=360, end=600)
start, end = 360, 600
st = Strategy(bars, p)
cash, qty = START_CASH, 0
pending = None
for i in range(start, end):
    b = bars[i]
    if pending is not None:
        kind, amt, dec_close = pending
        pending = None
        if kind == "buy":
            price, spend, fee, q = buy_fill(amt, b["o"], b["o_depth"])
            ok = not (price * 10000 > dec_close * 10100)
            if ok:
                cash -= amt; qty += q
                print(f"bar {i-start:3d} BUY  fill@{price/1e5:.2f} qty={q/1e8:.5f} cash={cash/1e6:.2f} pos={value_at(qty,b['c'])/1e6:.2f}")
        else:
            q = min(amt, qty)
            price, gross, fee, proceeds = sell_fill(q, b["o"], b["o_depth"])
            ok = not (price * 10000 < dec_close * 9900)
            if ok:
                cash += proceeds; qty -= q
                print(f"bar {i-start:3d} SELL fill@{price/1e5:.2f} qty={q/1e8:.5f} cash={cash/1e6:.2f} pos={value_at(qty,b['c'])/1e6:.2f}")
    eq = cash + value_at(qty, b["c"])
    if i == end - 1:
        break
    order = st.decide(i, cash, qty, eq)
    if order is not None:
        kind, amt = order
        if kind == "buy":
            amt = min(amt, cash)
            if amt >= CHUNK:
                pending = ("buy", amt, b["c"])
                print(f"bar {i-start:3d} DECIDE buy ${amt/1e6:.0f} @close {b['c']/1e5:.2f} mode={st.mode} score={st.score(len(st.closes)-1):+.1f}")
        else:
            if amt > 0 and qty > 0:
                pending = ("sell", amt, b["c"])
                print(f"bar {i-start:3d} DECIDE sell qty={amt/1e8:.5f} @close {b['c']/1e5:.2f} mode={st.mode} peak={st.peak:.2f} entry={st.entry}")
if qty > 0:
    price, gross, fee, proceeds = sell_fill(qty, bars[end-1]["c"], bars[end-1]["c_depth"])
    print(f"FLATTEN @{price/1e5:.2f} proceeds=${proceeds/1e6:.2f}")
    cash += proceeds
print(f"final cash ${cash/1e6:.2f} PnL ${(cash-START_CASH)/1e6:+.2f}")
