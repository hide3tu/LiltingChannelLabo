"""Exact construction of M_l, Xcum^(l), Ucum^(l), k0(l), D_l (Definitions 4-13) and A_d (Definition 3)
from "Polynomial Dimension Dependence for Fictitious Play Convergence" (Cogentic, Nov 2026).
All arithmetic is exact (Fraction / int). Matrices are lists of lists, 0-indexed.
Every lemma identity that can be checked numerically is asserted in check_level()."""
from fractions import Fraction as F
from math import floor, ceil, factorial
import math, sys
sys.set_int_max_str_digits(0)

def lg10(x):
    """log10 of a positive Fraction/int (works for huge values)."""
    x = F(x)
    def l(i):
        sh = max(0, i.bit_length() - 60)
        return math.log10(i >> sh) + sh * math.log10(2)
    return l(x.numerator) - l(x.denominator)

# ---------------------------------------------------------------- small exact linear algebra
def zeros(r, c): return [[F(0)] * c for _ in range(r)]
def eye(n): return [[F(int(i == j)) for j in range(n)] for i in range(n)]
def T(A): return [list(r) for r in zip(*A)]
def mm(A, B):
    Bt = T(B)
    return [[sum((a * b for a, b in zip(r, c)), F(0)) for c in Bt] for r in A]
def add(A, B): return [[a + b for a, b in zip(r, s)] for r, s in zip(A, B)]
def sub(A, B): return [[a - b for a, b in zip(r, s)] for r, s in zip(A, B)]
def scal(c, A): return [[c * a for a in r] for r in A]
def col(v): return [[F(x)] for x in v]
def row(v): return [[F(x) for x in v]]
def mv(A, v): return [sum((a * F(b) for a, b in zip(r, v)), F(0)) for r in A]
def norm1(A): return sum(abs(x) for r in A for x in r)
def normmax(A): return max(abs(x) for r in A for x in r)
def is_int(A): return all(F(x).denominator == 1 for r in A for x in r)
def sub_rows(A, idx): return [list(A[i]) for i in idx]
def setblock(L, rows, cols, Bk):
    for a, i in enumerate(rows):
        for b, j in enumerate(cols):
            L[i][j] = F(Bk[a][b])
def getblock(L, rows, cols): return [[L[i][j] for j in cols] for i in rows]
def ones_col(n): return [[F(1)] for _ in range(n)]
def e_row(l, k): return [[F(int(i == k)) for i in range(l + 1)]]  # tilde-e_k^T in Q^{l+1}

# ---------------------------------------------------------------- Definition 4 / 5
def b(l, r, k):
    p = 1
    for j in range(1, l - r + 1): p *= (k + j)
    return F(p, factorial(l - r))
def kvec(k, l): return [b(l, r, k) for r in range(l + 1)]          # k->_{*,l}
def Jm(l): return [[F(int(c == r + 1)) for c in range(l + 1)] for r in range(l + 1)]
def Cb(l): return [[F(int(r <= c)) for c in range(l + 1)] for r in range(l + 1)]
def Cinv(l): return sub(eye(l + 1), Jm(l))
def S1b(l, S): return [[F(math.comb(S + c - r - 1, c - r)) if r <= c else F(0) for c in range(l + 1)] for r in range(l + 1)]
def S0b(l, K0): return mm(col(kvec(K0, l)), e_row(l, l))
def Ssum(l):  # (C_inv^(l) | -e_l), (l+1) x (l+2)
    C = Cinv(l)
    return [C[r] + [F(-1) if r == l else F(0)] for r in range(l + 1)]

# ---------------------------------------------------------------- Definition 6
def Ybasis(l, M):
    Y = zeros(l + 1, l + 1)
    for r in range(l):
        Y[r][0] = F(1); Y[r][r + 1] = F(M)
    Y[l][0] = F(1)
    for c in range(1, l + 1): Y[l][c] = -F(M)
    return Y
def Ubasis(l, M):
    U = zeros(l + 1, l + 1)
    for a in range(l + 1):
        U[a][0] = F(1, l + 1)
        for c in range(l):
            h = (F(int(a == c)) - F(1, l + 1)) if a < l else -F(1, l + 1)
            U[a][c + 1] = h / F(M)
    return U

# ---------------------------------------------------------------- Definition 7
def Top(P, l):  # T_l(P) = P^T - Cinv^T P
    return sub(T(P), mm(T(Cinv(l)), P))
def Sl(Z, phi, l):
    P = [[None] * (l + 1) for _ in range(l + 1)]
    def Pg(i, j):
        if i < 0: return F(0)
        v = P[i][j]; assert v is not None, (i, j); return v
    def Zg(i, j): return Z[i][j] if 0 <= i <= l and 0 <= j <= l else F(0)
    for m in range(0, 2 * l + 1):
        amin, amax = max(0, m - l), min(l, m)
        D = lambda a: Zg(m - a, a) - Pg(m - a - 1, a)
        RHS = lambda a: Zg(a + 1, m - a) + Zg(m - a, a + 1) + D(a + 1)
        if m % 2 == 1:
            k = (m + 1) // 2
            P[k - 1][k] = Zg(k, k)
            for a in range(k - 2, amin - 1, -1): P[a][m - a] = RHS(a) - Pg(a + 1, m - a - 1)
            for a in range(k, amax + 1): P[a][m - a] = RHS(a - 1) - Pg(a - 1, m - a + 1)
        elif m < l:
            P[m][0] = Zg(m + 1, 0) + Zg(0, m + 1)
            for a in range(m - 1, -1, -1): P[a][m - a] = RHS(a) - Pg(a + 1, m - a - 1)
        else:
            k = m // 2
            P[k][k] = F(phi[k])
            for a in range(k - 1, amin - 1, -1): P[a][m - a] = RHS(a) - Pg(a + 1, m - a - 1)
            for a in range(k + 1, amax + 1): P[a][m - a] = RHS(a - 1) - Pg(a - 1, m - a + 1)
    return P
def Rl(Z, l): return sub(Top(Sl(Z, [0] * (l + 1), l), l), Z)

# ---------------------------------------------------------------- Definition 8 (level 1)
def level1():
    h = F(1, 2)
    M1 = [[F(0), -h, h], [h, F(0), -h], [-h, h, F(0)]]
    X1 = [[F(x) for x in r] for r in [[6, -11, 7], [6, -9, 3], [6, -7, 1]]]
    U1 = [[F(x) for x in r] for r in [[0, 1, -1], [0, -2, 3], [0, 1, -2]]]
    return dict(l=1, M=M1, Xcum=X1, Ucum=U1, k0=1, D=2, n=3)

# ---------------------------------------------------------------- Definitions 10-13 (level l from l-1)
def next_level(prev, log=print):
    l = prev['l'] + 1
    Mp, Xp, Up, n = prev['M'], prev['Xcum'], prev['Ucum'], prev['n']
    Kinit = prev['k0']; B0 = Kinit + 20
    S0, S1 = S0b(l, Kinit), S1b(l, B0)
    E1 = [[F(int(i == 0))] for i in range(n)]
    # Def 10
    Q0 = mm(Xp, S0)
    Q1 = add(mm(Xp, S1), scal(2, mm(E1, e_row(l, l))))
    Qb = sub(Q1, Q0)
    U0b = mm(Up, S0)
    U1b = add(mm(Up, S1), scal(2, mm(mm(Mp, E1), e_row(l, l))))
    Cbl, Cil, Jl = Cb(l), Cinv(l), Jm(l)
    Dt = add(T(sub([U1b[0]], mm([U0b[0]], Cbl))), T(e_row(l, l)))  # column (l+1)x1
    Dt = [x[0] for x in Dt]
    mu = list(U1b[0])
    RHS1 = sub(add(mm(ones_col(n), row(Dt)), mm(U0b, Cbl)), U1b)
    CiTDt = mv(T(Cil), Dt)
    Db = [CiTDt[r + 1] for r in range(l)] + [F(0)]
    r2 = mv(T(Jl), [a + c for a, c in zip(Db, mu)])
    tauA = [sum(Qb[i][c] for i in range(n)) for c in range(l + 1)]
    Z0 = mm(T(Qb), RHS1)
    # Def 11
    m = 4 * l + 5
    cA1 = cA3 = 200
    z10 = Z0[1][0] + Z0[0][1]
    eta0 = 2 * (floor(abs(z10) / (2 * tauA[0])) + 1000 * (l + 1))
    Phi = 2 * tauA[0] * eta0
    s0t = F(7, 2) * Phi - z10
    cA2 = 2 * (floor((s0t - 2 * eta0 - (l + 1) * (cA1 + cA3)) / (2 * (l + 1))) + 1)
    s = [None] * (l + 1)
    s[0] = F(2 * eta0 + (l + 1) * (cA1 + cA2 + cA3))
    for r in range(1, l // 2 + 1): s[2 * r] = F(401)
    if l % 2 == 1: s[l] = F(401)
    for r in range(1, l // 2 + 1):
        sr = [s[j] if (j < 2 * r - 1 or j % 2 == 0) else F(0) for j in range(l + 1)]
        s[2 * r - 1] = -Rl(add(Z0, mm(col(r2), row(sr))), l)[2 * r][0]
    assert all(x is not None for x in s)
    y0 = [None] + [F(floor((s[r] - 1) / 2)) for r in range(1, l + 1)]
    ylast = [None] + [(s[r] - 1) - y0[r] for r in range(1, l + 1)]
    i0, A1 = 0, list(range(1, l + 2)); Bidx = [l + 1 + r for r in range(1, l + 1)]
    A2, A3, last = list(range(2 * l + 2, 3 * l + 3)), list(range(3 * l + 3, 4 * l + 4)), 4 * l + 4
    assert sorted([i0] + A1 + Bidx + A2 + A3 + [last]) == list(range(m))
    B = zeros(n, m)
    for i in range(n):
        B[i][0] = F(-2); B[i][last] = F(2)
        for r in range(1, l + 1): B[i][l + 1 + r] = RHS1[i][r] - 2 * (ylast[r] - y0[r])
    W = add(mm(T(B), Qb), mm(ones_col(m), row(r2)))
    cB = 2 * (floor(normmax(getblock(B, range(n), Bidx))) + 1) * floor(tauA[0]) + 100
    def Ytrial(Mt):
        Y = zeros(m, l + 1)
        Y[0] = [F(eta0)] + y0[1:]
        Y[last] = [F(eta0)] + ylast[1:]
        for r in range(1, l + 1): Y[l + 1 + r] = [F(int(c == r)) for c in range(l + 1)]
        for blk, c in ((A1, cA1), (A2, cA2), (A3, cA3)):
            Yb = Ybasis(l, Mt)
            for a, j in enumerate(blk): Y[j] = [c * x for x in Yb[a]]
        return Y
    # Def 12
    LBB = [[F(int(i == j + 1)) for j in range(l)] for i in range(l)]
    YB = [[F(int(c == r + 1)) for c in range(l + 1)] for r in range(l)]
    RHSB = add(sub(sub_rows(W, Bidx), sub(mm(LBB, YB), mm(mm(T(LBB), YB), Cil))),
               scal(cB, mm(mm(ones_col(l), e_row(l, 0)), Cil)))
    def SolveL(Mt, et):
        Y = Ytrial(Mt)
        UA = {1: scal(F(1, cA1), Ubasis(l, Mt)), 2: scal(F(1, cA2), Ubasis(l, Mt)), 3: scal(F(1, cA3), Ubasis(l, Mt))}
        L = zeros(m, m)
        setblock(L, A1, [0], mm(mm(scal(-1, UA[1]), T(Cbl)), T([W[0]])))
        setblock(L, [last], A3, mm([W[last]], T(UA[3])))
        setblock(L, Bidx, A1, mm(RHSB, T(UA[1])))
        setblock(L, A2, Bidx, scal(cB, mm([[UA[2][a][0]] for a in range(l + 1)], row([1] * l))))
        setblock(L, Bidx, Bidx, LBB)
        for blk in (A1, A2, A3): setblock(L, blk, blk, scal(F(et), T(Jl)))
        Pfixed = mm(mm(T(Y), L), Y)
        Wrem = sub(W, sub(mm(L, Y), mm(mm(T(L), Y), Cil)))
        YA = {1: sub_rows(Y, A1), 2: sub_rows(Y, A2), 3: sub_rows(Y, A3)}
        WA = {1: sub_rows(Wrem, A1), 2: sub_rows(Wrem, A2), 3: sub_rows(Wrem, A3)}
        S1_ = scal(-1, mm(mm(T(Cbl), T(WA[1])), YA[1]))
        S3_ = mm(T(YA[3]), WA[3])
        Zrem = add(add(mm(T(WA[1]), YA[1]), mm(T(WA[2]), YA[2])), mm(T(Cil), S3_))
        phi = [-(Pfixed[k][k] + S3_[k][k]) if k >= ceil(l / 2) else F(0) for k in range(l + 1)]
        P21 = Sl(Zrem, phi, l); P31 = sub(S1_, P21); P32 = sub(S3_, P31)
        setblock(L, A2, A1, mm(mm(UA[2], P21), T(UA[1])))
        setblock(L, A3, A1, mm(mm(UA[3], P31), T(UA[1])))
        setblock(L, A3, A2, mm(mm(UA[3], P32), T(UA[2])))
        return dict(Y=Y, L=L, P21=P21, P31=P31, P32=P32, Pfixed=Pfixed, S3=S3_, Zrem=Zrem)
    s0r = SolveL(1, 0)
    C0 = floor(max(F(cB), norm1(s0r['P21']), norm1(s0r['P31']), norm1(s0r['P32']), norm1(W), norm1(RHSB))) + 1
    Cmax = C0 + (4 * l + 4) ** (2 * l + 2) * (l + 1) ** 2 * (cA1 ** 2 + cA2 ** 2 + cA3 ** 2)
    Mc = 100 * (l + 1) ** 4 * Cmax
    esub = F(1, Mc ** 3)
    sol = SolveL(Mc, esub)
    Y, L = sol['Y'], sol['L']
    # Def 13
    Ml = zeros(n + m, n + m)
    setblock(Ml, range(n), range(n), Mp)
    setblock(Ml, range(n), range(n, n + m), B)
    setblock(Ml, range(n, n + m), range(n), scal(-1, T(B)))
    setblock(Ml, range(n, n + m), range(n, n + m), sub(L, T(L)))
    emin = min(min(F(1), L[t][t - 1]) for t in range(1, m))
    eps = [None] + [emin / (2 * m)] * (m - 1)
    eps0 = (1 - sum(eps[1:])) / 2
    eps = [eps0] + eps[1:] + [eps0]
    Eb = [[x + (eps0 + j * emin / (2 * m) if c == l else 0) for c, x in enumerate([a + c_ for a, c_ in zip(Db, mu)])] for j in range(m)]
    QY = Qb + Y
    Xcum = add(mm(QY, Ssum(l)),
               mm([[sum(Q0[i])] for i in range(n)] + [[F(0)]] * m, [[F(int(c == l + 1)) for c in range(l + 2)]]))
    top = add(mm(ones_col(n), row(Db)), U0b)
    bot = mm(sub(Eb, mm(T(L), Y)), Cil)
    Ucum = [[F(0)] + r for r in top + bot]
    Dl = prev['D'] * 4 * m * (cA1 * cA2 * cA3 * (l + 1) * Mc) ** 6
    k0 = (4 * l * l * Mc + 4 * l * l * floor(normmax(Y)) + 1000 * l * l
          + 400 * l * l * (floor(sum(abs(x) for x in Db) + norm1(U1b) + norm1(U0b) + norm1(W)) + 1))
    lev = dict(l=l, M=Ml, Xcum=Xcum, Ucum=Ucum, k0=k0, D=Dl, n=n + m, m=m,
               B=B, L=L, Y=Y, Qb=Qb, Q0=Q0, Q1=Q1, U0b=U0b, U1b=U1b, Dt=Dt, Db=Db, mu=mu, r2=r2, tauA=tauA,
               Z0=Z0, RHS1=RHS1, W=W, s=s, eta0=eta0, Phi=Phi, cA2=cA2, cB=cB, RHSB=RHSB, C0=C0, Cmax=Cmax,
               Mc=Mc, esub=esub, Eb=Eb, eps=eps, emin=emin, Kinit=Kinit, B0=B0, sol=sol, s0r=s0r,
               blocks=dict(A1=A1, Bidx=Bidx, A2=A2, A3=A3, last=last), prev=prev)
    return lev

# ---------------------------------------------------------------- lemma checks (numerical)
def check_level(lev, log=print):
    l, n, m = lev['l'], lev['prev']['n'], lev['m']
    res = {}
    Ml = lev['M']
    res['skew'] = all(Ml[i][j] == -Ml[j][i] for i in range(n + m) for j in range(n + m))
    res['size'] = (n + m == 2 * l * l + 7 * l - 6)
    Dt, Db, mu, r2 = lev['Dt'], lev['Db'], lev['mu'], lev['r2']
    # Lemma 20
    U0b, U1b, Qb, Mp = lev['U0b'], lev['U1b'], lev['Qb'], lev['prev']['M']
    res['L20_U0bCb=U0b'] = mm(U0b, Cb(l)) == U0b
    res['L20_U1b-U0b=MQb'] = sub(U1b, U0b) == mm(Mp, Qb)
    res['L20_RHS1'] = lev['RHS1'] == sub(mm(ones_col(n), row(Dt)), mm(Mp, Qb))
    res['L20_lead'] = (Dt[0] == mu[0] == r2[0] == lev['Z0'][0][0] == 0) and (Dt[1] == Db[0] == mu[1] == r2[1] == 1)
    res['L20_tauA0>=18'] = lev['tauA'][0] >= 18
    lhs = [a + c for a, c in zip(mv(T(Cinv(l)), [x + y for x, y in zip(Db, mu)]), [F(int(c == l)) for c in range(l + 1)])]
    res['L20_eq8'] = lhs == [x + y for x, y in zip(Db, U0b[0])]
    res['L20_int'] = is_int([Dt, Db, mu, r2]) and is_int(lev['Z0'])
    # Lemma 21
    Y, L, B, W, s = lev['Y'], lev['L'], lev['B'], lev['W'], lev['s']
    Zfull = add(lev['Z0'], mm(col(r2), row(s)))
    res['L21_TS(Zfull)=Zfull'] = Top(Sl(Zfull, [0] * (l + 1), l), l) == Zfull
    res['L21_colsum'] = [sum(Y[j][c] for j in range(m)) for c in range(l + 1)] == s
    res['L21_BY=RHS1'] = mm(B, Y) == lev['RHS1']
    res['L21_int'] = is_int([s]) and is_int(W) and lev['cA2'] >= 2
    res['L22_Yint'] = is_int(Y)
    # Lemma 23
    res['L23_shiftT'] = sub(mm(L, Y), mm(mm(T(L), Y), Cinv(l))) == W
    Pfull = mm(mm(T(Y), L), Y)
    res['L23_Pfull=S(Zfull)'] = Pfull == Sl(Zfull, [0] * (l + 1), l)
    # Lemma 24
    res['L24_strict_lower'] = all(L[i][j] == 0 for i in range(m) for j in range(m) if i <= j)
    res['L24_nonneg'] = all(L[i][j] >= 0 for i in range(m) for j in range(m))
    res['L24_subdiag>0'] = all(L[j + 1][j] > 0 for j in range(m - 1))
    bl = lev['blocks']
    act = [(bl['A1'], [0]), ([bl['last']], bl['A3']), (bl['Bidx'], bl['A1']), (bl['A2'], bl['Bidx']),
           (bl['A2'], bl['A1']), (bl['A3'], bl['A1']), (bl['A3'], bl['A2'])]
    res['L24_active_pos'] = all(L[i][j] > 0 for R, C in act for i in R for j in C)
    # Lemma 25
    Xc, Uc = lev['Xcum'], lev['Ucum']
    Dd = sub(Uc, mm(Ml, Xc))
    res['L25_U-MX_cols0..l'] = all(Dd[i][c] == 0 for i in range(n + m) for c in range(l + 1))
    res['L25_X0>=0,sum>=18'] = all(Xc[i][0] >= 0 for i in range(n + m)) and sum(Xc[i][0] for i in range(n + m)) >= 18
    res['L25_U0col=0,row0'] = all(Uc[i][0] == 0 for i in range(n + m)) and Uc[0][0] == 0 and Uc[0][1] == 1 and is_int([Uc[0]])
    res['L25_Xint'] = is_int(Xc)
    # Lemma 4(i)
    D = lev['D']
    res['L4_DM_int'] = is_int(scal(D, Ml)); res['L4_DU_int'] = is_int(scal(D, Uc))
    return res

def build(d, log=print):
    levs = [level1()]
    for l in range(2, d + 1):
        levs.append(next_level(levs[-1], log))
    return levs

def augment(lev):
    """Definition 3 with D = D_d and U0 = Ucum^(d) k0(d)_{*,d+1}. Returns integer-scaled data.
    Scale S = 4*D*n so that S*Uhat0 and S*M are integers (Lemma 4(i) assumed; asserted)."""
    l, M, n, D = lev['l'], lev['M'], lev['n'], lev['D']
    U0 = mv(lev['Ucum'], kvec(lev['k0'], l + 1))
    Gamma = floor(2 + max(max(F(0), -u) for u in U0))
    S = 4 * D * n
    Mi = [[x * S for x in r] for r in M]
    assert is_int(Mi)
    U0hS = [u * S + Gamma * S + (n - i) for i, u in enumerate(U0)]  # delta_pert*v_i*S = n-i (0-indexed)
    assert all(F(x).denominator == 1 for x in U0hS)
    Mi = [[int(x) for x in r] for r in Mi]; U0hS = [int(x) for x in U0hS]
    normS = max(max(abs(x) for r in Mi for x in r), max(abs(x) for x in U0hS))  # ||Maug||max * S
    return dict(U0=U0, Gamma=Gamma, S=S, Mi=Mi, U0hS=U0hS, normS=normS, n=n)

def aug_int_matrix(ag):
    """Full (n+1)x(n+1) integer matrix S*Maug (for the true two-player simulation)."""
    n = ag['n']
    A = [[0] + [-u for u in ag['U0hS']]]
    for i in range(n): A.append([ag['U0hS'][i]] + ag['Mi'][i])
    return A
