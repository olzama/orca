import json, sys
from delphin import derivation


def walk(n):
    yield n
    for d in getattr(n, 'daughters', []) or []:
        yield from walk(d)


def spans(dstr):
    t = derivation.from_string(dstr)
    return [' '.join(x.form for x in n.terminals()) for n in walk(t) if getattr(n, 'entity', '') == 'n_aj-def_c']


if sys.argv[1] == 'dev':
    a = {json.loads(l)['id']: json.loads(l) for l in open('dev200.release.jsonl')}
    b = {json.loads(l)['id']: json.loads(l) for l in open('dev200.t3b.jsonl')}
    txt = dict(l.rstrip('\n').split('\t') for l in open('dev200.tsv'))
    for i in b:
        if b[i]['derivation'] and 'n_aj-def_c' in b[i]['derivation']:
            print(i, spans(b[i]['derivation']), '|', txt[i][:120])
    for i in a:
        if a[i]['mrs'] and not b[i]['mrs']:
            print('LOST', i, a[i]['time'], b[i]['time'], '|', txt[i][:100])
else:
    blocks = open('t3-best.txt').read().split('SENT: ')[1:]
    for blk in blocks:
        lines = blk.split('\n')
        d = [l.split(' ;  ', 1)[1] for l in lines if ' ;  ' in l]
        if d:
            print(spans(d[0]), '||', lines[0][:100])
