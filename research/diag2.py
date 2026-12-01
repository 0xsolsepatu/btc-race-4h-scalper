from sim import load_bars
from strategy import run_config

bars = load_bars()
p = dict(trail=100, rot_every=60, rot_gain=10, rot_pull=10, rot_timeout=30,
         rot_abandon=120, rot_rescore=-10, reenter=10, entry_score=0, cooldown=10,
         chunks=10, rot_chunks=2)
# find the worst-trade windows and print trade counts + when trades happen
from sim import Sim
from strategy import Strategy
for s in range(0, 1440-240+1, 60):
    st = Strategy(bars, p)
    sim = Sim(bars)
    # instrument: wrap decide to count trades per 60-bar block
    orig = st.decide
    blocks = [0,0,0,0]
    def counting_decide(i, cash, qty, eq, _o=orig, _s=s):
        r = _o(i, cash, qty, eq)
        return r
    # simpler: re-run with a trade-logging sim via monkeypatch on buy/sell? use equity curve length instead:
    r = run_config(bars, p, start=s, end=s+240)
    if r["trades"] < 20:
        print(f"win h{s//60:02d}: trades={r['trades']} pnl=${r['pnl']:+.2f}")
