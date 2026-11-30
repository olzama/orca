import sys, re, gzip, json, glob
lemmas = [l.strip() for l in open(sys.argv[1]) if l.strip()]


def pl(w):
    if w.endswith('y') and w[-2] not in 'aeiou':
        return w[:-1] + 'ies'
    if re.search(r'(s|x|z|ch|sh)$', w):
        return w + 'es'
    return w + 's'


pats = {}
for l in lemmas:
    last = l.split()[-1]
    head = ' '.join(l.split()[:-1])
    p = re.escape(l)
    plf = re.escape((head + ' ' if head else '') + pl(last))
    pats[l] = (last[:4].lower(), re.compile(r'\b[Aa]n? ' + p + r'\b(?!-)'), re.compile(r'\b' + plf + r'\b'))
files = sorted(glob.glob('news-*.txt')) + ['wikipedia/wikipedia.txt.gz']
out = {l: {'a': [], 'pl': []} for l in lemmas}
for f in files:
    src = f.split('--')[0].split('/')[0]
    fh = gzip.open(f, 'rt', errors='ignore') if f.endswith('gz') else open(f, errors='ignore')
    for line in fh:
        low = line.lower()
        for l, (key, pa, pp) in pats.items():
            if key not in low:
                continue
            for k, pt in (('a', pa), ('pl', pp)):
                if len(out[l][k]) >= 40:
                    continue
                m = pt.search(line)
                if m:
                    s, e = max(0, m.start() - 70), min(len(line), m.end() + 70)
                    out[l][k].append(src + ': ' + line[s:m.start()] + '[[' + m.group() + ']]' + line[m.end():e].rstrip('\n'))
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=0)
