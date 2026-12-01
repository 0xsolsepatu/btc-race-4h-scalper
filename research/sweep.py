import itertools, sys
from sim import load_bars
from strategy import run_config

bars = load_bars()
base = dict(trail=60, rot_every=110, rot_gain=10, rot_pull=10, rot_timeout=30,
            rot_abandon=120, rot_rescore=-10, reenter=10, cooldown=10,
            entry_score=0, chunks=10, rot_chunks=5)

def rolling(p):
    """21 rolling 4h windows (step 1h): PnL, trades, min trades, % PnL>0."""
    pnls, trs = [], []
    for s in range(0, 1440 - 240 + 1, 60):
        r = run_config(bars, p, start=s, end=s + 240)
        pnls.append(r["pnl"]); trs.append(r["trades"])
    return pnls, trs

if __name__ == "__main__":
    r = run_config(bars, base)
    print(f"24h-like params on THIS dev window: PnL ${r['pnl']:+.2f} trades={r['trades']} fees=${r['fees']:.2f} maxDD={r['max_dd']*100:.2f}%")
    pnls, trs = rolling(base)
    import statistics
    print(f"rolling 4h: mean PnL ${statistics.mean(pnls):+.2f} min ${min(pnls):+.2f} max ${max(pnls):+.2f} "
          f"pos {sum(1 for x in pnls if x>0)}/21  trades mean {statistics.mean(trs):.1f} min {min(trs)} "
          f"windows>=20tr: {sum(1 for x in trs if x>=20)}/21")
