#!/usr/bin/env python3
"""ACE's n best readings (MRS, derivation, score) for sentences in a JSON lines file (roadmap O90: is ACE's
first reading the best one out of domain?).

Input lines: {"id", "sentence", ...}; output lines: the input fields plus "readings": [{"mrs", "derivation",
"score"}] in ACE's order, and "error". Resumable: ids already in the output are skipped. Several ACE
processes run in parallel, each with its own memory and time limit.

    ace_nbest.py --input S.jsonl --out N.jsonl [--n 30] [--workers 16] [--memory 6000] [--timeout 60]
                 [--ace PATH] [--grammar erg-2025.dat]
"""
import argparse
import concurrent.futures
import json
import os
import subprocess
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')


def main():
    from delphin import ace
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--n', type=int, default=30)
    ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--memory', type=int, default=6000, help='megabytes for chart and for unpacking')
    ap.add_argument('--timeout', type=int, default=60)
    ap.add_argument('--ace', default=os.environ.get('ORCA_ACE', '/home/olga/delphin/tools/ACE/ace-0.9.34/ace'))
    ap.add_argument('--grammar', default=os.path.join(ROOT, 'data/ace/erg-2025.dat'))
    a = ap.parse_args()
    done = set()
    if os.path.exists(a.out):
        done = {json.loads(l)['id'] for l in open(a.out)}
    todo = [r for r in map(json.loads, open(a.input)) if r['id'] not in done]
    print(len(todo), 'to parse', flush=True)
    local = threading.local()
    lock = threading.Lock()

    def parser():
        if not hasattr(local, 'p'):
            args = ['-n', str(a.n), f'--timeout={a.timeout}', f'--max-chart-megabytes={a.memory}',
                    f'--max-unpack-megabytes={a.memory}']
            local.p = ace.ACEParser(a.grammar, executable=a.ace, cmdargs=args, stderr=subprocess.DEVNULL)
        return local.p

    def one(r):
        try:
            res = parser().interact(r['sentence'])
            rs = [{'mrs': x.get('mrs'), 'derivation': x.get('derivation'), 'score': x.get('score')} for x in res.results()]
            return dict(r, readings=rs, error=res.get('error') or '')
        except Exception as e:
            try:
                local.p.close()
            except Exception:
                pass
            if hasattr(local, 'p'):
                del local.p
            return dict(r, readings=[], error=f'{type(e).__name__}: {e}'[:300])

    with open(a.out, 'a', encoding='utf-8') as f, concurrent.futures.ThreadPoolExecutor(a.workers) as ex:
        for n, out in enumerate(ex.map(one, todo), 1):
            with lock:
                f.write(json.dumps(out, ensure_ascii=False) + '\n')
                f.flush()
            if n % 50 == 0:
                print(n, 'done', flush=True)
    print('finished', flush=True)


if __name__ == '__main__':
    main()
