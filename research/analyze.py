"""Analyze the 4h-race dev window (fresh analysis, written for this build)."""
import gzip, json, math
from datetime import datetime, timezone

K = "/home/hatch/workspace/makefun-watch/kits/btc-race-4h-20261201-1000-kit/btc-race-4h-20261201-1000-kit/dataset"
rows = []
with gzip.open(f"{K}/bars/CBBTC.ndjson.gz", "rt") as f:
    for line in f:
        rows.append(json.loads(line))
closes = [int(r["c"]) / 1e5 for r in rows]  # price_scale 5
opens = [int(r["o"]) / 1e5 for r in rows]
depths = [int(r["c_depth"][0]) / 1e6 for r in rows]  # USDC
n = len(rows)
print(f"bars={n} first_close={closes[0]:.2f} last_close={closes[-1]:.2f} drift_bps={(closes[-1]/closes[0]-1)*1e4:.1f}")
rets = [(closes[i]/closes[i-1]-1)*1e4 for i in range(1, n)]
import statistics
print(f"1m log-ret approx: mean={statistics.mean(rets):+.3f} bps std={statistics.pstdev(rets):.2f} bps")
print(f"flat bars: {sum(1 for i in range(n) if rows[i]['o']==rows[i]['c'])}")
print(f"depth median={statistics.median(depths):,.0f} min={min(depths):,.0f} max={max(depths):,.0f}")
# hourly moves
for h in range(24):
    seg = closes[h*60:(h+1)*60]
    if len(seg) < 2: continue
    print(f"h{h:02d} open={seg[0]:.2f} close={seg[-1]:.2f} move={(seg[-1]/seg[0]-1)*1e4:+.1f} bps range={(max(seg)/min(seg)-1)*1e4:.1f} bps")
# buy-and-hold gross (ignoring fees)
print(f"buy-hold gross PnL = ${(closes[-1]/closes[0]-1)*1000:.2f}")
# oracle ceiling per hour (buy open sell close if move>26bps)
tot = 0.0
for h in range(24):
    seg = closes[h*60:(h+1)*60]
    mv = (seg[-1]/seg[0]-1)*1e4
    if mv > 26: tot += (mv-26)/1e4*1000
print(f"hourly oracle ceiling (26bps cost): ${tot:.2f}")
# 4h rolling windows: drift distribution
print("4h windows (step 1h): drift bps, range bps")
for s in range(0, n-240+1, 60):
    seg = closes[s:s+240]
    print(f"  start h{s//60:02d}: drift={(seg[-1]/seg[0]-1)*1e4:+.1f} range={(max(seg)/min(seg)-1)*1e4:.1f}")
