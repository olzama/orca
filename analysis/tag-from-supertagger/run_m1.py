"""Parse the M1 sentences (m1.jsonl) in replay mode, with or without --tag-from-supertagger.

Usage: run_m1.py OUT.jsonl [--tag-from-supertagger[=always|retry] [--retag-exclude=NNP,NNPS]]
Each output record: set, id, sentence, word, type, TnT tag, outcome, analysis (bool), entries, mrs."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
sys.path.insert(0, ROOT)
from orca_parse import Parser  # noqa: E402

out_path = sys.argv[1]
on = next((a.split('=', 1)[1] if '=' in a else 'always' for a in sys.argv[2:] if a.startswith('--tag-from-supertagger')), None)
exclude = [a.split('=', 1)[1].split(',') for a in sys.argv[2:] if a.startswith('--retag-exclude=')]
p = Parser(mode='replay', fragments=False, tag_from_supertagger=on, retag_exclude=exclude[0] if exclude else ())
p.parse('The dog barked.')
with open(out_path, 'w') as out:
    for line in open(os.path.join(HERE, 'm1.jsonl')):
        x = json.loads(line)
        r = p.parse(x['sentence'], x['id'])
        m = r.pop('_mrs_obj', None)
        out.write(json.dumps({**x, 'outcome': r.get('outcome'), 'analysis': m is not None,
                              'entries': (r.get('labels') or {}).get('entries'),
                              'forms': (r.get('labels') or {}).get('forms'),
                              'mrs': r.get('mrs')}, ensure_ascii=False) + '\n')
        out.flush()
