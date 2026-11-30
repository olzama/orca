# O116: plain-English explanation of the semantic difference for every item of the review set, fetched in advance
# (same code path as Kelp's "explain" button, with the grammar's definitions of differing predicates;
# kept in kelp-review.explanations.json next to the set). Usage: kelp-explain-ahead.py [ID ...]
import concurrent.futures, sys
sys.path.insert(0, '.')
from kelp.review import Review
from kelp.explain import ask, choose
from kelp.docs import Lookup
provider = choose('claude-cli')
r = Review('analysis/review-groups/dev/kelp-review.jsonl', False, None, lambda text: ask(provider, None, text))
r.lookup = Lookup('data/erg/2025')
todo = sys.argv[1:] or [it['id'] for it in r.items if it['id'] not in r.explained]
print(len(todo), 'to explain', flush=True)
def one(i):
    try:
        return i, r.explain_item(i)
    except Exception as e:
        return i, f'failed: {e}'[:200]
with concurrent.futures.ThreadPoolExecutor(4) as ex:
    for n, (i, s) in enumerate(ex.map(one, todo), 1):
        print(n, i, s, flush=True)
print('EXPLAIN DONE', flush=True)
