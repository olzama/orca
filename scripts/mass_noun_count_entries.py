#!/usr/bin/env python3
"""O118 mass nouns: the decision, noun by noun, on which mass-only nouns get a count entry.

Candidates: single-ERG-entry n_-_m_le nouns (no count-capable entry elsewhere) whose class without Gutenberg is
2 (freely count) in analysis/unify-failures/mass-nouns/mass-nouns.csv. Each was checked by eye on up to 40
modern contexts (Wikipedia and 2025 news) of "a/an N" and of the plural (CTX, made on mortimer by a regex
search; see analysis/unify-failures/mass-nouns/count-entries.md). The decisions below are those readings.

    mass_noun_count_entries.py --ctx ctx.json --out analysis/unify-failures/mass-nouns/count-entries-table.md
"""
import argparse
import csv
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, '..', 'analysis/unify-failures/mass-nouns/mass-nouns.csv')

# same sense, freely count in modern text: what the count use is
ADD = {
    'jealousy': 'jealousies (instances)', 'agony': 'agonies', 'woodland': 'a woodland, woodlands',
    'frost': 'a frost (an event), frosts', 'impossibility': 'an impossibility', 'censure': 'a censure (a formal act), censures',
    'dissension': 'a dissension, dissensions', 'bait': 'a bait, baits', 'merge': 'a merge (of institutions)',
    'overflow': 'an overflow (an event, a device)', 'overload': 'an overload', 'dysfunction': 'a dysfunction of, sexual dysfunctions',
    'encirclement': 'an encirclement, encirclements', 'breakage': 'a breakage between, breakages', 'inefficiency': 'inefficiencies',
    'cognition': 'cognitions (single cognitive states)', 'dystrophy': 'muscular dystrophies', 'orogeny': 'orogenies (events)',
    'glaciation': 'glaciations (events)', 'expectancy': 'life expectancies', 'vernacular': 'a vernacular (a language)',
    'muster': 'a muster of men, training musters', 'transponder': 'a transponder, transponders',
    'luminosity': 'a luminosity of (a value), luminosities', 'periodicity': 'a periodicity of 5 days, periodicities',
    'tonnage': 'a tonnage of 510,396, tonnages', 'elasticity': 'an elasticity of one, elasticities',
    'headway': 'a headway of 112 seconds, 4-minute headways', 'reflectance': 'surface reflectances',
    'first prize': 'a first prize, first prizes', 'third place': 'a third place (a finish)', 'dry dock': 'a dry dock, dry docks',
}
# count uses are varieties, species or compounds: a kind reading, left for a separate decision
KIND = {'sugar', 'limestone', 'oxide', 'chloride', 'hydroxide', 'silicate', 'oxidase', 'polyurethane', 'silicone',
        'penicillin', 'starch', 'lava', 'brine', 'plaster', 'foam', 'champagne', 'rum', 'yogurt', 'kelp', 'seaweed',
        'bamboo', 'holly', 'heather', 'lettuce', 'loam', 'porridge', 'yoga'}
# count uses are another sense, a verb, a prenominal use, or too few to judge
OTHER = {
    'silver': 'a medal', 'heat': 'a race round; the verb', 'transport': 'a deportation train, a ship; the verb',
    'produce': 'the verb', 'fatigue': 'military clothing', 'toil': 'the verb', 'recreation': 're-creation',
    'refuse': 'the verb', 'equity': 'stocks', 'hay': 'a surname', 'ware': 'goods (plural only)', 'radar': 'a radar set',
    'hydrogen': 'an atom', 'transit': 'an astronomical event, an instrument', 'pottery': 'a workshop',
    'residency': 'a program or post (borderline)', 'solemnity': 'a liturgical feast', 'drainage': 'a drainage basin',
    'math': 'a monastery', 'amber': 'a color, a signal', 'supernatural': 'adjective uses', 'telecommunication': 'prenominal',
    'plasma': 'physics plasma (borderline)', 'melt': 'the verb', 'adhesion': 'treaty accession, scar tissue',
    'collateral': 'other senses', 'philanthropy': 'an organization', 'fill': 'other senses; the verb',
    'recourse': 'a legal appeal', 'friction': 'disagreement and physical friction mixed', 'trim': 'a decoration; the verb',
    'shear': 'a tool; the verb', 'garbage': 'prenominal (a garbage can)', 'P.E': 'prenominal', 'P. E': 'no uses',
    'third person': 'a third party or the grammatical person', 'second person': 'another person or the grammatical person',
    'last place': 'too few', 'death row': 'too few', '4WD': 'a vehicle', 'alpha': 'a particle, a leader',
    'backgammon': 'a game outcome', 'static': 'adjective uses; statics', 'year end': 'the verb', 'junk': 'a ship',
    'para': 'a paratrooper', 'swag': 'a drapery', 'gall': 'a plant gall', 'bunting': 'a bird', 'chili': 'the pepper',
    'grit': 'grits (a dish)', 'atrophy': 'the verb', 'purport': 'the verb', 'moonlight': 'the verb',
    'sonar': 'a sonar set (as radar)', 'wallpaper': 'a computer image', 'freshwater': 'too few', 'grime': 'no count uses',
    'scree': 'borderline, few', 'turf': 'mixed', 'garb': 'too few', 'perfection': 'needs a complement (a perfection of)',
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ctx', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    ctx = json.load(open(a.ctx))
    rows = {r['lemma']: r for r in csv.DictReader(open(CSV))}
    out = ['| Noun | Entry | Uses (all corpora) | modern *a/an* N found | modern plurals found | Decision | Count use seen |',
           '|---|---|---:|---:|---:|---|---|']
    counts = {}
    for l, c in ctx.items():
        r = rows[l]
        if l in ADD:
            d, why = 'count entry', ADD[l]
        elif l in KIND:
            d, why = 'no: kind reading', 'varieties, species or compounds'
        elif l in OTHER:
            d, why = 'no: other sense or noise', OTHER[l]
        else:
            raise SystemExit(f'no decision for {l}')
        counts[d] = counts.get(d, 0) + 1
        out.append(f"| {l} | `{r['entry']}` | {r['pooled_total_head']} | {len(c['a'])} | {len(c['pl'])} | {d} | {why} |")
    out.append('')
    out.append('Search hits are capped at 40 per pattern and include prenominal and verbal matches; the decision rests on reading them.')
    open(a.out, 'w').write('\n'.join(out) + '\n')
    print(counts)


if __name__ == '__main__':
    main()
