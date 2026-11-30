"""Orca's own REPP and tagger (roadmap O101, orca/preprocess.py).

The expected lattices are ACE 0.9.34's `:p-input` for these sentences with the 2025 ERG
(`ace -g data/ace/erg-2025.dat --tsdb-stdout`). The full comparison is
scripts/compare_preprocessing.py."""
import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, ROOT)
CONFIG = os.path.join(ROOT, 'data/erg/2025/ace/config.tdl')
pytestmark = pytest.mark.skipif(not os.path.exists(CONFIG), reason='needs ERG 2025')

CASES = {
    "The dog's owner can't sleep -- e.g. at 3:30pm, \"Mr. Smith\" (Kim) said.":
        '(1, 0, 1, <0:3>, 1, "The", 0, "null", "DT" 1.0) (2, 1, 2, <4:7>, 1, "dog", 0, "null", "NN" 1.0) '
        '(3, 2, 3, <7:9>, 1, "’s", 0, "null", "NN" 1.0) (4, 3, 4, <10:15>, 1, "owner", 0, "null", "NN" 1.0) '
        '(5, 4, 5, <16:18>, 1, "ca", 0, "null", "MD" 1.0) (6, 5, 6, <18:21>, 1, "n’t", 0, "null", "RB" 1.0) '
        '(7, 6, 7, <22:27>, 1, "sleep", 0, "null", "VB" 1.0) (8, 7, 8, <28:29>, 1, "–", 0, "null", "JJ" 1.0) '
        '(9, 8, 9, <31:35>, 1, "e.g.", 0, "null", "NN" 1.0) (10, 9, 10, <36:38>, 1, "at", 0, "null", "IN" 1.0) '
        '(11, 10, 11, <39:45>, 1, "3:30pm", 0, "null", "NN" 1.0) (12, 11, 12, <45:46>, 1, ",", 0, "null", "." 1.0) '
        '(13, 12, 13, <47:48>, 1, "“", 0, "null", "JJ" 1.0) (14, 13, 14, <48:51>, 1, "Mr.", 0, "null", "NNP" 1.0) '
        '(15, 14, 15, <52:57>, 1, "Smith", 0, "null", "NNP" 1.0) (16, 15, 16, <57:58>, 1, "”", 0, "null", "NN" 1.0) '
        '(17, 16, 17, <59:60>, 1, "(", 0, "null", "." 1.0) (18, 17, 18, <60:63>, 1, "Kim", 0, "null", "NNP" 1.0) '
        '(19, 18, 19, <63:64>, 1, ")", 0, "null", "." 1.0) (20, 19, 20, <65:69>, 1, "said", 0, "null", "VBD" 1.0) '
        '(21, 20, 21, <69:70>, 1, ".", 0, "null", "." 1.0)',
    '⌊δPredictive analyticsδ⌋':
        '(1, 0, 1, <2:12>, 1, "Predictive", 0, "null", "JJ" 1.0) (2, 1, 2, <13:22>, 1, "analytics", 0, "null", "NNS" 1.0)',
}


@pytest.fixture(scope='module')
def pp():
    from orca.preprocess import Preprocessor
    return Preprocessor(CONFIG)


@pytest.mark.parametrize('text', list(CASES))
def test_lattice_as_ace(pp, text):
    assert ' '.join(t.yy() for t in pp.lattice(text)) == CASES[text]


def test_empty(pp):
    assert pp.lattice('') == []
