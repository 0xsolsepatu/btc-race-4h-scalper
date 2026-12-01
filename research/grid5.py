import statistics
from sim import load_bars
from strategy import run_config

bars = load_bars()
def rolling(p, win=240, step=60):
    pnls, trs, dds = [], [], []
    for s in range(0, 1440 - win + 1, step):
        r = run_config(bars, p, start=s, end=s + win)
        pnls.append(r["pnl"]); trs.append(r["trades"]); dds.append(r["max_dd"])
    return pnls, trs, dds

def show(label, p):
    r = run_config(bars, p)
    pnls, trs, dds = rolling(p)
    p6, t6, _ = rolling(p, win=360, step=120)
    print(f"{label}: dev ${r['pnl']:+.2f} tr={r['trades']} | 4h mean ${statistics.mean(pnls):+.2f} "
          f"med ${statistics.median(pnls):+.2f} min ${min(pnls):+.2f} pos {sum(1 for x in pnls if x>0)}/21 "
          f"tr mean {statistics.mean(trs):.1f} min {min(trs)} ge20 {sum(1 for x in trs if x>=20)}/21 "
          f"| 6h mean ${statistics.mean(p6):+.2f} pos {sum(1 for x in p6 if x>0)}/{len(p6)} trmin {min(t6)}")

base = dict(rot_pull=10, rot_timeout=30, rot_abandon=120, rot_rescore=-10,
            entry_score=0, chunks=10, cooldown=10, reenter=10)
for trail in (90, 100, 110):
    for rg in (8, 10):
        for rt in (20, 30):
            p = dict(base, trail=trail, rot_every=30, rot_gain=rg, rot_chunks=3, rot_timeout=rt)
            show(f"trail{trail} rot30 rc3 g{rg} rt{rt}", p)
# neighbours of the rc2 best for comparison of the trade floor
for trail in (100,):
    for re_ in (40, 60):
        p = dict(base, trail=trail, rot_every=re_, rot_gain=10, rot_chunks=2)
        show(f"trail{trail} rot{re_} rc2", p)
