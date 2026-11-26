from fractions import Fraction as F
from fp_core import *
M1 = [[F(0),F(-1,2),F(1,2)],[F(1,2),F(0),F(-1,2)],[F(-1,2),F(1,2),F(0)]]
U0 = [F(0)]*3
Maug = bootstrap(M1, U0)
Ai, den = to_int_matrix(Maug)
mx = max(abs(x) for r in Maug for x in r)
print('Maug=', [[str(x) for x in r] for r in Maug]); print('int scale', den, 'max', mx)
T = 200000
out, ties, seq = simulate(Ai, T, log_every=1000)
print('ties after t>=2:', len(ties), ties[:5])
print('first 12 plays:', [s[0] for s in seq[:12]])
import math
with open('results/d1.jsonl','w') as f:
    for t, g in out:
        gap = F(g, den) / mx / t   # Gap_A = (max AY - min A^T X)/T with A = Maug/||Maug||max
        f.write(json.dumps({'d':1,'T':t,'gap':float(gap)})+'\n')
# fit slope on log-log over T in [1e4, 2e5]
pts=[(math.log(t), math.log(float(F(g,den)/mx/t))) for t,g in out if t>=10000]
n=len(pts); sx=sum(p[0] for p in pts); sy=sum(p[1] for p in pts); sxx=sum(p[0]**2 for p in pts); sxy=sum(p[0]*p[1] for p in pts)
print('loglog slope', (n*sxy-sx*sy)/(n*sxx-sx*sx), 'expected -1/2')
