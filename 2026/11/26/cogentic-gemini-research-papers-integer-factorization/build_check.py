"""Build levels 1..d, run all numerical lemma checks, print key parameters, save summary JSON."""
import sys, json, time, math
from construct import *
d = int(sys.argv[1]) if len(sys.argv) > 1 else 2
t0 = time.time()
levs = build(d)
out = {}
def lg(x): x = abs(F(x)); return None if x == 0 else round(math.log10(x.numerator) - math.log10(x.denominator), 3)
for lev in levs[1:]:
    r = check_level(lev)
    l = lev['l']
    info = dict(l=l, n=lev['n'], m=lev['m'], Kinit=lev['Kinit'], B0=lev['B0'], tauA=[str(x) for x in lev['tauA']],
                s=[str(x) for x in lev['s']], eta0=lev['eta0'], Phi=lev['Phi'], cA2=lev['cA2'], cB=lev['cB'],
                C0=lev['C0'], log10_Cmax=lg(lev['Cmax']), log10_M=lg(lev['Mc']), log10_k0=lg(lev['k0']), log10_D=lg(lev['D']),
                k0=str(lev['k0']), emin_log10=lg(lev['emin']), log10_Ymax=lg(normmax(lev['Y'])),
                ctime=str(sum(lev['Xcum'][i][0] for i in range(lev['n']))), checks=r)
    out[l] = info
    print(json.dumps({k: v for k, v in info.items() if k != "checks"}, default=str))
    print('  checks all pass:', all(r.values()), {k: v for k, v in r.items() if not v})
# level-1 Lemma 18 check
L1 = levs[0]
for K in range(1, 6):
    assert mv(L1['Xcum'], kvec(K, 2)) == [3*K*K-2*K+2, 3*K*K, 3*K*K+2*K]
    assert mv(L1['Ucum'], kvec(K, 2)) == [K, -2*K+1, K-1]
print('level1 Lemma 18 basis form OK; build time %.1fs' % (time.time() - t0))
json.dump(out, open("results/build_d%d.json" % d, "w"), indent=1, default=str)
