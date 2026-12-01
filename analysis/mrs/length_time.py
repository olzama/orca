#!/usr/bin/env python3
"""Replay and chart-mode time by sentence length on Redwoods dev (logs/length-time.sh; per-sentence step times
recorded by orca_parse.py --eval since e53d050).

Per length band (tokens): median and 90th percentile of seconds per sentence for each step and in all, replays per
sentence; and log-log slopes of time against tokens (least squares on log seconds vs log tokens): replay with repair
on all sentences, the sentences accepted at the first replay (no repair), and chart mode's chart step.

    length_time.py analysis/mrs/dev-length-time-replay.json analysis/mrs/dev-length-time-chart.json OUT.json
"""
import json
import math
import statistics
import sys

BANDS = [('under 10', 0, 9), ('10-19', 10, 19), ('20-29', 20, 29), ('30+', 30, 10**6)]


def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))] if xs else None


def slope(pairs):
    pts = [(math.log(n), math.log(t)) for n, t in pairs if n > 0 and t > 0]
    mx, my = statistics.fmean(p[0] for p in pts), statistics.fmean(p[1] for p in pts)
    return round(sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x, _ in pts), 2), len(pts)


def table(recs, steps):
    out = {}
    for name, lo, hi in BANDS:
        rs = [r for r in recs if lo <= r['tokens'] <= hi]
        row = {'sentences': len(rs)}
        for s in steps + ['total']:
            xs = [sum(r['seconds'].values()) if s == 'total' else r['seconds'].get(s, 0.0) for r in rs]
            row[s] = {'median': round(q(xs, .5), 4), 'p90': round(q(xs, .9), 4)}
        reps = [r['replays'] for r in rs if r.get('replays') is not None]
        if reps:
            row['replays'] = {'median': q(reps, .5), 'p90': q(reps, .9), 'mean': round(statistics.fmean(reps), 1)}
        out[name] = row
    return out


def main(rp, cp, outp):
    R, C = json.load(open(rp)), json.load(open(cp))
    rr, cr = R['records'], C['records']
    rsteps = sorted({k for r in rr for k in r['seconds']})
    csteps = sorted({k for r in cr for k in r['seconds']})
    core = [k for k in rsteps if k not in ('tokens', 'tag', 'mrs')]       # the replay/repair step(s)
    first = [r for r in rr if r.get('replays') == 1]
    out = {
        'replay': {'steps': rsteps, 'by band': table(rr, rsteps), 'sentences per second': R['sentences per second']},
        'chart': {'steps': csteps, 'by band': table(cr, csteps), 'sentences per second': C['sentences per second']},
        'log-log slope of seconds against tokens': {
            'replay step, all sentences (with repair)': slope([(r['tokens'], sum(r['seconds'].get(k, 0.0) for k in core)) for r in rr]),
            'replay step, accepted at the first replay': slope([(r['tokens'], sum(r['seconds'].get(k, 0.0) for k in core)) for r in first]),
            'replay, whole sentence': slope([(r['tokens'], sum(r['seconds'].values())) for r in rr]),
            'chart mode, chart step': slope([(r['tokens'], r['seconds'].get('chart', 0)) for r in cr]),
            'chart mode, whole sentence': slope([(r['tokens'], sum(r['seconds'].values())) for r in cr]),
        },
        'note': 'slopes are [slope, sentences]; 1 = linear in tokens, 2 = quadratic',
    }
    json.dump(out, open(outp, 'w'), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:4])
