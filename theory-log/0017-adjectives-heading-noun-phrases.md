# 0017: Adjectives heading noun phrases ("the rich", "the unexpected")

Sources: the ERG and DELPH-IN record in `notes/the-adjective-erg.md`; the literature in
`notes/the-adjective-literature.md` (which marks every source as verified, seen through others' citations, or
unverified); the usage survey in `analysis/unify-failures/the-adjective/README.md`; the failure mining that
raised the question in `analysis/unify-failures/FINDINGS.md` (family A). Roadmap task O118.

## Strain

An adjective can head a definite noun phrase with the noun understood: a human plural (*the rich are*, *the
wounded*, *the very poor*) and an abstract singular (*the unexpected happened*, *the sublime*). The ERG 2025 has a
rule family that builds such phrases (`partitive_adj_nocomp_phrase` in `syntax.tdl`; instances
`aj_prt-det-nc_c` and others in `constructions.tdl`), with the semantics `generic_entity` plus the adjective's
own predicate, but restricts it on purpose to comparatives and superlatives (*the oldest*, *the most
beautiful*). The comment next to the restriction reads `|*the wide arose|` … `But note wsj12:21286068 "the
less gifted get ..."`; that counterexample was then handled by listing `less_gifted_n1`. Plain adjectives work
only through 117 listed nouns (94 of type `n_-_c-pl-def_le`, human plural; 23 of type `n_-_m-def_le`, abstract
mass), each with its own noun predicate (`_poor_n_1`) unrelated to the adjective's. The productive cases fail:
*the impoverished*, *the privileged*, *the seemingly mundane*, *the unfamiliar*. The grammar has no stated reason
for the restriction; ambiguity with ordinary adjective + noun (*the poor people the area*) and the lexical
facts of which adjectives allow which reading are the likely ones (our inference).

## Evidence

From the literature (details and sources in `notes/the-adjective-literature.md`):
- Two constructions: human plural and abstract singular (Quirk et al. 1985; Kester 1996; Günther 2018;
  Huddleston & Pullum 2002, "special fused heads"). Both differ from conversion (*an intellectual*, *two
  Americans*: plural -s, indefinite, no adverbs), from anaphoric noun ellipsis (*the second [book]*), and from
  partitive superlatives.
- The adjective keeps adjectival syntax: degree adverbs (*the obscenely rich*), comparison (*the poorer*),
  coordination inside the phrase (*the sociable but unattractive*); it never takes plural -s.
- Disputed facts: complements (*the compulsively addicted to chocolate* accepted by Arnold & Spencer 2015,
  *the interested in the life of the beaver* starred by Günther 2018); specifiers other than *the* (*Asia's
  newly rich*, *those poor who were included*); and which adjectives qualify. Arnold & Spencer: predicative-only
  adjectives work (*the content*, *the barely awake*) and attributive-only ones do not (*\*the alleged*,
  *\*the former*), which an analysis where the adjective modifies an empty noun predicts the other way round.

From usage (175 million words of Gutenberg, Wikipedia, 2025 news and Redwoods; ERG lexicon for word classes):
- The human-plural reading is detected reliably (36 of 40 checked contexts right) and is productive with
  participles and adjectives the ERG does not list (*the wicked, the learned, the righteous, the oppressed, the
  besieged, the deaf*).
- The abstract reading exists (*the infinite, the unexpected, the picturesque, the mysterious*) but singular
  agreement does not measure it: of 26 contexts counted as abstract, 9 were anaphoric ellipsis and 8 were nouns
  the ERG lacks.
- Degree adverbs are productive (*the criminally insane, the visually impaired, the seemingly impossible*);
  complements after the adjective are essentially unattested in this position; possessives are a small,
  lexicalized set (*their dead, my beloved, God's poor*).
- Attributive-only and predicative-only adjectives are almost absent after *the* in any role (*alleged* 3
  nominal uses against 586 attributive; *asleep, afraid, sorry, awake* none). So the data do not decide between
  the analyses on this test; it needs a targeted search.
- Of the 117 listed entries, 17 are confirmed by usage, three have the wrong number (*real*, *old*, *new*:
  frequent abstract singular), and many are unattested in these corpora (modern-register words such as
  *privileged*, *impoverished* are rare in books and Wikipedia).
- Overgeneration: in 200 sentences, the noun after "the ADJ" is also a finite verb form in 65, and a whole
  wrong analysis is plausible in 2. Across the corpora, 34% of attributive "the ADJ N" have an N that can be a
  verb. For a chart parser this means extra edges everywhere; for Orca, only where the tagger predicts the rule.

## Competing analyses

- Conversion (a lexical rule, or listed nouns, as in the ERG now): Winhart 1997, Michaelis 2006; criticized by
  Olsen 1988, Netter 1996, Günther 2018, Arnold & Spencer 2015 (no plural -s, adverbs, comparison).
- An empty noun, *pro* or ellipsis modified by the adjective: Pullum 1975, Olsen 1988, Kester 1996, Lobeck 1995,
  Nerbonne & Mullen 2000, Borer & Roy 2010, Günther 2018, Müller 2022.
- A unary construction: Fillmore, Lee-Goldman & Rhomieux 2012 (FrameNet SBCG); Branco & Costa 2006 (for noun
  ellipsis, driven by the adjective's MOD); Arnold & Spencer 2015 (`nominal-adj-ph`: a non-headed unary rule
  from a predicative adjective phrase with empty WH to a definite plural nominal with unsatisfied SPR, so any
  definite specifier and outer modifiers like *the worried well* work).

## Consequence for our parser and grammars

The ERG's existing rule family is the MOD-driven kind (the adjective is a modifier of an understood noun), so
widening it to plain adjectives makes the empty-noun predictions; an Arnold & Spencer rule makes the other
ones. Orca replays only the rules its tagger predicts, so the edge cost that likely led the ERG to list words
matters less for Orca than for ACE, but a rule in the grammar also changes ACE's baseline and the treebank's
reach. The listed entries carry noun predicates unrelated to the adjective's; a rule with `generic_entity` plus
the adjective's predicate gives different MRSs for the same strings, which matters for any comparison with gold.

## Proposal and test

Implement on a copy of the local ERG, as alternatives: (a) the status quo; (c1) the partitive family widened to
positive adjectives and participles, keeping its definite-determiner requirement; (c2) an Arnold & Spencer rule
from predicative adjective phrases with empty WH, plural human, plus a sister rule for the abstract singular.
Test on a targeted suite with negative items: adverb-modified (*the obscenely rich*), predicative-only (*the
barely awake*), attributive-only (*\*the alleged*), *\*the how rich*, outer modification (*the worried well* vs
*the worriedly well*), possessives (*Asia's newly rich*), number (*the rich are*/*\*is*, *the unknown
is*/*\*are*), coordination (*the real and the simulated*); on the 68 news sentences of family A; and on the
Redwoods dev and test profiles for coverage, changed first readings and parse time. Prediction: (c2) beats (c1)
on the predicative-only, attributive-only and *how* items if Arnold & Spencer's judgments hold; the
survey's numbers suggest both variants recover the human-plural cases equally. Listed entries with lexicalized
meanings (*the faithful*, *the elect*, *the few*) stay listed.

Result (30 November 2026; TDL, suite, tables and per-item results in `data/erg-proposals/the-adjective/`). c1 is a
sibling of the partitive rules whose daughter is a positive adjective as it stands before a noun (`PRD -`, `LEX +`),
with `generic_entity` semantics and number left open. c2 has four rules from predicative phrases (`PRD +` adjective
phrases and passive VPs, empty `QUE`) to a definite N-bar, human plural with `person` or abstract singular with
`thing`. In both, an adjective with a listed nominal entry feeds the rule only when modified, so *the poor* keeps
`poor_n1`. Both variants recover the productive cases the status quo misses, on the suite and on the family-A
sentences. On the items where the analyses differ, the result follows Arnold & Spencer wherever the ERG's lexicon
marks the distinction: only c2 builds *The well were sent home.*, *The worried well crowd the clinics.* and *The
compulsively addicted to chocolate need help.*, and only c2 rejects *The mere were ignored.* and *The utter were
shocked.* The prediction fails for the *how* items: the ERG's *how* and *however* in these strings are non-WH
entries, so an empty-WH condition does not block *The how ambitious are happy.* Neither variant knows which
adjectives allow which reading, so number agreement and *The wide arose.* come out wrong in both, and c2's choice
between the human and the abstract rule is arbitrary because the ranking model has no features for new rules. On
Redwoods dev and test both variants change a small number of first readings, none of them to the gold analysis,
lose a few long items to memory limits and cost parse time.

## Status

Open. Investigated 30 November 2026 (grammar, literature, usage); rule variants not yet implemented. Dan
Flickinger, who wrote the restriction, is retired; asking him why plain adjectives are excluded is noted for
later, with no answer expected.

Variants implemented and tested 30 November 2026 (`data/erg-proposals/the-adjective/README.md`). Recommendation:
c2, in Orca's grammar copy and only where the tagger predicts it, with the listed entries kept. Not ready for an
ERG baseline: it first needs ranking data for the human/abstract choice (or a lexical restriction on the two
readings), a block for the non-WH *how* and *however*, and a decision on passive participles such as *alleged*.

Readings marked in the lexicon from the usage survey (variant c2m, tested 1-2 December 2026): the starred items
and controls come back to the status quo's level and the Redwoods damage shrinks about fivefold, but about half of
the family-A news sentences lose the nominal, because the survey's corpora give their adjectives no reading, and
c2m still moves 9 Redwoods first readings away from gold and none toward it. No variant is adopted; the tables are
in `data/erg-proposals/the-adjective/README.md` (section "Marking the readings in the lexicon").
