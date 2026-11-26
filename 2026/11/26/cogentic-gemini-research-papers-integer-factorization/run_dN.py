"""Build A_d (Defs 3-13), then:
 (1) structural checks;
 (2) true two-player simultaneous FP (Def. 1) for T2 rounds: ties for both players, agreement with (3);
 (3) exact event-driven single-player FP from round 1 for R runs: ties, gap at log-spaced T
     (results/d{d}.jsonl), inner RPS cycle starts vs. prediction, slopes;
 (4) paper constants T0(d), kappa_d, and the Lemma-30 formula values of gap at T_K (NOT simulated);
 (5) 'stitched' exact windows started from the paper-predicted state at chosen hierarchical positions
     (Phase-A interior samples, Phase-A -> Phase-B handoffs and full Phase-B cascades at every level).
usage: python3 run_dN.py d R T2"""
import sys, json, time, random, math
from sim_event import *

d = int(sys.argv[1]); R = int(sys.argv[2]); T2 = int(sys.argv[3])
rep = {'d': d}
t0 = time.time()
levs = build(d); top = levs[-1]
chk = {l: check_level(lv) for l, lv in ((lv['l'], lv) for lv in levs[1:])}
ag = augment(top); core = Core(ag); A = aug_int_matrix(ag); nA = len(A); S = ag['S']; normS = ag['normS']
rep['build_s'] = round(time.time() - t0, 2)
rep['n_d'] = nA; rep['n_d_formula'] = 2 * d * d + 7 * d - 5
rep['skew'] = all(A[i][j] == -A[j][i] for i in range(nA) for j in range(nA))
rep['entries_in_[-1,1]'] = max(abs(x) for r in A for x in r) == normS
rep['lemma_checks_all_pass'] = {l: all(c.values()) for l, c in chk.items()}
rep['log10_normMaug'] = lg10(F(normS, S))
rep['log10_Gamma'] = lg10(ag['Gamma'])
rep['k0'] = {lv['l']: lg10(lv['k0']) for lv in levs}
print(json.dumps(rep), flush=True)

def gap_from(maxUS, T): return F(2 * maxUS, T * normS)

# ------------------------------------------------ (3) event-driven single-player from round 1
samples = sorted(set(int(round(10 ** (e / 8))) for e in range(0, 8 * 20)))  # log-spaced T
samp_tau = [T - 1 for T in samples if T >= 1]
gaps = {}; s1starts = []
si = [0]
def on_run(p, tau, L, Up):
    while si[0] < len(samp_tau) and samp_tau[si[0]] < tau: si[0] += 1
    while si[0] < len(samp_tau) and samp_tau[si[0]] <= tau + L - 1:
        tt = samp_tau[si[0]]; gaps[tt + 1] = gap_from(Up, tt + 1); si[0] += 1
    if p == 0: s1starts.append(tau)
inner_path = [lv['k0'] for lv in levs[1:][::-1]]
Kmax_cp = int(math.isqrt(R * R // 9)) + 5
cps = []
for K in list(range(2, 200)) + [int(10 ** (e / 4)) for e in range(9, 4 * 16)]:
    if K < Kmax_cp: Xe = embed(levs, inner_path + [K]); cps.append((sum(Xe), Xe, K))
cps = sorted({c[0]: c for c in cps}.values())
t1 = time.time()
r = core.run([0] * core.n, max_runs=R, on_run=on_run, checkpoints=cps)
rep['event_runs'] = r['runs']; rep['event_tau_reached'] = r['tau']; rep['event_s'] = round(time.time() - t1, 1)
rep['event_ties'] = len(r['ties']); rep['event_ties_first'] = r['ties'][:5]
rep['rps_cycle_checkpoints'] = [len(r['checkpoints']), all(c['match'] for c in r['checkpoints'])]
# Strategy-1 run starts: predicted at core tau = 9K^2 - 11 (K>=2), i.e. two-player round 9K^2 - 9
pred = [9 * K * K - 11 for K in range(2, 2 + len(s1starts) - 1)]
rep['s1_run_starts_match_9K2-11'] = s1starts[1:] == pred[:len(s1starts) - 1]
rep['s1_first'] = s1starts[:6]
with open('results/d%d.jsonl' % d, 'w') as f:
    for T in sorted(gaps):
        f.write(json.dumps({'d': d, 'T': T, 'gap': float(gaps[T]), 'source': 'exact_event_sim'}) + '\n')
def slope(pts):
    xs = [math.log(t) for t, g in pts]; ys = [math.log(float(g)) for t, g in pts]
    k = len(xs); mx = sum(xs) / k; my = sum(ys) / k
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
Ts = sorted(gaps)
wins = []
for lo in range(2, 20, 2):
    pts = [(t, gaps[t]) for t in Ts if 10 ** lo <= t < 10 ** (lo + 2)]
    if len(pts) >= 4: wins.append(('1e%d-1e%d' % (lo, lo + 2), round(slope(pts), 5)))
rep['event_slopes'] = wins
sel = [Ts[int(i * (len(Ts) - 1) / 7)] for i in range(8)]
rep['event_gap_table'] = [(T, '%.6e' % float(gaps[T]), '%.6e' % (float(gaps[T]) * T ** (1 / (d + 1)))) for T in sel]
print(json.dumps({k: rep[k] for k in rep if k.startswith('event') or k.startswith('rps') or k.startswith('s1')}), flush=True)

# ------------------------------------------------ (2) true two-player simulation
t2 = time.time()
plays, ties2, samp2 = two_player(A, T2, [T for T in samples if T <= T2])
rep['two_player_T'] = T2; rep['two_player_s'] = round(time.time() - t2, 1)
rep['two_player_ties_t>=2'] = len(ties2); rep['two_player_round1'] = plays[0]
rep['two_player_i_eq_j_all'] = all(i == j for i, j in plays)
seq = []
def rec(p, tau, L, Up): seq.extend([p] * L)
core.run([0] * core.n, tau_stop=T2 - 1, on_run=rec)
rep['two_player_matches_single_player'] = [i for i, j in plays[1:]] == [p + 1 for p in seq[:T2 - 1]]
rep['two_player_gap_equals_event_gap'] = all(F(samp2[T], T * normS) == gaps[T] for T in samp2)
print(json.dumps({k: rep[k] for k in rep if k.startswith('two')}), flush=True)

# ------------------------------------------------ (4) paper constants and Lemma-30 formula values
ctime = sum(top['Xcum'][i][0] for i in range(top['n']))
k0 = top['k0']; Kmin = max(k0, d + 2)
def TK(K): return 1 + sum(mv(top['Xcum'], [a - c for a, c in zip(kvec(K, d + 1), kvec(k0, d + 1))]))
T0 = TK(Kmin + 1)
log10_kappa = -(d * math.log10(2) + math.log10(math.factorial(d)) + lg10(F(normS, S)) + d / (d + 1) * lg10(2 * ctime))
rep['ctime'] = str(ctime); rep['log10_T0'] = lg10(T0); rep['log10_kappa_d'] = log10_kappa
form = []
Emax = int((lg10(ag['Gamma']) + 0) / d - lg10(k0)) + 8
for f in [None] + [F(c) * F(10) ** e for e in range(-1, Emax) for c in (1, 3)]:
    K = k0 + 1 if f is None else k0 + int(f * k0)
    t = TK(K)
    U1 = mv([top['Ucum'][0]], kvec(K, d + 1))[0]
    maxUS = (U1 + ag['Gamma']) * S + ag['n']
    g = gap_from(maxUS, t)
    form.append(dict(K_over_k0=float(F(K, k0)), log10_T=lg10(t), log10_gap=lg10(g),
                     log10_gapT_alpha=lg10(g) + lg10(t) / (d + 1), log10_bound=log10_kappa - lg10(t) / (d + 1),
                     L5_time=(TK(K + 1) <= 2 * ctime * b(d + 1, 0, K + 1)), L5_util=(F(maxUS, S) >= b(d, 0, K) / 2)))
rep['formula_lemma30'] = form
rep['formula_gap>=bound_all'] = all(x['log10_gap'] >= x['log10_bound'] for x in form)
rep['formula_L5_ineq_all'] = all(x['L5_time'] and x['L5_util'] for x in form)
rep['L26_y_ge1_k0-1_k0'] = {lv['l']: all(min(mv(lv['Y'], kvec(kk, lv['l']))) >= 1 for kk in (lv['k0'] - 1, lv['k0'])) for lv in levs[1:]}
fs = [(form[i]['log10_T'], form[i]['log10_gap']) for i in range(len(form))]
rep['formula_local_slopes'] = [(round(fs[i][0], 2), round((fs[i + 1][1] - fs[i][1]) / (fs[i + 1][0] - fs[i][0]), 4)) for i in range(len(fs) - 1)][-12:]
print(json.dumps({k: rep[k] for k in ('ctime', 'log10_T0', 'log10_kappa_d', 'formula_local_slopes', 'formula_gap>=bound_all', 'formula_L5_ineq_all', 'L26_y_ge1_k0-1_k0')}), flush=True)

# ------------------------------------------------ (5) stitched windows
offs = {}  # core index ranges of helpers per level
for lv in levs[1:]: offs[lv['l']] = (lv['prev']['n'], lv['n'])
def level_of(p):
    for l, (a, b_) in offs.items():
        if a <= p < b_: return l
    return 1
def ycount(lv, K): return [int(x) for x in mv(lv['Y'], kvec(K, lv['l']))]
def window(path, n_after_rps=3, extra=None):
    """Start at embed(path) with the innermost index chosen so that the chain is at the end of every
    enclosing Phase A; simulate through all Phase-B cascades into the next top-level macro-cycle."""
    Xs = embed(levs, path)
    # predicted checkpoints: next positions after the innermost cycle, climbing the hierarchy
    cps = []
    p = list(path)
    while True:
        depth = len(p) - 1
        lv = levs[d - 1 - depth]
        nxt = p[:-1] + [p[-1] + 1]
        if depth > 0:
            parent = levs[d - depth]
            if nxt[-1] == p[-2] + parent['B0']:  # inner reached end of parent Phase A (minus 2 steps)
                Xe = embed(levs, nxt); cps.append((sum(Xe), Xe, 'endA-2 L%d' % parent['l']))
                Xe2 = list(Xe); Xe2[0] += 2; cps.append((sum(Xe2), Xe2, 'endA L%d' % parent['l']))
                p = p[:-1]; continue
        Xe = embed(levs, nxt); cps.append((sum(Xe), Xe, 'start L%d K+1' % lv['l']))
        break
    # then descend into the new macro-cycle: inner indices at their k0, RPS cycles 2..n_after_rps
    base = p[:-1] + [p[-1] + 1]
    for K in range(2, n_after_rps + 1):
        pp = base + [lv_['k0'] for lv_ in levs[1:len(levs) - len(base)][::-1]] + [K]
        Xe = embed(levs, pp); cps.append((sum(Xe), Xe, 'rps %d after' % K))
    cps.sort()
    runs = []
    def rec(p_, tau, L, Up): runs.append((p_, tau, L))
    rr = core.run(Xs, tau_stop=cps[-1][0], on_run=rec, checkpoints=cps)
    # Phase-B cascades: maximal blocks of consecutive helper runs of one level
    casc = []; i = 0
    while i < len(runs):
        l = level_of(runs[i][0])
        if l >= 2:
            j = i
            while j < len(runs) and level_of(runs[j][0]) == l: j += 1
            casc.append((l, [(runs[q][0] - offs[l][0], runs[q][2]) for q in range(i, j)], runs[i][1]))
            i = j
        else: i += 1
    # expected cascade for each level: helpers 0..m-1 in order with lengths y(K) where K is that level's cycle
    cas_ok = []
    for l, seqh, tstart in casc:
        lv = levs[l - 1]; m = lv['m']
        okorder = [h for h, _ in seqh] == list(range(m))
        # which macro-cycle K of level l ended here: find from path
        depth = d - l; Kl = path[depth] if depth < len(path) else None
        okl = Kl is not None and [L for _, L in seqh] == ycount(lv, Kl)
        cas_ok.append(dict(level=l, order_ok=okorder, lengths_eq_Yk=okl, n_runs=len(seqh), log10_len_helper0=lg10(seqh[0][1])))
    return dict(path_log10=[round(lg10(x), 3) for x in path], runs=rr['runs'], ties=len(rr['ties']),
                checkpoints=[(c['tag'], c['match']) for c in rr['checkpoints']], all_cp_match=all(c['match'] for c in rr['checkpoints']),
                cascades=cas_ok)

def chain(ktop):
    p = [ktop]
    for lv in levs[1:][::-1]:  # level d, d-1, ..., 2 : inner index = outer + B0(level) - 1
        p.append(p[-1] + lv['B0'] - 1)
    return p
wins = []
t5 = time.time()
for mult in [0, 1, k0, 10 * k0, 10 ** 6 * k0]:
    wins.append(dict(kind='end-of-PhaseA chain, k=k0+%s' % ('10^%.2f' % lg10(mult) if mult > 9 else mult), **window(chain(k0 + mult))))
# intermediate-level Phase-B windows (d>=3): top cycle k0, level-(d-1) cycle K in the middle of top Phase A
if d >= 3:
    for K in [levs[-2]['k0'], levs[-2]['k0'] + 7, top['B0'] // 2 + k0]:
        p = [k0, K]
        for lv in levs[1:-1][::-1]: p.append(p[-1] + lv['B0'] - 1)
        wins.append(dict(kind='inner L%d Phase-B window, K=%s' % (d - 1, '10^%.3f' % lg10(K)), **window(p)))
rep['stitched_windows'] = wins
# sampled Phase-A interior windows (one innermost RPS cycle each, random positions in all enclosing Phase A's)
random.seed(12345)
nsamp = 400 if d <= 3 else 150
bad = 0; tot = 0; tie_tot = 0
for _ in range(nsamp):
    ktop = k0 + random.choice([0, 1, random.randrange(k0), random.randrange(10 ** 6 * k0)])
    p = [ktop]
    for lv in levs[1:][::-1]:
        lo = lv['Kinit']; hi = p[-1] + lv['B0'] - 1  # inner cycles available in this Phase A: Kinit..k+B0-1
        p.append(random.choice([lo, lo + 1, hi - 1, random.randrange(lo, hi)]))
    Xs = embed(levs, p); Xe = embed(levs, p[:-1] + [p[-1] + 1])
    rr = core.run(Xs, tau_stop=sum(Xe), checkpoints=[(sum(Xe), Xe, 'next')])
    tot += 1; bad += (not rr['checkpoints'][0]['match']); tie_tot += len(rr['ties'])
rep['phaseA_samples'] = dict(n=tot, mismatches=bad, ties=tie_tot)
rep['stitched_s'] = round(time.time() - t5, 1)
for w in wins: print(json.dumps(w))
print(json.dumps({'phaseA_samples': rep['phaseA_samples'], 'stitched_s': rep['stitched_s']}))
rep['total_s'] = round(time.time() - t0, 1)
json.dump(rep, open('results/report_d%d.json' % d, 'w'), indent=1, default=str)
print('total %.1fs' % rep['total_s'])
