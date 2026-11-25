"""Check the predictor formulas in Section "Prediction and exact spectral repair"
of OpenAI's "The logarithmic exponent of finite Fourier transforms" (Nov 24, 2026).

stage1: the three-binary-query linear predictor example (exhaustive)
stage2: Lemma count-predict, P_beta == z on the window (exhaustive, l=2,3)
stage3: window width D from the paper's parameters vs m, actual outside
        fraction vs Hoeffding bound, minimal width achieving the same bound
"""
import cmath
import itertools
import json
import math
import sys
from fractions import Fraction
from math import comb


def stage1():
    out = []
    for k in itertools.product([0, 1], repeat=3):
        target = (-1) ** sum(k)
        outside = []
        for beta in itertools.product([0, 1], repeat=3):
            c = sum((kj + bj) % 2 for kj, bj in zip(k, beta))
            pred = (-1) ** sum(beta) * (2 * c - 3)
            if 1 <= c <= 2:
                assert pred == target, (k, beta)
            else:
                outside.append("".join(map(str, beta)))
                assert abs(pred) == 3
        out.append({"k": "".join(map(str, k)), "outside": outside})
    return out


def window(m, l):
    r = 0
    while 2 ** r < 2 * m:
        r += 1
    mu = Fraction(m * (l - 1), 2)
    B = (l - 1) * math.ceil(math.sqrt(2 * m * r))
    u = math.floor(mu - B)
    v = math.ceil(mu + B)
    return r, B, u, v


def poly_mul(a, b, deg):
    res = [0] * (deg + 1)
    for i, x in enumerate(a):
        if x == 0:
            continue
        for j, y in enumerate(b[: deg + 1 - i]):
            res[i + j] += x * y
    return res


def binom_series(e, deg):
    # coefficients of (1+T)^e up to T^deg, e may be negative
    out = []
    for h in range(deg + 1):
        num = 1
        for t in range(h):
            num *= e - t
        out.append(num // math.factorial(h))
    return out


def predictor_value(k, beta, l, u, D):
    """Evaluate P_beta at frequency with exponents k, following the proof."""
    zeta = cmath.exp(2j * math.pi / l)
    q = [zeta ** kj for kj in k]
    series = [complex(x) for x in binom_series(-u, D)]
    for j, qj in enumerate(q):
        # I_{j,b} = (1/l) sum_a zeta^{a(beta_j - b)} q_j^a
        I = [sum(zeta ** (a * (beta[j] - b)) * qj ** a for a in range(l)) / l
             for b in range(l)]
        coef = [1] + [sum(comb(b, h) * I[b] for b in range(l)) for h in range(1, D + 1)]
        series = poly_mul(series, coef, D)
    total = sum((zeta - 1) ** h * series[h] for h in range(D + 1))
    return zeta ** (u - sum(beta)) * total


def stage2(m, l):
    _, _, u, v = window(m, l)
    zeta = cmath.exp(2j * math.pi / l)
    # use a narrower artificial window so that "outside" cases exist at small m
    results = {}
    for name, (uu, vv) in {"paper": (u, v), "narrow": (m * (l - 1) // 2 - 1, m * (l - 1) // 2 + 1)}.items():
        D = vv - uu
        inside_ok = inside_n = outside_match = outside_n = 0
        maxerr = 0.0
        for k in itertools.product(range(l), repeat=m):
            z = zeta ** sum(k)
            for beta in itertools.product(range(l), repeat=m):
                c = sum((kj + bj) % l for kj, bj in zip(k, beta))
                p = predictor_value(k, beta, l, uu, D)
                err = abs(p - z)
                if uu <= c <= vv:
                    inside_n += 1
                    maxerr = max(maxerr, err)
                    inside_ok += err < 1e-6
                else:
                    outside_n += 1
                    outside_match += err < 1e-6
        results[name] = dict(u=uu, v=vv, D=D, inside=inside_n, inside_ok=inside_ok,
                             max_err_inside=maxerr, outside=outside_n,
                             outside_coincident=outside_match)
    return results


def stage3(ms, l=2):
    rows = []
    for m in ms:
        r, B, u, v = window(m, l)
        D = v - u
        # c = sum of m iid uniform digits in {0..l-1}; exact distribution
        dist = [1]
        for _ in range(m):
            new = [0] * (len(dist) + l - 1)
            for i, x in enumerate(dist):
                for d in range(l):
                    new[i + d] += x
            dist = new
        total = l ** m
        outside = Fraction(sum(x for c, x in enumerate(dist) if c < u or c > v), total)
        bound = Fraction(1, 2 * m ** 3)
        hoeff = 2 * math.exp(-2 * B * B / (m * (l - 1) ** 2))
        # minimal symmetric window meeting the same 1/(2m^3) bound
        mu = Fraction(m * (l - 1), 2)
        minD = None
        for Bt in range(0, m * (l - 1) + 1):
            uu = math.floor(mu - Bt)
            vv = math.ceil(mu + Bt)
            o = Fraction(sum(x for c, x in enumerate(dist) if c < uu or c > vv), total)
            if o <= bound:
                minD = vv - uu
                break
        rows.append(dict(l=l, m=m, r=r, B=B, u=u, v=v, D=D, D_lt_naive=D < m * (l - 1),
                         outside=float(outside), hoeffding=hoeff, bound=float(bound),
                         min_D=minD))
    return rows


if __name__ == "__main__":
    which = sys.argv[1]
    if which == "stage1":
        res = stage1()
    elif which == "stage2":
        res = {f"l={l},m={m}": stage2(m, l) for l, m in [(2, 3), (2, 6), (3, 3), (3, 4)]}
    elif which == "stage3":
        res = {"l2": stage3([3, 8, 16, 32, 48, 56, 64, 128, 256, 1024, 4096], 2),
               "l3": stage3([3, 8, 16, 32, 64, 128, 256, 1024], 3)}
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
