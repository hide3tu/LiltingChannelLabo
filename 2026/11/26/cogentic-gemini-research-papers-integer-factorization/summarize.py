"""Summarize results/report_d{d}.json + results/d{d}.jsonl into compact tables."""
import json, math, sys
for d in map(int, sys.argv[1:]):
    r = json.load(open('results/report_d%d.json' % d))
    pts = [json.loads(l) for l in open('results/d%d.jsonl' % d)]
    lk = r['log10_kappa_d']
    marg = min(math.log10(p['gap']) - (lk - math.log10(p['T']) / (d + 1)) for p in pts)
    print('== d=%d  n_d=%d skew=%s inrange=%s lemmas=%s' % (d, r['n_d'], r['skew'], r['entries_in_[-1,1]'], r['lemma_checks_all_pass']))
    print(' log10 ||Maug||=%.3f  log10 k0=%s  log10 T0=%.3f  log10 kappa=%.3f ctime=%s' % (r['log10_normMaug'], r['k0'], r['log10_T0'], lk, r['ctime']))
    print(' event: runs=%d tau=%.3e ties=%d time=%ss  rps cps=%s s1 starts ok=%s' % (r['event_runs'], r['event_tau_reached'], r['event_ties'], r['event_s'], r['rps_cycle_checkpoints'], r['s1_run_starts_match_9K2-11']))
    print(' two-player: T=%d ties=%d i==j=%s match=%s gapmatch=%s time=%ss' % (r['two_player_T'], r['two_player_ties_t>=2'], r['two_player_i_eq_j_all'], r['two_player_matches_single_player'], r['two_player_gap_equals_event_gap'], r['two_player_s']))
    print(' gap table (T, gap, gap*T^(1/(d+1))):'); [print('   ', x) for x in r['event_gap_table']]
    print(' slopes:', r['event_slopes'])
    print(' min over samples log10(gap / (kappa T^-1/(d+1))) = %.2f' % marg)
    print(' formula gap>=bound all:', r['formula_gap>=bound_all'], ' L5 ineq:', r['formula_L5_ineq_all'], ' L26:', r['L26_y_ge1_k0-1_k0'])
    f = r['formula_lemma30']
    for x in f[::max(1, len(f)//10)] + [f[-1]]:
        print('   K/k0=%.1e log10T=%.2f log10gap=%.2f log10(gap*T^a)=%.3f' % (x['K_over_k0'], x['log10_T'], x['log10_gap'], x['log10_gapT_alpha']))
    print(' formula slopes (log10T, slope):', r['formula_local_slopes'][-6:])
    for w in r['stitched_windows']:
        print('  win', w['kind'], 'runs', w['runs'], 'ties', w['ties'], 'cps', w['all_cp_match'], [(c['level'], c['order_ok'], c['lengths_eq_Yk']) for c in w['cascades']])
    print(' phaseA samples', r['phaseA_samples'], 'total_s', r['total_s'])
