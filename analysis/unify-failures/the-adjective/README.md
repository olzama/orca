# "The + adjective" in real usage (O118, family A)

Question: which English adjectives head definite noun phrases with the noun understood, in which reading (human plural, *the rich are*; abstract singular, *the unexpected is*), how productive is this, and what would an ERG rule have to allow? Background: `theory-log/notes/the-adjective-erg.md` (the ERG lists 117 such nouns and restricts its partitive rule `aj_prt-*` to comparatives and superlatives), `analysis/unify-failures/FINDINGS.md` (family A), `analysis/unify-failures/o118-the-adjective.tdl` (Orca's draft rule).

**Verdict.**

1. The construction is common, productive and open-ended: several hundred adjective-like words have a clear nominal use after *the* once noisy groups are removed (tables 1 and 2). Only a small part of them occur often enough in subject position to show their number, and there the plural human reading dominates.
2. The singular-agreement signal (*the X is*) mostly does not mark the abstract reading. In a hand-checked sample most such contexts were anaphoric ellipsis (*the eastern [cape] is*) or nouns missing from the ERG (table 3). The abstract reading is real (*the sublime, the infinite, the unexpected, the picturesque, the mysterious*), but these counts cannot measure it automatically.
3. The ERG's 117 listed entries match usage only in part (tables 4 and 5). A large minority of the listed single-word lemmas show little or no nominal use in these corpora, and several frequent human-plural nominals are not listed: *wicked, learned, righteous, guilty, ignorant, oppressed, deaf, insane, pious, condemned, saved* (table 6).
4. Attributive-only adjectives (*alleged, mere, utter*) essentially never head these nominals. Predicative-only adjectives (*asleep, afraid, aware, alive*) do not either (tables 7 and 8). Plain *the* + adjective + complement (*the interested in X*) is essentially absent, while *those interested in X* is common (table 9).
5. Overgeneration: in about a third of attributive *the ADJ N*, the N is also a finite verb form (table 11), so a chart parser gets many extra edges. A wrong whole-sentence parse was plausible in very few sampled sentences. For Orca, which applies the rule only where its tagger predicts it, the cost is a tagging-accuracy question, not a parsing-cost one.

Everything below is automatic counting with the ERG lexicon as the only word-class source (no POS tagger is installed). Read the classes as candidate lists with known error rates, not as a gold lexicon.

## Data

| Corpus | Source | Words | Notes |
|---|---|---:|---|
| gutenberg | `data/raw/gutenberg/en-00000-of-00052-*.parquet` (1,180 books) | 80,145,173 | paragraphs via `scripts/rawtext.py: paragraphs()` (strips headers, verse, tables of contents) |
| wikipedia | `data/raw/wikipedia/train-00000-of-00041.parquet` (156,289 articles) | 85,853,381 | same paragraph filter (drops headings and list items) |
| news-human | `/mnt/kesha/llm-syntax-data/tsdb/2025-tiered/skeletons/*/NYT-2025-human/*/item` | 507,380 | 2025 New York Times sentences, deduplicated |
| news-llm | same skeletons, the seven `*-2025-llm` corpora | 6,956,219 | LLM-written news; reported separately, not used for classes |
| redwoods | `data/erg/2025/tsdb/gold/*/item` | 1,649,267 | small check corpus |

The `data/rawtext/{gutenberg,wikipedia}/chunk-*.txt` files named in the task hold only about 14,000 sentences each. They are a parse-selected sample of the same parquet files, so the full parquet files were counted instead. "Human corpora" below means gutenberg + wikipedia + news-human + redwoods (168.2 million words). Word counts are alphabetic tokens.

## Method

### Candidates

| Source | How | Lemmas |
|---|---|---:|
| `adj` | every single-word ERG adjective entry (`aj_*` types in `lexicon.tdl` and `lexicon-orca.tdl`), grouped by ORTH; numbers, ordinals, fractions and quantity adjectives (`crd, ord, num, frct, many, much, one, ...`) and function words excluded | 4,577 |
| `participle-psp` | past participles of ERG verbs that are not adjective lemmas: irregular forms from `irregs.tab`, regular ones generated (*-ed, -d, -ied*, doubled consonant) | 3,129 |
| `participle-un-psp` | *un-* + such a participle (*unseen, unexpected, unknown*) | 347 |
| `participle-prp` | present participles (*-ing*) of ERG verbs | 2,346 |
| `unknown-ed` | any lowercase word of 6+ letters ending in *-ed* that the ERG does not know at all (*impoverished, marginalized*); found during counting | 1,516 |
| `unknown-un-adj` | *un-* + ERG adjective, unknown to the ERG (*unfamiliar*) | 224 |
| `listed-noun-only` | listed nominal-adjective nouns with no adjective entry (*elites, unborn, aged*) | 12 |

Participle and unknown candidates are reported only when they have at least 5 relevant tokens. The 104 single-word listed lemmas (`n_-_c-pl-def_le`: 81, `n_-_m-def_le`: 23) carry a `listed` flag wherever they appear. The 13 multiword listed ORTHs (*better off, less gifted, well to do, visually impaired, nouveau riche*, ...) are not counted. Comparative and superlative forms (*richer, richest*, generated by the `-er` lexical rules or listed as `aj_pp_i-cmp_le`/`aj_*-sup_le` entries) are counted under the positive lemma in separate `er_*`/`est_*` columns, unless the form is also an ERG noun (*stranger*).

### What is counted

Text is tokenized with `\w+(?:[-'’]\w+)*|[^\w\s]`. For every candidate token X (case must match the ERG ORTH, so *the French* matches `French` and *The Great* matches nothing), the script looks left for a specifier and right for a follower.

- Specifier: *the*; *a/an*; *these/those*; possessive (*my, your, his, our, their*, or a capitalized *Name's*; *her* is left out because it is also the object pronoun). Between the specifier and X there may be one degree adverb: a fixed list (*very, so, too, truly, seemingly, newly, merely, ...*), *more/most/less/least* (counted separately), or an *-ly* adverb derived from an ERG adjective or participle. *All the more X*, *in the least X*, *none the less X* and *not the least X* are skipped as degree idioms.
- Follower categories (first match wins):

| Category | Next word(s) | Used as |
|---|---|---|
| `pl_aux` | *are, were, have, do, 're, 've* and negated forms | human-plural evidence |
| `pl_verb` | a base-form ERG verb that is not also a noun or adjective | human-plural evidence |
| `who` | *who, whom, whose* | human evidence |
| `sg_aux` | *is, was, has, does, 's* and negated forms | singular (abstract) evidence |
| `sg_verb` | a 3sg *-s* ERG verb form that is not also a base form or noun | singular evidence |
| `agr_obl` | any of the four above, but the specifier follows a preposition (*the field of the known is*) | nominal only; the verb may agree with an earlier head |
| `fin` | modal, *had, did*, or a past-tense verb not followed by a noun | nominal, number unknown |
| `that_which` | *that, which* | nominal |
| `of`, `prep`, `to_V` | *of*; *in, with, among, from, to, for, at, on, by, as, than, ...*; *to* + base verb | nominal |
| `punct`, `comma` | *. ! ? ; : ) —*, end of line; a comma not followed by an adjective | nominal |
| `coord_the`, `coord_bare` | *and/or/but/nor + the*; *and* + adjective + boundary (*the rich and powerful are*) | nominal |
| `att` | an ERG noun (or plural), a capitalized word or a number | attributive baseline |
| `att_nv` | a word that is both an ERG noun and an ERG verb form (*people, need, matters*) | attributive baseline; ambiguous |
| `stack`, `coord_att`, `other` | another adjective (incl. adjective/verb homographs such as *green, clear*); coordinated attributive; anything else | ignored |

A small set of adverbs after X (*often, always, also, themselves, alone, ...*) is skipped once before classifying (*the rich often get*). A quote mark is looked through: closing quote + boundary counts as the boundary, opening quote + noun counts as `other`.

- "Nominal" = the sum of the nominal categories after plain *the*. "Attributive" = `att` + `att_nv` after plain *the*.
- Agreement right after the same lemma was used attributively earlier in the paragraph (within 100 tokens) is counted as `anaph_H`/`anaph_A` and subtracted (`Hc`, `Ac`). This catches a few anaphoric ellipses (*the secondary star ... the secondary is*); most are missed (table 3).
- Over all occurrences of X (any context): `prd` = copula (*be, seem, become, remain, look, feel, get, ...*), optionally one degree adverb, X, and no noun or article after it; `att_any` = X directly followed by an ERG noun.
- AP complement: specifier (+ adverb) + X + preposition / *of* / *to*-VP, with a finite verb or *who* within the next 2 to 8 tokens and no punctuation in between. `comp_sel_*` keeps only prepositions that X's ERG entries select (`--COMPKEY`, plus *to* for VP-complement types).
- 4 example contexts per lemma, bucket and corpus are kept by reservoir sampling.

### Classes

Computed from the pooled human corpora:

| Class | Rule |
|---|---|
| rare | fewer than 20 tokens of X in any context |
| H | Hc ≥ 5 and Hc ≥ 25% of (Hc + Ac) |
| A | Ac ≥ 5 and Ac ≥ 25% of (Hc + Ac); never for *-ing* words (singular agreement after *the X-ing* is the gerund) |
| HA | both H and A |
| N | not H or A, nominal ≥ 5 and nominal ≥ 5% of (nominal + attributive); never for *-ing* words |
| none | the rest |

Why these thresholds: 5 agreement tokens in 168 million words (0.03 per million) is the smallest count at which the hand check (table 3) found H mostly correct. The 25% share lets a word count as both readings when the minority reading is still substantial (*dead*: 210 plural vs 26 singular stays H). The 5% nominal share for N keeps out frequent adjectives whose few nominal hits are leftovers of the follower heuristics (*the big*, *the ancient*). Every class can be recomputed with other thresholds from the CSV (`report --min-ev --min-share --min-tokens --min-nom --nom-share`).

Flags: `noun-homograph` (the lemma also has an ERG noun entry other than the two listed types: *public, military, French, native, game*); `listed`; `function-like` (*same, other, former, latter, following, only, more, ...*); `color` (`aj_*color*` types; the ERG's `hdn_color_c` already makes color nouns); `capitalized` (nationality words); `ing-form`; `cmp/sup-type` (the ERG's partitive rule already covers it); `a-X-nominal` (*a X* + boundary at least 5 times and at least 10% of the *the X* nominal count: a count-noun use such as *a native, a few, a liberal*; these are nouns, not this construction). Tables marked "clean" exclude `noun-homograph, function-like, color, ing-form, capitalized, cmp/sup-type`.

Attributive-only and predicative-only adjectives were marked in two ways.
- ERG typing (`erg_role`): an adjective lemma is `att` if all its types have an `att` part in the type name (`aj_-_i-att_le` "Adj, attributive", `aj_-_i-att-nsp_le` *a mere beginner*, `aj_-_i-att-pn_le`, `aj_-_i-att-er_le`, `aj_-_i-spn-att_le`, `aj_pp_i-cmp-att_le`), `prd` if all have a `prd` part (`aj_-_i-prd_le` *C is awake*, `aj_pp_i-prd_le` *akin to*, `aj_-_i-prd-nmd_le`, `aj_-_i-prd-ndpt_le`, `aj_-_i-prd-meas_le`, `aj_-_i-prd-nm_le`), and `both` otherwise. The typing is incomplete: *former, sheer, main, awake, glad, content* are typed `both` (`aj_-_i_le` or several types).
- Usage (`usage_role`): `att` if predicative uses are under 5% of (predicative + attributive) uses, `prd` if attributive uses are under 5%, `both` otherwise; fewer than 20 such uses = `rare`.

### Where it ran

`lexicon`, `texts` and `report` ran on kesha (1 core, `nice -n 19`). `count` ran on mortimer in `~/o118-adj/` (`nice -n 19`, 16 processes, 37 shards, about 3 minutes). The parquet files were converted to paragraph text on kesha, because mortimer's Python has no pyarrow. Commands:

```
E=data/erg/2025
python scripts/the_adjective_usage.py lexicon --lexicon $E/lexicon.tdl $E/lexicon-orca.tdl \
    --lextypes $E/lextypes.tdl $E/letypes-orca.tdl --irregs $E/irregs.tab $E/irregs-orca.tab --out lex.json
python scripts/the_adjective_usage.py texts --news /mnt/kesha/llm-syntax-data/tsdb/2025-tiered/skeletons \
    --redwoods $E/tsdb/gold --parquet data/raw/gutenberg/*.parquet data/raw/wikipedia/*.parquet --out texts
python3 the_adjective_usage.py count --lex lex.json --input texts --out counts --workers 16 --shards 14   # mortimer
python scripts/the_adjective_usage.py report --lex lex.json --counts counts --out rep --min-nom 5
python scripts/the_adjective_usage.py overgen --lex lex.json --csv rep/the-adjective-usage.csv \
    --dev data/encoded-2025-bothall-surface/dev.jsonl --news texts/news-human--NYT-2025-human.txt \
    --out analysis/unify-failures/the-adjective/overgen-sample.csv
```

## Results

### 1. Classes

Table 1: class counts per candidate source, pooled human corpora, all candidates.

| Source | H | A | HA | N | none | rare | total |
|---|---:|---:|---:|---:|---:|---:|---:|
| adj | 59 | 243 | 38 | 633 | 3118 | 486 | 4577 |
| participle-psp | 11 | 16 | 1 | 85 | 2951 | 65 | 3129 |
| participle-un-psp | 0 | 2 | 0 | 12 | 304 | 29 | 347 |
| participle-prp | 2 | 0 | 0 | 0 | 2328 | 16 | 2346 |
| unknown-ed | 0 | 2 | 1 | 28 | 1201 | 284 | 1516 |
| unknown-un-adj | 2 | 0 | 0 | 16 | 185 | 21 | 224 |
| listed-noun-only | 3 | 0 | 0 | 4 | 3 | 2 | 12 |

Table 2: the same for clean candidates (flagged groups removed).

| Source | H | A | HA | N | none | rare | total |
|---|---:|---:|---:|---:|---:|---:|---:|
| adj | 26 | 15 | 1 | 343 | 2466 | 390 | 3241 |
| participle-psp | 11 | 1 | 0 | 77 | 2941 | 65 | 3095 |
| participle-un-psp | 0 | 1 | 0 | 12 | 304 | 29 | 346 |
| unknown-ed | 0 | 2 | 1 | 28 | 1201 | 284 | 1516 |
| unknown-un-adj | 2 | 0 | 0 | 16 | 168 | 18 | 204 |
| listed-noun-only | 3 | 0 | 0 | 3 | 3 | 2 | 11 |

Most A and HA labels in table 1 belong to flagged words: nouns that are also adjectives (*game, time, novel, subject, patient*) and the anaphoric pronoun-like adjectives (*latter, former, other, following*). After the flags are removed, H is small but real, A almost disappears, and N carries the bulk. In most nominal uses (object of a verb or preposition, coordination) English shows no agreement. So for most words the data say "nominal" but not which reading. Adding the 7 million words of LLM news changes only a handful of labels (columns `class_with_llm_news`).

### 2. How good are the classes?

Table 3: hand check of one random context per lemma (clean lemmas; `precision-check.tsv`). The sample was drawn from the report run before the last two counting fixes (degree idioms, *-er* forms that are nouns); neither fix touches these contexts.

| Class sampled | Contexts | Correct reading | Main errors |
|---|---:|---:|---|
| H (from H and HA lemmas, plural-agreement or *who* context) | 40 | 36 (35 human plural, 1 human singular) | plural nouns *divers, elites*; ellipsis *the new [Indies] were*; *the tight rein* |
| A (singular-agreement context) | 26 | 7 abstract + 2 human singular | 9 anaphoric ellipsis (*the eastern [cape] is*, *the simplest [method] is*); 8 nouns missing from the ERG (*integral, infield, trackbed, real* the coin) |
| N (any nominal context) | 40 | 25 | 6 lexical nouns (*hotbed, steep, virginal*); 5 partitive or comparative/superlative (*the innermost of*); 4 attributive after a comma (*the eager, intent eyes*) |

H is reliable: plural agreement and *who* after *the X* almost always mean "the X people". A is not: singular agreement mostly marks anaphoric ellipsis of a count noun (a third reading, the one the ERG's `aj_prt-*` rules already give comparatives and superlatives), or a noun the ERG lacks. N is right more often than not; its errors are lexical nouns, partitives and comma coordination.

### 3. The listed entries

Table 4: the 104 single-word listed lemmas by their ERG type and their class in usage.

| ERG type | H | A | HA | N | none | rare | total |
|---|---:|---:|---:|---:|---:|---:|---:|
| `n_-_c-pl-def_le` (human plural) | 18 | 1 | 2 | 33 | 26 | 1 | 81 |
| `n_-_m-def_le` (abstract) | 0 | 1 | 1 | 8 | 12 | 1 | 23 |

Table 5: listed entries worth a second look (pooled human counts: nominal after *the* / attributive after *the*; full rows in the CSV).

| Group | Lemmas |
|---|---|
| plural type, confirmed H | dead, poor, young, rich, sick, wounded, few, faithful, weak, strong, many, wise, wealthy, aged, fallen, injured, hungry, elites |
| plural type, usage shows the other reading | real (A: *the real is*, abstract and the coin), old and new (HA: *the old is*, *the new is* are frequent abstract uses) |
| plural type, little or no nominal use (class none or rare) | ancient (100/5824; *the ancients* with *-s* is the real noun), famous, violent, desperate, nervous, experienced, incompetent, sane, uninsured, untrained, bribed, gullible, hardy, powerless, impatient, undisciplined, competent, disciplined, employed, overweight, secure, self-controlled, fetal, impaired, retarded, underweight, self-disciplined |
| abstract type, confirmed nominal | same (A), least (HA), open, deep, inevitable, impossible, absurd, fantastic, obvious, irrational |
| abstract type, little or no nominal use | political, familiar, personal, usual, possible, expected, immoral, unthinkable, fantastical, implicit, illogical, believable, untellable |

Most "little or no use" entries are plausible in a modern register that these corpora underrepresent (*the uninsured, the untrained, the personal is political*). The corpora are mostly 19th- and early-20th-century books and Wikipedia, and the human 2025 news sample is small (table in "Data"). So "none" here means "not attested in these corpora", not "impossible". The clearer mismatch is the number typing: *real, old, new* are typed plural-human only, but their singular (abstract) use is frequent too.

### 4. Frequent nominal adjectives that are not listed

Table 6: clean, unlisted, by class (nominal count; Hc/Ac).

| Class | Lemmas (highest nominal count first) |
|---|---|
| H | wicked (361; 55/6), learned (213; 20/0), righteous (191; 19/5), guilty (173; 8/3), slain (151; 5/0), departed (149; 6/4), ignorant (138; 9/0), religious (120; 27/0), oppressed (117; 7/0), besieged (112; 11/0), deaf (104; 8/2), pious (100; 8/3), insane (98; 10/0), unfortunate (70; 10/0), damned (67; 7/0), weary (46; 11/0), virtuous (44; 5/0), orthodox (43; 7/0), vicious (43; 7/0), condemned (42; 6/1), saved (41; 5/0), blessed (36; 5/0), absent (34; 11/0), ungrateful (12; 6/0); also *vanquished* (HA) |
| A (abstract only after hand check) | infinite, ordinary, picturesque, unexpected, mysterious; noun-homograph flagged but abstract: supernatural, unknown |
| N, number not determinable (top 40) | foremost, roadside\*, beautiful, mid\*, sublime, simple, soft, beloved, tall, elect, ascendant, bye\*, clear, pure, false, wet, proud, conquered, hard, practical, ridiculous, seabed\*, marvellous, steep\*, dry, vertical, afflicted, straight, lay, honest, finite, known, horizontal, smooth, intelligent, invisible, helpless, meek, reformed, miraculous |
| motivating family-A words | privileged N (11), impoverished N (6), uncanny N (17), unfamiliar N (9), marginalized N (8), mundane N (8), unexpected A (55), surreal none (4), voiceless none (2), vulnerable none (4) |

\* noun, not this construction.

The unlisted H words are mostly moral, religious and physical-condition adjectives and passive participles describing people (*the slain, the condemned, the besieged, the oppressed, the saved*). Together with the listed ones, that is a coherent semantic class rather than an arbitrary list. The abstract singular reading favors evaluative and aesthetic adjectives (*the sublime, the ridiculous, the picturesque, the marvellous, the mysterious*). The words that motivated O118 (*impoverished, voiceless, surreal, vulnerable*) are rare in books and Wikipedia; in 2025 LLM news they are relatively more frequent (CSV column `news-llm:nominal`).

### 5. Attributive-only and predicative-only adjectives (Arnold & Spencer 2015 vs. empty-noun analyses)

Table 7: clean `adj` lemmas that are not rare, grouped by ERG typing and by usage.

| Grouping | Group | Lemmas | With nominal class | Tokens (all uses) | Nominal after *the* | Nominal per 1,000 tokens |
|---|---|---:|---:|---:|---:|---:|
| ERG type | attributive-only | 86 | 14 | 331,262 | 569 | 1.72 |
| ERG type | predicative-only | 21 | 2 | 46,815 | 108 | 2.31 |
| ERG type | both | 2,792 | 398 | 4,986,022 | 27,252 | 5.47 |
| usage | attributive-only | 980 | 114 | 1,606,570 | 7,566 | 4.71 |
| usage | predicative-only | 19 | 1 | 69,601 | 10 | 0.14 |
| usage | both | 1,773 | 296 | 3,683,042 | 20,295 | 5.51 |

Table 8: individual adjectives from the literature (pooled human counts; "nominal" and "attributive" after plain *the*; "prd" = predicative uses anywhere).

| Lemma | ERG type(s) | ERG role | Usage role | Tokens | Predicative | Nominal | Attributive | What the nominal hits are |
|---|---|---|---|---:|---:|---:|---:|---|
| alleged | `aj_-_i-att_le` | att | both | 4,289 | 686 | 3 | 586 | scare-quote leftovers (*the alleged "dark interests"*) |
| mere | `aj_-_i-att-nsp_le` | att | att | 10,242 | 230 | 11 | 1,580 | the noun *mere* "lake" |
| utter | `aj_-_i-att-nsp_le` | att | att | 2,954 | 7 | 2 | 275 | noise |
| sheer | `aj_-_i_le` | both | att | 1,669 | 42 | 4 | 223 | noise |
| former | `aj_-_i_le` | both | att | 52,593 | 107 | 4,094 | 11,567 | the *former/latter* anaphor (ERG `former_n1`) |
| saved | `aj_-_i-att-pn_le` | att | both | 6,589 | 2,241 | 41 | 13 | *the saved* (human plural) |
| select | `aj_-_i-att_le` | att | att | 3,104 | 16 | 13 | 73 | *the select* (human) |
| asleep | `aj_-_i-prd_le` | prd | both | 3,683 | 1,062 | 0 | 0 | |
| alive | `aj_-_i-prd_le` | prd | both | 6,932 | 1,874 | 1 | 2 | |
| ablaze | `aj_-_i-prd_le` | prd | both | 230 | 69 | 0 | 0 | |
| elect | `aj_-_i-prd_le` | prd | att | 1,221 | 3 | 88 | 4 | *the elect* (theological "the chosen") |
| bananas | `aj_-_i-prd_le` | prd | both | 480 | 16 | 14 | 0 | noise around the idiom *go bananas* |
| afraid | `aj_cp_i_le aj_pp_i-prd_le aj_vp_i-seq_le` | both | prd | 9,132 | 5,062 | 0 | 0 | |
| aware | `aj_cp_i-fin_le aj_pp_i_le` | both | prd | 6,332 | 3,814 | 1 | 0 | |
| sorry | `aj_cp_i-fin_le aj_pp_i_le aj_vp_i-seq_le` | both | both | 5,457 | 3,009 | 0 | 26 | |
| awake | `aj_-_i_le` | both | both | 2,048 | 485 | 0 | 2 | |
| glad | `aj_-_i_le aj_cp_i_le aj_vp_i-seq_le` | both | both | 9,460 | 5,629 | 3 | 178 | |
| content | `aj_pp_i_le aj_vp_i-seq_le` | both | both | 9,552 | 1,887 | 640 | 42 | the noun *content* |

*alone* and *aflame* are not ERG adjectives and were not counted.

In the ERG attributive-only group, the nominal hits are mostly nouns or noise (*mid, bye, lay, IV, backseat*) and anaphoric *the inner [wall]*. The real cases are *the saved* and *the select*, which the ERG types as attributive-only although *saved* is used predicatively all the time (it is also a participle). In the ERG predicative-only group, almost all nominal hits are *the elect* (a lexicalized noun use; its "attributive" usage count is inflated by the verb *elect* + object) and noise around *bananas*. ERG typing and usage disagree on these words, which is a caveat for any rule that keys on the `att`/`prd` type names.

So both lexically restricted groups are almost absent. This is consistent with Günther (2018) and against the strong form of Arnold & Spencer's claim that predicative-only adjectives head such nominals, but the evidence is weak: predicative-only adjectives are rare after *the* in any role, so the absence could also be an opportunity effect. Neither group gives the empty-noun (MOD-based) analysis a clear advantage either, since attributive-only adjectives are just as absent. The data that would decide are the few attested cases (*the elect*, *the saved*, *the select*, Arnold & Spencer's *the genuinely sorry*), which need a targeted search, not frequency counts.

### 6. Complements, degree adverbs, comparatives, other specifiers

Table 9: nominal uses in special contexts (pooled human corpora; tokens for clean lemmas / lemmas; tokens for all lemmas).

| Context | Tokens (clean) | Lemmas (clean) | Tokens (all) | Top clean lemmas |
|---|---:|---:|---:|---|
| *the* + degree adverb + X (*the very poor, the criminally insane, the visually impaired*) | 709 | 312 | 2,424 | few, poor, impaired, true, impossible, utmost, dead, wealthy, insane, disabled |
| *the* + *more/most/less/least* + X | 10,675 | 1,188 | 13,208 | important, famous, popular, beautiful, powerful (already covered by `aj_prt-det-ncp_c`) |
| *the* + X-*er* (*the poorer, the wiser*) | 1,094 | 90 | 2,894 | strong, small, wise, easy, hard, poor, weak |
| *the* + X-*est* | 3,240 | 159 | 13,385 | small, strong, big, wise, happy, poor (already covered) |
| possessive + X (*their dead, my beloved, God's poor*) | 4,234 | 884 | 61,548 | dead, utmost, beloved, betrothed, kindred, poor, wounded, anointed |
| *these/those* + X | 6,586 | 1,054 | 9,445 | used, found, involved, made, killed, interested, engaged, responsible (mostly *those* + participle: a postnominal reduced relative, not this construction); also *these few, these poor* |
| *the* + X + selected P/VP ... finite verb (*the obedient to His will*) | 37 | 16 | 2,072 | sublime, nearest, nearer, obedient, fortunate (mostly noise) |
| same, with a degree adverb before X | 52 | 28 | 100 | difficult, likely, useful, inclined (mostly *the most X to/of*) |
| same, *those* + X + selected P | 69 | 25 | 86 | responsible, interested, opposed, familiar, loyal |

Degree adverbs inside the nominal are well attested and productive, both for listed words (*the very poor, the very few*) and unlisted ones (*the criminally insane, the happily married, the utterly impossible, the seemingly impossible*). So a rule must take an adjective phrase with a degree modifier, not just a lexical adjective. This is what `aj_prt-det-ncp_c` already does for *most*. Possessive specifiers occur with a small set of lexicalized human nouns (*their dead, my beloved, his betrothed, our kindred*), so the definite-article requirement in `n_-_c-pl-def_le` is too strict for these few words. Plain *the* + adjective + complement is essentially unattested. Nominals of the shape *those* + adjective + complement (*those interested in, those responsible for*) are frequent. That fits Günther's \*the interested in the life of the beaver: a rule for *the* can keep the adjective's complements unexpressed, as the ERG's `partitive_adj_nocomp_phrase` does. These complement counts undercount: they need a finite verb within 8 tokens.

### 7. Productivity across corpora

Table 10: nominal uses of clean lemmas with a nominal class, per corpus.

| Corpus | Words | Nominal tokens | Per million words | Per 100 attributive | Lemmas with any nominal use |
|---|---:|---:|---:|---:|---:|
| gutenberg | 80,145,173 | 20,447 | 255.12 | 20.68 | 1,661 |
| wikipedia | 85,853,381 | 5,973 | 69.57 | 7.71 | 1,384 |
| news-human | 507,380 | 42 | 82.78 | 12.07 | 32 |
| news-llm | 6,956,219 | 556 | 79.93 | 7.81 | 195 |
| redwoods | 1,649,267 | 121 | 73.37 | 7.67 | 119 |

The construction is about three to four times as frequent in 19th-century books as in Wikipedia, news or Redwoods (moral and religious registers: *the wicked, the righteous, the faithful*). Human and LLM news have similar rates, so the family-A failures do not point to LLM text overusing the construction. The lemma counts grow with corpus size and do not show a closed list. (The table uses lemmas classed on these same corpora, so its absolute rates are biased upward; the comparison between corpora is the point.)

### 8. Overgeneration

Table 11: 200 sentences with attributive *the ADJ N* (ADJ any ERG adjective lemma, N an ERG noun). 100 come from Orca's dev set (gold trees, ADJ tagged `aj_*`, N tagged `n_*`; 144 candidates in 2,062 items) and 100 from human 2025 news. The H/A/HA rows are the subset whose ADJ is classed H, A or HA. "VP start": N is a finite verb form and the next word could begin or continue a VP. "Full parse plausible": hand check of the VP-start cases for a whole-sentence analysis with [the ADJ] as subject and N as the verb (`overgen-sample.csv`, column `full_sentence_alternative`).

| Sample | Sentences | N is a finite verb form | VP start | Full parse plausible |
|---|---:|---:|---:|---:|
| dev, all adjectives | 100 | 37 | 18 | 2 |
| news, all adjectives | 100 | 28 | 19 | 0 |
| dev, H/A/HA adjectives | 51 | 24 | 12 | (included above) |
| news, H/A/HA adjectives | 48 | 10 | 5 | (included above) |

Table 12: all attributive *the ADJ N* tokens in the human corpora (follower categories `att` and `att_nv`).

| Adjectives | N noun only | N also a verb form | Share ambiguous |
|---|---:|---:|---:|
| all ERG adjective lemmas | 1,017,712 | 518,713 | 34% |
| lemmas classed H, A or HA | 586,521 | 302,723 | 34% |

For a chart parser, a positive-adjective rule makes [the ADJ] a complete NP in every *the ADJ N* string, and in a large share of them the following noun can also start a VP, which adds edges and unpacking work. The draft rule's measured cost on dev (FINDINGS.md, family A table: more parse time, items lost to memory limits, a few changed best readings) fits that. Whole wrong parses are rare: the two plausible cases are *predicting [the future] risk behavior of a customer* (*future* is already an ERG noun) and the title *The dynamic turn in semantics*. So listing was a reasonable way to avoid chart cost and ranking noise. It is less needed to avoid wrong analyses, since a ranker that sees the following noun would reject most of them. For Orca the trade-off is different: the rule fires only where the tagger predicts it, so the cost is the tagger's false-positive rate on *the ADJ N*. Table 11 suggests that genuinely ambiguous positions, where a tagger could reasonably go wrong, are a small fraction.

## What a rule would have to allow

- Daughters: positive adjectives and passive participles, including words the ERG does not know (*impoverished, marginalized* come in as generic adjectives). It should not be limited to the listed words: unlisted H words are as frequent as listed ones.
- Degree-modified adjective phrases (*the very poor, the criminally insane*), as `aj_prt-det-ncp_c` already allows for *most*.
- No complements (consistent with usage and with `partitive_adj_nocomp_phrase`).
- Number: the plural-human reading is the one the data show reliably. The abstract singular exists but is a minority, and its agreement signal is confounded with anaphoric ellipsis. A single rule with underspecified number (the draft) or a plural rule plus a few listed abstract entries both fit the data. A per-adjective feature would need hand curation; this survey's lists are a starting point.
- Specifiers: *the* almost always; possessives for a few lexicalized human nouns (*their dead*); *these/those* rarely, except in the different *those* + participle/AP + complement construction.
- Attributive-only adjectives (`*-att*` types) can be excluded at no cost in coverage. Predicative-only ones can be excluded too, apart from the lexicalized *the elect*.

## Caveats

- No POS tagger: word classes come from the ERG lexicon, so unknown nouns after X count as `other` (lost) and nouns the ERG lacks look like nominal adjectives (*integral, infield, seabed*). The `unknown-ed` source also catches nouns in *-bed, -shed, -seed*.
- Anaphoric ellipsis (*the eastern [cape]*) cannot be told from the abstract reading by local context; the anaphora cue removes only cases where the same adjective was used attributively nearby.
- Agreement after a preposition-introduced *the X* is excluded (`agr_obl`), which loses some true subjects (*from the sublime to the ridiculous is*) to avoid long-distance agreement errors.
- Comma coordination of attributive adjectives (*the eager, intent eyes*) leaks into N when the second word is also an ERG noun.
- *her* is not counted as a possessive; *Name's* only with a capitalized name.
- The corpora are dominated by old books and Wikipedia; modern news is small (see "Data"), so present-day nominals (*the uninsured, the vulnerable, the marginalized*) are undercounted.
- The precision check is one annotator (Claude) on a small sample, not a gold standard. The overgeneration check is a heuristic plus a hand judgment of the VP-start cases, not a parse with a modified grammar.
- Reading counts per corpus: the classes use pooled human data; single corpora are too small for most lemmas.

## Files

| File | Contents |
|---|---|
| `the-adjective-usage.csv` | one row per candidate: lemma, source, ERG entries and types, `erg_role`, `usage_role`, selected prepositions, noun types, listed entries, class (human corpora) and class with LLM news, reason, flags, all pooled counts (follower categories, specifiers, adverbs, *-er/-est*, complements), per-million rates, per-corpus nominal/H/A/attributive counts, and 3 example contexts for the top 300 H/A/HA lemmas |
| `summary.json` | corpus sizes, thresholds, class distributions, listed-entry comparison, top unlisted lists, attributive/predicative group statistics, special-context totals, productivity per corpus |
| `samples-nominal-classes.jsonl` | up to 3 contexts per bucket (H, A, N, predicative, complement, *a X*, adverb, *these/those*, possessive, *-er*, noun/verb-ambiguous attributive) for every lemma classed H, A, HA or N |
| `precision-check.tsv` | the 106 hand-judged contexts behind table 3 |
| `overgen-sample.csv`, `overgen-sample.json` | the 200 sentences and counts behind table 11 |
| `scripts/the_adjective_usage.py` | all steps (`lexicon`, `texts`, `count`, `report`, `overgen`) |
