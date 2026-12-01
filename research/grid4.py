import statistics
from sim import load_bars
from strategy import run_config

bars = load_bars()
def rolling(p):
    pnls, trs, dds = [], [], []
    for s in range(0, 1440 - 240 + 1, 60):
        r = run_config(bars, p, start=s, end=s + 240)
        pnls.append(r["pnl"]); trs.append(r["trades"]); dds.append(r["max_dd"])
    return pnls, trs, dds

def show(label, p):
    r = run_config(bars, p)
    pnls, trs, dds = rolling(p)
    print(f"{label}: dev ${r['pnl']:+.2f} tr={r['trades']} | 4h mean ${statistics.mean(pnls):+.2f} "
          f"med ${statistics.median(pnls):+.2f} min ${min(pnls):+.2f} max ${max(pnls):+.2f} "
          f"pos {sum(1 for x in pnls if x>0)}/21 tr mean {statistics.mean(trs):.1f} min {min(trs)} "
          f"ge20 {sum(1 for x in trs if x>=20)}/21 maxDD {max(dds)*100:.1f}%")

base = dict(rot_pull=10, rot_timeout=30, rot_abandon=120, rot_rescore=-10,
            entry_score=0, chunks=10, cooldown=10, reenter=10)
for trail in (100, 110, 120):
    for rot_chunks in (2, 3):
        for rot_every in (30, 45, 60):
            p = dict(base, trail=trail, rot_every=rot_every, rot_gain=10, rot_chunks=rot_chunks)
            show(f"trail{trail} rot{rot_every} rc{rot_chunks}", p)
