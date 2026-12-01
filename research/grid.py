import itertools, json, statistics
from sim import load_bars
from strategy import run_config

bars = load_bars()
results = []
grid = dict(
    trail=[30, 40, 50, 60, 80],
    rot_every=[25, 40, 60, 90],
    rot_gain=[8, 12],
    rot_pull=[8, 12],
    rot_timeout=[20, 30],
    reenter=[5, 10],
    entry_score=[0, 5],
    cooldown=[5, 10],
)
keys = list(grid.keys())
n = 0
for vals in itertools.product(*[grid[k] for k in keys]):
    p = dict(zip(keys, vals))
    p.update(dict(rot_abandon=120, rot_rescore=-10, chunks=10, rot_chunks=5))
    r = run_config(bars, p)
    results.append((r["pnl"], r["trades"], r["max_dd"], p))
    n += 1
print(f"swept {n} configs")
results.sort(key=lambda x: -x[0])
for pnl, tr, dd, p in results[:15]:
    print(f"dev ${pnl:+.2f} tr={tr} dd={dd*100:.1f}% {p}")
json.dump([{"pnl": a, "trades": b, "max_dd": c, "params": d} for a, b, c, d in results[:60]],
          open("grid_top60.json", "w"), indent=1)
