import json, statistics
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

base = dict(rot_abandon=120, rot_rescore=-10, chunks=10, rot_chunks=5)
for trail in (30, 40, 50, 60, 80):
    for rot_every in (40, 90):
        p = dict(base, trail=trail, rot_every=rot_every, rot_gain=10, rot_pull=10,
                 rot_timeout=30, reenter=10, entry_score=0, cooldown=10)
        show(f"trail{trail} rot{rot_every}", p)
# top dev config
p = dict(base, trail=30, rot_every=90, rot_gain=12, rot_pull=8, rot_timeout=30,
         reenter=10, entry_score=0, cooldown=10)
show("TOP-dev trail30 rot90 g12", p)
# entry gate variants on the best trail
for es in (0, 5, 10):
    p2 = dict(p, entry_score=es)
    show(f"trail30 rot90 es{es}", p2)
for cd in (3, 5):
    p2 = dict(p, cooldown=cd)
    show(f"trail30 rot90 cd{cd}", p2)
for re in (5, 0):
    p2 = dict(p, reenter=re)
    show(f"trail30 rot90 re{re}", p2)
