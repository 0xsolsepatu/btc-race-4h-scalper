import statistics
from sim import load_bars
from strategy import run_config

bars = load_bars()
closes = [b["c"]/1e5 for b in bars]
rets = [(closes[i]/closes[i-1]-1)*1e4 for i in range(1, len(closes))]
def autocorr(x, lag):
    m = statistics.mean(x)
    num = sum((x[i]-m)*(x[i-lag]-m) for i in range(lag, len(x)))
    den = sum((v-m)**2 for v in x)
    return num/den
for lag in (1,2,3,5,10,15,30):
    print(f"ret autocorr lag{lag}: {autocorr(rets, lag):+.3f}")
# per-window PnL for trail30 rot90
p = dict(trail=30, rot_every=90, rot_gain=12, rot_pull=8, rot_timeout=30,
         rot_abandon=120, rot_rescore=-10, reenter=10, entry_score=0, cooldown=10,
         chunks=10, rot_chunks=5)
for s in range(0, 1440-240+1, 60):
    r = run_config(bars, p, start=s, end=s+240)
    seg = closes[s:s+240]
    print(f"win h{s//60:02d}: PnL ${r['pnl']:+.2f} tr={r['trades']} drift={(seg[-1]/seg[0]-1)*1e4:+.1f}bps")
