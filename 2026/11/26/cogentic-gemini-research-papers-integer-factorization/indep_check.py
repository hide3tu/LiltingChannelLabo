# Independent check: build A_d with construct.py, but run it through my own fp_core.simulate (Definition 1, two-player)
import math, time
from fractions import Fraction as F
import construct as C
from fp_core import simulate
for d in (2, 3):
    levs = C.build(d, log=lambda *a, **k: None)
    lev = levs[-1]
    A = C.aug_int_matrix(C.augment(lev))
    n = len(A)
    skew = all(A[i][j] == -A[j][i] for i in range(n) for j in range(n))
    mx = max(abs(x) for r in A for x in r)
    T = 50000
    t0 = time.time()
    out, ties, seq = simulate(A, T, log_every=10000)
    print(f"d={d} size={n} skew={skew} log10 k0={math.log10(lev['k0']):.2f} ties(t>=2)={len(ties)} iszero-diag={all(A[i][i]==0 for i in range(n))} time={time.time()-t0:.1f}s")
    for t, g in out:
        gap = F(g, mx) / t
        print(f"   T={t} gap={float(gap):.6e} gap*T={float(gap*t):.6f}")
