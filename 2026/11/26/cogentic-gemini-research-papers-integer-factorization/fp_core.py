"""Simultaneous fictitious play (Definition 1 of the Cogentic FP paper) with exact integers.
Payoffs are scaled to an integer matrix (positive scaling does not change argmax/argmin)."""
from fractions import Fraction
import json, sys, math

def to_int_matrix(Mfrac):
    den = 1
    for row in Mfrac:
        for v in row:
            den = den * Fraction(v).denominator // math.gcd(den, Fraction(v).denominator)
    return [[int(Fraction(v) * den) for v in row] for row in Mfrac], den

def bootstrap(M, U0):
    """Definition 3: border core game M (Fractions) with strategy 1 using initial utility U0."""
    n = len(M)
    D = 1
    for v in [x for r in M for x in r] + list(U0):
        q = Fraction(v).denominator; D = D * q // math.gcd(D, q)
    Gamma = 2 + max(max(0, -Fraction(u)) for u in U0)
    Gamma = Fraction(math.floor(Gamma))
    dpert = Fraction(1, 4 * D * n)
    U0h = [Fraction(U0[i]) + Gamma + dpert * (n - i) for i in range(n)]
    Maug = [[Fraction(0)] + [-u for u in U0h]]
    for i in range(n):
        Maug.append([U0h[i]] + [Fraction(x) for x in M[i]])
    return Maug

def simulate(A, T, log_every=None, check_ties=True):
    """Two-player simultaneous FP on A (n x m), integer-scaled. Returns gap samples and tie events."""
    n, m = len(A), len(A[0])
    cols = [[A[i][j] for i in range(n)] for j in range(m)]
    AY = [0]*n   # A @ Y_{t-1}
    ATX = [0]*m  # A^T @ X_{t-1}
    ties = []
    seq = []
    out = []
    for t in range(1, T + 1):
        mx = max(AY); mn = min(ATX)
        I = [i for i in range(n) if AY[i] == mx]
        J = [j for j in range(m) if ATX[j] == mn]
        i, j = I[0], J[0]
        if check_ties and t >= 2 and (len(I) > 1 or len(J) > 1):
            ties.append(t)
        c = cols[j]; r = A[i]
        AY = [a + b for a, b in zip(AY, c)]
        ATX = [a + b for a, b in zip(ATX, r)]
        seq.append((i, j))
        if log_every and (t % log_every == 0 or t == T):
            out.append((t, (max(AY) - min(ATX))))  # gap * T * scale
    return out, ties, seq
