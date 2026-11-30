"""Orca's token mapping (roadmap O101 phase 2, orca/tokenmap.py).

The expectations are ACE 0.9.34's final token charts (-vv) with the 2025 ERG for these
sentences. The full comparison is scripts/compare_token_mapping.py."""
import os
import re
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, ROOT)
ERG = os.environ.get('ORCA_ERG', os.path.join(ROOT, 'data/erg/2025'))
pytestmark = pytest.mark.skipif(not os.path.exists(os.path.join(ERG, 'english.tdl')), reason='needs ERG 2025')


@pytest.fixture(scope='module')
def native():
    from orca.preprocess import Preprocessor
    from orca.tfs.fast import FastGrammar
    from orca.tfs.grammar import Grammar
    from orca.tokenmap import TokenMapper, native_token_chart
    fg = FastGrammar(Grammar(os.path.join(ERG, 'english.tdl')))
    tm, pp = TokenMapper(fg), Preprocessor(os.path.join(ERG, 'ace/config.tdl'))
    return lambda s: native_token_chart(s, fg, tm, pp)


def value(tdl, feat):
    m = re.search(r'\+' + feat + r' (#\d+)?(=)? ?("[^"]*"|\S+)?', tdl)
    if m.group(1) and not m.group(2):
        return re.search(m.group(1) + r'= ("[^"]*"|\S+)', tdl).group(1)
    return m.group(3)


def test_cdrom(native):
    # ACE: 17 tokens; one proper-name token for CDRom, with +INITIAL - (uniq_tmr removes the
    # other one because of a unification ACE leaves in force from its possible map)
    chart = native('My company wants CDRom drives.')
    assert len(chart) == 17
    names = [t for s, e, cf, ct, t in chart if value(t, 'FORM') == '"CDRom"' and value(t, 'CLASS') == 'proper_ne']
    assert len(names) == 1 and value(names[0], 'INITIAL') == '-'
    assert chart[0][:4] == (3, 4, 17, 22)


def test_order_vertices_spans(native):
    # "can't" is one token here (ca + n't joined by token mapping), in ACE's edge order
    chart = native("The dog's owner can't sleep.")
    assert [x[:4] for x in chart] == [
        (1, 2, 4, 7), (3, 4, 10, 15), (5, 6, 22, 27), (2, 3, 7, 9), (6, 7, 27, 28), (6, 7, 27, 28),
        (1, 2, 4, 7), (1, 2, 4, 7), (3, 4, 10, 15), (3, 4, 10, 15), (5, 6, 22, 27), (5, 6, 22, 27),
        (2, 3, 7, 9), (2, 3, 7, 9), (4, 5, 16, 21), (4, 5, 16, 21), (0, 1, 0, 3), (0, 1, 0, 3)]
