#!/usr/bin/env python3
"""Checks for the --per-item-disable patch on delph-in/ace main (roadmap O109, step 1).

Builds compared: main without the patch ("stock") and main with it ("patched"), both from
third_party/build/ace-upstream/, with ERG 2025 compiled by the stock main build.
  (a) without the flag: patched and stock produce byte-identical output on 300 dev sentences,
      first-best (-1) and 20-best (-n 20), MRS and derivation of every result in rank order;
  (b) with the flag: one patched process fed "#DISABLE <lexemes>" before each sentence gives,
      item by item, the same output as stock main run once per sentence with -L <lexemes>;
      the restrictions are Orca's chart-mode restrictions from saved tagger output (top 5, >= 0.001);
  (c) the restriction really changes between items;
  (d) review fixes (revision 2): every #DISABLE line is answered by one "NOTE: #DISABLE: ..." block
      (two empty lines after it, like any item), "#DISABLED ..." is an ordinary input, trailing tabs
      are trimmed, and the option is refused outside parsing mode.
In (b) and (c) the acknowledgement blocks are checked (one per #DISABLE line, in place) and then
dropped before the item-by-item comparison.
Usage: python3 check.py OUT.json
Environment: ACE_STOCK, ACE_PATCHED, ACE_DAT override the binaries and the grammar image.
"""
import json
import os
import pickle
import random
import subprocess
import sys
import time

ROOT = '/mnt/kesha/orca'
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
sys.path.insert(0, ROOT)
B = os.path.join(ROOT, 'third_party/build/ace-upstream')
STOCK = os.environ.get('ACE_STOCK', f'{B}/main-stock/ace')
PATCHED = os.environ.get('ACE_PATCHED', f'{B}/main-patched/ace')
DAT = os.environ.get('ACE_DAT', f'{B}/erg-2025-main.dat')
ACK = 'NOTE: #DISABLE: '
LIM = ['--timeout=60', '--max-chart-megabytes=6000', '--max-unpack-megabytes=7000']
MODES = {'first-best': ['-1'], 'n-best (20)': ['-n', '20']}   # console output: MRS and derivation per result, in rank order, no timings


def items_of(stdout, n):
    """Split ACE's console output into one string per input item (each ends with two empty lines)."""
    blocks, cur = [], []
    lines = stdout.split('\n')
    i = 0
    while i < len(lines):
        cur.append(lines[i])
        if lines[i] == '' and i + 1 < len(lines) and lines[i + 1] == '' and any(x.strip() for x in cur):
            blocks.append('\n'.join(cur).strip())
            cur = []
            i += 1
        i += 1
    if any(x.strip() for x in cur):
        blocks.append('\n'.join(cur).strip())
    return blocks


def run(binary, args, text):
    p = subprocess.run([binary, '-g', DAT] + args, input=text, capture_output=True, text=True)
    return p.stdout


def split_acks(blocks, n_items):
    """Blocks alternate: acknowledgement, item, acknowledgement, item, ...  Return the items
    and whether every directive got exactly one acknowledgement in its place."""
    acks = blocks[0::2]
    items = blocks[1::2]
    ok = len(acks) == n_items and all(a.startswith(ACK) and '\n' not in a for a in acks) \
        and not any(i.startswith(ACK) for i in items)
    return items, ok


def check_c():
    s = 'The dog barked.'
    steps = [('bark_v1', False), ('', True), ('bark_v1', False)]
    text = ''.join(f'#DISABLE {d}\n{s}\n' if d else f'#DISABLE\n{s}\n' for d, _ in steps)
    pat, acks_ok = split_acks(items_of(run(PATCHED, ['-1', '--per-item-disable'], text), 2 * len(steps)), len(steps))
    rows = []
    for (d, verb), p in zip(steps, pat):
        st = run(STOCK, ['-1'] + (['-L', d] if d else []), s + '\n').strip()
        rows.append({'disabled': d, 'has _bark_v_1': '_bark_v_1' in p, 'expected': verb, 'same as stock with -L': p == st})
    return {'items': rows, 'acknowledgements ok': acks_ok,
            'ok': acks_ok and all(r['has _bark_v_1'] == r['expected'] and r['same as stock with -L'] for r in rows)}


def check_d():
    s = 'The dog barked.'
    out = {}
    # "#DISABLED bark_v1" is not a directive: it is parsed as a sentence, and the restriction stays unset
    blocks = items_of(run(PATCHED, ['-1', '--per-item-disable'], f'#DISABLED bark_v1\n{s}\n'), 2)
    st = run(STOCK, ['-1'], f'#DISABLED bark_v1\n{s}\n')
    out['"#DISABLED ..." parsed as input, same as stock'] = len(blocks) == 2 and blocks == items_of(st, 2) \
        and blocks[0].startswith('SENT: #DISABLED')
    # trailing (and leading) tabs are trimmed: same as "#DISABLE bark_v1"
    a = run(PATCHED, ['-1', '--per-item-disable'], f'#DISABLE\tbark_v1\t\n{s}\n')
    b = run(PATCHED, ['-1', '--per-item-disable'], f'#DISABLE bark_v1\n{s}\n')
    out['tabs trimmed'] = a == b and '_bark_v_1' not in a
    # generation mode: the option is refused
    p = subprocess.run([PATCHED, '-g', DAT, '-e', '--per-item-disable'], input='', capture_output=True, text=True)
    out['refused in generation mode'] = p.returncode != 0 and 'only available in parsing mode' in p.stderr
    out['ok'] = all(out.values())
    return out


def main():
    import supertag_ace as S
    S._init(None)
    items = pickle.load(open(os.path.join(ROOT, 'data/bench/dev-debertav3large-tags.pkl'), 'rb'))['items']
    ids = sorted(i for i in items if items[i].get('top'))
    random.Random(20261124).shuffle(ids)
    ids = ids[:300]
    sents = [' '.join(items[i]['text'].split()) for i in ids]
    dis = [' '.join(sorted(S.allowed_and_disabled(items[i], 5, 0.001)[1])) for i in ids]
    res = {'sentences': len(ids), 'stock': STOCK, 'patched': PATCHED, 'grammar image': DAT}

    # (a) no flag: byte-identical output
    a = {}
    for m, args in MODES.items():
        text = '\n'.join(sents) + '\n'
        t0 = time.time(); so = run(STOCK, args + LIM, text); ts = time.time() - t0
        t0 = time.time(); po = run(PATCHED, args + LIM, text); tp = time.time() - t0
        a[m] = {'identical': so == po, 'bytes': len(so), 'stock seconds': ts, 'patched seconds': tp}
    res['(a) without the flag'] = a

    # (b) with the flag vs stock with -L per sentence
    b = {}
    for m, args in MODES.items():
        t0 = time.time()
        stock = [run(STOCK, args + LIM + (['-L', d] if d else []), s + '\n').strip() for s, d in zip(sents, dis)]
        ts = time.time() - t0
        text = ''.join(f'#DISABLE {d}\n{s}\n' for s, d in zip(sents, dis))
        t0 = time.time(); po = run(PATCHED, args + LIM + ['--per-item-disable'], text); tp = time.time() - t0
        pat, acks_ok = split_acks(items_of(po, 2 * len(sents)), len(sents))
        diff = [ids[i] for i in range(len(sents)) if i >= len(pat) or pat[i] != stock[i]]
        b[m] = {'items compared': len(sents), 'patched items': len(pat), 'acknowledgements ok': acks_ok,
                'identical': len(sents) - len(diff),
                'differ': diff[:20], 'stock seconds (one run per sentence)': ts, 'patched seconds (one process)': tp,
                'ms per sentence stock': 1000 * ts / len(sents), 'ms per sentence patched': 1000 * tp / len(sents)}
    res['(b) with the flag'] = b

    # (c) the restriction changes between items: the same sentence with and without bark_v1 disabled;
    # each item must equal stock ACE run once with the same -L, and _bark_v_1 must vanish and come back
    res['(c) restriction changes'] = check_c()
    res['(d) review fixes'] = check_d()
    json.dump(res, open(sys.argv[1], 'w'), indent=1)
    print(json.dumps({k: v for k, v in res.items()}, indent=1)[:3000])


if __name__ == '__main__':
    main()
