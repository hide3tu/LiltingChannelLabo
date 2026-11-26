"""Exact event-driven (run-length) single-player FP on the bootstrapped core (Definition 2 + Lemma 3),
integer-scaled by S = 4*D_d*n so that the tie-breaking perturbation delta_pert*v_pert is integral.
Within a run of strategy p, U_p is constant and U_q moves linearly, so the run length is
min_q ceil((U_p-U_q)/c_q) over c_q = M[q][p] > 0 -- no approximation. Ties (non-singleton argmax)
are checked exactly at every run boundary; inside a run the argmax is provably unique (see report).
Also contains a direct step-by-step two-player simulator (Definition 1) for cross-checking."""
from construct import *

class Core:
    def __init__(self, ag):
        self.Mi = ag['Mi']; self.n = ag['n']; self.U0 = ag['U0hS']; self.normS = ag['normS']
        self.cols = [[self.Mi[i][j] for i in range(self.n)] for j in range(self.n)]
        self.pos = [[i for i in range(self.n) if self.cols[j][i] > 0] for j in range(self.n)]

    def utility(self, X):
        return [u + sum(self.Mi[i][j] * X[j] for j in range(self.n) if X[j]) for i, u in enumerate(self.U0)]

    def run(self, X, max_runs=10**9, tau_stop=None, on_run=None, checkpoints=None):
        """Simulate from cumulative core counts X (list of ints). Returns dict.
        on_run(p, tau_start, length, Up) is called for every run. checkpoints: sorted list of
        (tau, X_expected or None, tag); at each tau we compare X exactly (and record max U)."""
        n = self.n
        X = list(X); tau = sum(X)
        U = self.utility(X)
        mx = max(U); I = [i for i in range(n) if U[i] == mx]
        ties = []
        if len(I) > 1: ties.append((tau, I))
        p = I[0]
        cps = list(checkpoints or []); ci = 0; cpres = []
        runs = 0
        while runs < max_runs:
            Up = U[p]; c = self.cols[p]
            best = None
            # exact candidates; skip hopeless ones by bit length first
            cand = sorted(self.pos[p], key=lambda q: (Up - U[q]).bit_length() - c[q].bit_length())
            for q in cand:
                num = Up - U[q]
                if best is not None and num.bit_length() - c[q].bit_length() - 1 > best.bit_length():
                    break
                sq = -((-num) // c[q])  # ceil
                if sq < 1: sq = 1
                if best is None or sq < best: best = sq
            if best is None:
                raise RuntimeError('no competitor: run would be infinite (p=%d)' % p)
            L = best
            if tau_stop is not None and tau + L > tau_stop:
                L = tau_stop - tau
            # checkpoints inside this run
            while ci < len(cps) and cps[ci][0] <= tau + L:
                t_c, Xe, tag = cps[ci]
                Xc = list(X); Xc[p] += t_c - tau
                cpres.append(dict(tau=t_c, tag=tag, match=(Xe is None or Xc == Xe), maxU=Up, p=p))
                ci += 1
            if on_run: on_run(p, tau, L, Up)
            for i in range(n): U[i] += L * c[i]
            X[p] += L; tau += L; runs += 1
            if tau_stop is not None and tau >= tau_stop: break
            mx = max(U); I = [i for i in range(n) if U[i] == mx]
            if len(I) > 1: ties.append((tau, I))
            p = I[0]
        return dict(X=X, tau=tau, U=U, ties=ties, runs=runs, checkpoints=cpres)

def two_player(A, T, sample_T, check_ties=True):
    """Definition 1 verbatim on the integer matrix A (= S*Maug). Returns plays, ties, {T: (maxAY - minATX)}."""
    n, m = len(A), len(A[0])
    cols = [[A[i][j] for i in range(n)] for j in range(m)]
    AY = [0] * n; ATX = [0] * m
    ties = []; plays = []; samp = {}; ss = set(sample_T)
    for t in range(1, T + 1):
        mx = max(AY); mn = min(ATX)
        I = [i for i in range(n) if AY[i] == mx]; J = [j for j in range(m) if ATX[j] == mn]
        if check_ties and t >= 2 and (len(I) > 1 or len(J) > 1): ties.append((t, I, J))
        i, j = I[0], J[0]
        c = cols[j]; r = A[i]
        AY = [a + b for a, b in zip(AY, c)]
        ATX = [a + b for a, b in zip(ATX, r)]
        plays.append((i, j))
        if t in ss: samp[t] = max(AY) - min(ATX)
    return plays, ties, samp

def embed(levs, path):
    """Cumulative core counts X° (relative to the start U0^(d) = U^(d)(k0(d))) at hierarchical position
    path = [k_d, K_{d-1}, ..., K_j]: start of macro-cycle k_d of M_d; then (inside its Phase A) start of
    macro-cycle K_{d-1} of the inner copy of M_{d-1}; etc. Uses Xcum^(l) (Def. 13 / Lemma 30)."""
    d = len(levs)
    X = [F(0)] * levs[-1]['n']
    for depth, K in enumerate(path):
        lev = levs[d - 1 - depth]; l = lev['l']
        v = [a - c for a, c in zip(kvec(K, l + 1), kvec(lev['k0'], l + 1))]
        Xr = mv(lev['Xcum'], v)
        for i, x in enumerate(Xr): X[i] += x
    assert all(x.denominator == 1 and x >= 0 for x in X)
    return [int(x) for x in X]
