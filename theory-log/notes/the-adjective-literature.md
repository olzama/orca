Literature review for O118 ('the + adjective'), 30 Nov 2026; companion to the-adjective-erg.md (what the ERG does now).

## English "the + adjective" nominals: what the syntactic literature says, and what it means for the ERG

### Summary

The literature splits these NPs into two groups:
- **Human plural:** *the rich*, *the very poor*, *the merely skeptical*. Following Kester (1996) and Günther (2018), this is the "Human Construction"; Fillmore et al. (2012) and Arnold & Spencer (2015) call it "ANH."
- **Abstract singular:** *the unknown*, *the obvious*, *the seemingly mundane*. This is the "Abstract Construction."

Both groups also need to be kept apart from three other things:
- real A-to-N conversions such as *an intellectual* or *two Americans*;
- anaphoric noun ellipsis such as *a second*, or *the abstract* meaning "the abstract word";
- partitive superlatives such as *the oldest (of the books)*.

There are three families of analysis:
1. **Conversion:** the adjective becomes a noun, by a lexical rule or a listed entry.
2. **Null noun:** an empty noun, *pro*, or ellipsis is modified by an ordinary adjective. Pullum 1975, Olsen 1988, Kester 1996, Lobeck 1995, Nerbonne & Mullen 2000, Borer & Roy 2010, Günther 2018 and Müller 2022 take this line.
3. **Construction:** a unary phrase rule takes an AP and builds a nominal with human or abstract generic semantics. Fillmore et al. 2012 and Arnold & Spencer 2015 take this line; Branco & Costa 2006 is a related unary-rule account built for ellipsis.

The most useful source for an implemented HPSG grammar is **Arnold & Spencer (2015)**. They argue on empirical grounds against both an empty noun and the FrameNet SBCG construction. They propose `nominal-adj-ph`, a non-headed unary rule that builds a definite, plural nominal from a *predicative* AP.

The current ERG (2025, local copy) uses **listed nouns**. I parsed 20 test sentences with ACE: only 7 got any analysis, and only 3 of those were the intended one (table in part ii).

---

## (i) The facts as the literature describes them

### Descriptive grammars

**CGEL: Payne & Huddleston 2002, ch. 5 "Nouns and noun phrases," §9 "Fused-head constructions," pp. 410ff.**
- CGEL does not posit a missing head. One word "fuses" two functions: determiner + head (*few*), or modifier + head (*the rich*, *the second*).
- It distinguishes four subtypes (p. 411; quoted second-hand via an ADS-L post):
  - simple: *Pat had [very few]*;
  - explicitly partitive: *[Few of her friends] knew*;
  - implicitly partitive: *[few] were taken up*;
  - special: *[Few] would have expected it*.
- *The rich* and *the unknown* belong to the "special" type, which has a fixed human or abstract interpretation and no antecedent. These are "characteristically used generically" (p. 417, quoted in Günther 2018).
- The tree for *the second* (p. 412) shows a single "Mod-Head: Adj."
- On which adjectives qualify, H&P (pp. 529, 553, per Arnold & Spencer) say attributive adjectives that can also be used predicatively. Pullum & Huddleston (2002: 551) note that the "ban on post-head dependents is not absolute."
- Arnold & Spencer (p. 44) contest H&P's (p. 417) view that the construction has limited productivity.

**Quirk et al. 1985, "adjectives functioning as noun-phrase heads."**
- The two-way split into plural personal (*the rich*) and singular non-personal abstract (*the unknown*) is confirmed by the Quirk & Greenbaum *University Grammar* outline.
- Günther (2018) cites Quirk et al. (1985: 423) for demonstratives and possessives with these heads (*these dead*, *your dead*).
- Quirk's view that the adjective is only "partially converted" (it heads the NP but keeps adjectival syntax) is reported second-hand.
- I could not verify the exact section numbers (7.23ff.) or page range.

**Older sources.**
- Jespersen's descriptive treatment is cited by Arnold & Spencer (Jespersen 1987 reprint, pp. 80–81).
- Pullum (1975), "People deletion in English": a transformation deletes an underlying head meaning roughly "people."
- Allerton (1995), "'Headless' noun phrases," *English Studies* 76(1).

**Corpus work.**
- **Günther (2018)** is the main corpus study (BNC, COCA, and the German DeReKo). Her earlier work is Günther 2011 (*English Language & Linguistics*) and Günther 2013 (Routledge monograph on the English elliptical NP).
- I found no "Glass" study.
- Qi, Han & Xie (2024, arXiv) pulled about 1,000 nominal adjectives from WSJ for a POS-tagging study. It is NLP work, not syntax.

### Facts and judgments, with who says so

**Number and agreement**
- The human type is plural even though nothing marks it: *The homeless are…*, *The rich make the laws for themselves* (Günther 2018, COCA); *[The merely skeptical] are/\*is easier to convince* (Arnold & Spencer, ex. 3c, 59).
- The abstract type is singular mass: *May we learn to cherish the good that lies within us* (BNC, in Günther).
- The adjective never takes plural *-s*: *the poor(\*s)*, *the sick(\*s)* (Borer & Roy 2010, ex. 6a).
- Lexicalized items such as *royals*, *Catholics* and *intellectuals* do take *-s*. They also allow indefinite singulars and reject adverbs, which marks them as true conversions (Günther; Arnold & Spencer ex. 4).

**Determiners**
- *a skeptical*, *several skeptical*, *a pretty* and *three sads* are all bad (Arnold & Spencer ex. 3; Borer & Roy ex. 6a).
- Borer & Roy say *the* is obligatory and that *these* and *those* are excluded.
- Arnold & Spencer (pp. 46–47) and Günther disagree, with attested counterexamples:
  - *America's poor*; *Most of [Asia's newly rich]*;
  - *those poor who were included in these surveys* (a relative clause is needed: *\*those poor are…*);
  - *these dead*, *your dead*. The demonstrative and possessive cases pick out contextual subgroups, not the whole class.
- Arnold & Spencer: quantifiers are bad (*\*All/most/some/no very poor*). Their notion of "definite" is the one in partitive downstairs NPs (fn. 6, credited to Dan Flickinger).
- On *many poor*: Günther shows that bare *many*, *two* and so on get a human reading without an antecedent (*so many have feared*, *only two died*). CGEL treats these as "special" fused heads too. I found no source that discusses *many poor* itself.
- The abstract type "always takes the definite article" (Günther).

**Interpretation**
- Generic is the default, but the phrase can also pick out a contextually given group: *the pallets on which the sick lay* (Günther ex. 11).
- Without an antecedent the reading is human by default. Only adjectives that can apply to individual people work:
  - *the aflame* is odd, but *the aflame with enthusiasm* is fine;
  - *\*the widespread* is bad, since only groups can be widespread (Arnold & Spencer p. 45).
- Inanimate adjectives give the abstract reading: *Never disregard the obvious*; *the theoretical and the empirical* (Günther).
- The verb can decide between readings: *the old discussed strange things* (Günther).

**Which adjectives can occur**
- Günther says predicative-only adjectives are excluded: *in vain* is replaced by *useless*, *alone* by *lonely*, though *the alone* is attested.
- Arnold & Spencer (pp. 45–47) say the reverse, and give counterexamples:
  - only the predicative senses survive: *the genuinely sorry*, *the glad*, *None but the content*, *the barely awake*;
  - attributive-only adjectives are out: *\*the alleged*, *\*the former*, *\*the frigging*. Emotive *poor* ("pitiable") is impossible, and process-oriented *strong* (as in *strong swimmer*) is out.
- Günther handles intensional adjectives semantically. *The real and the apparent* is fine in the abstract type, and *alleged* is out only on the human reading.
- Past participles are productive (*the oppressed*, *the expected*). Present participles occur only for lasting, defining properties: *the dying*, *the living*, *the praying among us* (Günther).

**Adjectival properties the adjective keeps** (these are the main argument against conversion)
- Degree adverbs: *the very poor*, *the obscenely rich*, *the merely skeptical*, *the almost impossible*, *the smoothly varying* (Günther; Arnold & Spencer).
  - Giannakidou & Stavrou (1999) claimed adverbs are impossible here; Günther disputes this.
  - *how* and *however* are excluded: *\*the how rich*, *\*the however rich* (Arnold & Spencer ex. 20, which they describe as a new observation).
- Comparatives and superlatives: *the wealthier … the weaker and the poorer*, *aid to the poorest* (Günther ex. 37–38).
- AP complements and post-head material:
  - Arnold & Spencer accept *the compulsively addicted to chocolate* and *the excessively fond of self-analysis*.
  - Günther stars *\*the interested in the life of the beaver*, but cites attested *the tangible and the difficult to define* and *the hard to reach and the high at risk*.
  - **The judgments conflict.** Treat AP complements as a gradient, testable item.
- Adjectives as well as adverbs can modify the construction from outside: *the worried well*, *the lazy rich*, *the undernourished and deserving poor*, *Asia's well-educated newly rich*. The meanings differ: *the unconventionally beautiful* ≠ *the unconventional beautiful* (Arnold & Spencer ex. 36–39).
- Coordination:
  - inside one AP: *the sociable but unattractive*; *The lazy, ignorant, and stupid*;
  - of whole NPs: *the real and the simulated*; *the sick and the dying*; *[the very poor] and [some inhabitants of slum areas]*.
- From outside, the NP behaves like an ordinary definite plural. It takes possessive *'s* (*the very poor's main problem*), PP postmodifiers, and restrictive and non-restrictive relatives (Arnold & Spencer ex. 10–14).
- Paraphrases with *one* are possible and lift the restrictions on number and definiteness: *the old ones*, *Some old ones never learn*, *we'd find a dead one* (Günther ex. 48–52). Giannakidou & Stavrou had starred *\*The blind ones need our help*; Günther rejects that judgment.

**What does not belong here**
- Conversion-type nouns are a closed, unproductive set (*an American*, *a communist*, *a Greek*), against productive Adj-pro (Borer & Roy §2).
- Borer & Roy (fn. 7): an adjective that has a noun homophone loses the Adj-pro reading (*the American* can only be the noun).

---

## (ii) The competing analyses

### A. Conversion: a lexical rule, or listed A→N entries

**Who.** This is the traditional view in German grammars (Zifonun et al. 1997; Eisenberg 2000, per Günther). Giannakidou & Stavrou (1999) treat the human and abstract types as nominalization in Chierchia's (1998) sense. Winhart (1997), cited in Branco & Costa, proposes a nominalization lexical rule for German. Michaelis (2006) proposes a lexical rule; Müller (2022) rejects it. Borer & Roy apply conversion only to the closed class of real nouns.

**Mechanism.** A word-level rule maps A to N with plural or mass agreement and adds generic human or abstract semantics. Alternatively the grammar simply lists such nouns, which is what the ERG does now.

**For.** The meaning is fixed and somewhat idiosyncratic, and some items are clearly lexicalized (*the faithful*, *the elect*).

**Against** (Olsen 1988; Netter 1996; Günther 2018; Arnold & Spencer 2015):
- the "noun" never takes *-s*;
- it accepts degree adverbs, comparison and AP complements, which no ordinary noun does. Netter's objection is that a lexical rule cannot derive *die besonders jungen*;
- it still allows the extra paraphrase with *people* or *one*;
- it does not explain why only certain adjective uses are allowed.

**ERG consequences.** A lexical rule applies before syntax. So *the [compulsively addicted to chocolate]* can only work if the noun inherits the adjective's COMPS and a special rule lets adverbs modify it. Listing does not generalize at all (see the test table below).

### B. Null head: an empty noun, *pro*, or ellipsis

**Who and how.**
- **Pullum (1975):** "people deletion," a transformation.
- **Olsen (1987, 1988) and Vater (1987)** for German: an empty noun with default "prototypical" concepts, human for count and abstract for mass. Wunderlich (1987) argued against empty categories and proposed a unary A→N projection instead.
- **Kester (1996, *Journal of Linguistics* 32: 57–78):** a small *pro* noun that adjectival inflection must formally license and identify. She labels the two types "Human" and "Abstract." English has no adjectival inflection, which is why the English construction is so restricted.
- **Lobeck (1995)** and **Sleeman (1996)**: *pro* for NP ellipsis.
- **Borer & Roy (2010):** a productive "Adj-pro" structure, *the A [N pro]*. In English nothing licenses the *pro*, so it gets a generic reading, "on a par with so-called arbitrary PRO" (p. 89). Their abstract says "referential pro, the assumed head of N-ellipsis structures, is always definite," which they use to explain the definiteness requirement.
- **Panagiotidis (2003, NLLT):** argues for empty nouns over *pro*. This is summarized from Günther's discussion; I did not read the paper.
- **Günther (2011, 2013, 2018):** one silent noun runs through all nounless NPs. It surfaces as *one* in English, and only its number and countability features are present. With nothing overt to carry number, English allows only the generic definite form. German inflects, so it allows singular, indefinite and determinerless versions.
  - She also uses Eguren's (2010) contrast condition to explain why *the* does not license ordinary noun ellipsis in English.
  - She leaves *the (\*ones) responsible…* unresolved.

**In HPSG.**
- **Nerbonne & Mullen (2000)** posit a null noun and track the left edge of the nominal with a feature LP (values *empty*, *full*, *one*). A determiner selects for that value: *every* needs *full*, *none* needs *empty*, *many* allows either.
  - Their analysis is a DP analysis.
  - By Arnold & Spencer's reading (p. 49, fn. 11), they are "quite tentative" about extending it to *the rich*.
- **Netter (1994, 1996)** gives a DP analysis with null nouns for German.
- **Müller (2022)** defends an empty nominal head for German *die kluge aus Hamburg*. He argues that eliminating it multiplies rules (NP → Det; N′ → Adj; N′ → PP) and loses the generalization. He also notes that his computational German grammar (Müller 1996) used unary rules, not empty elements.
- **Arnold & Spencer** spell out a Ginzburg & Sag style empty noun (their ex. 47): PHON ⟨⟩; DEF +; NUM pl; RESTR {people_gen}; EDGE|LEFT empty.

**For.** It explains why the adjective stays an adjective (adverbs, comparison, agreement in German). It also lines this construction up with anaphoric ellipsis and *one* (Günther, Kester), and with the other languages discussed in part iii.

**Against** (Arnold & Spencer §3.2):
1. Heads cannot select their adjuncts. So nothing stops *\*the how rich ∅*: the *wh* feature passes up from the modifier, and the empty noun cannot reject it.
2. The fatal problem in their view: an empty noun that adjectives modify through MOD should accept attributive-only adjectives (*\*the alleged*, *\*the frigging*) and reject predicative-only ones (*the content*, *the barely awake*). The data go the other way.

There are further problems:
- *\*the ∅* alone, meaning "people," has to be blocked by stipulation;
- Günther's anaphoric ellipsis analysis predicts *\*the ∅ responsible for X*;
- English otherwise needs *one* for anaphoric adjective ellipsis, so one empty noun covering both the human and the anaphoric uses is costly.

**ERG consequences.** ACE does not handle empty lexical entries, and the ERG avoids them. In practice this option would be compiled into a unary rule anyway (Müller 2022 §5.1). An empty noun's real predictions are the "MOD-based" ones, which belong to variant C1 below.

### C. Construction or unary phrase rule

**C1. MOD-driven unary rule (Branco & Costa 2006, HPSG 13, pp. 81–101).**
- A functor daughter alone projects a phrase whose HEAD is the value of the functor's own SELECT/MOD. This is built on Van Eynde's and Allegranza's functor framework.
- Branco & Costa built it for anaphoric noun ellipsis and mention *the desperately poor* only in passing.
- They recreate Nerbonne & Mullen's LP feature with split rules.
- Arnold & Spencer object that this inherits the empty noun's flaw, because only adjectives with a MOD value can feed it.

**C2. FrameNet SBCG "Adjective-as-Nominal.human" (Fillmore, Lee-Goldman & Rhomieux 2012, p. 350).**
- The FORM is ⟨*the*, X⟩, plural, MRKG det, with generic and human frames; it directly dominates a saturated AP.
- Arnold & Spencer list its problems:
  - there is no N′/Nom node, so *the worried well* cannot be built;
  - *the* is stipulated, so *Asia's newly rich* is excluded;
  - *the* is not a real daughter and contributes nothing.

**C3. Arnold & Spencer's `nominal-adj-ph` (HPSG 22, pp. 41–60, ex. 56).**
- It is a subtype of *non-headed-phrase* with one daughter: an adjectival AP that is predicative (SUBJ ⟨NP₁⟩), has empty WH, and has content soa₂.
- The mother is a noun, [DEF +, NUM pl], with SPR ⟨[ ]⟩ still unsatisfied. Its RESTR is {fact(soa₂), fact(people_gen(1))}, and its INDEX is identified with the adjective's subject index.
- In their notation the semantics is λP.λx.P(x) ∧ people_gen(x) (fn. 18).

What C3 gets right:
- definiteness, plurality and the human reading;
- any definite specifier, including possessives;
- predicative-only adjectives allowed, attributive-only ones excluded;
- *\*the how/however rich* blocked by the empty-WH requirement;
- AP-internal complements and adverbs (*barely awake*, *addicted to chocolate*);
- outer adjective modification, because the result is Nom, not NP: *the worried well*.

Their conclusion (p. 56): this is a case where "it is possible to find clear empirical evidence that bears on the choice between a constructional analysis and one involving phonologically empty elements."

Not covered: they leave the abstract singular type, and how it relates to *one* and to anaphoric ellipsis, as open questions.

### D. Fusion or lexical sharing

- CGEL's fusion is descriptive. Arnold & Spencer read it as multiple domination and point to the fused relatives on p. 1073.
- Wescoat's (2002) lexical sharing would make it formal. But in Wescoat's theory one word can realize two nodes only if they are adjacent, so *the compulsively addicted to chocolate* falsifies it (Arnold & Spencer §3.1).
- Aarts (an ISTAL talk, "On so-called fused constructions"; seen only as an abstract) argues for empty heads instead of fusion.

### Other HPSG sources

| Source | What it covers | Treats *the rich*? |
|---|---|---|
| Beavers 2003, "More heads and less categories: A new look at noun phrase structure," HPSG 2003, pp. 47–67 | Underspecifies D/N so either can project. Per Branco & Costa, it has a unary rule for noun ellipsis that takes a determiner, and only covers ellipsis with a single determiner | No, as far as I can tell |
| Van Eynde 2006, "NP-internal agreement and the structure of the noun phrase," *J. Ling.* 42(1): 139–186 | Functor treatment of NP structure | No |
| Van Eynde 2024, "Nominal structures," HPSG Handbook 2nd ed., ch. 8, pp. 295–334 | NP vs DP, specifier vs functor treatments | Only a pointer: nominals with an adjectival core such as *the very poor* "are described and given an HPSG analysis in Arnold & Spencer (2015)" |
| Nykiel & Kim 2024, "Ellipsis," HPSG Handbook ch. 19 | Ellipsis in HPSG | No discussion of *the rich*-type NPs or nominal ellipsis (searched the text) |
| Pollard & Sag 1994; Kim & Sells, *English Syntax* | — | No treatment found (not checked closely) |

---

## (iii) Other languages

**German.**
- Fully productive and inflected:
  - *die Reichen* (pl); *der Böse* / *die Böse* (sg, masculine/feminine);
  - *das Gute* (neuter abstract); *ein Alter*, *einige Reiche*;
  - determinerless forms: *aus Dicken Dünne*, *Schönes*.
- The construction takes AP complements before the adjective (*die am Leben der Biber Interessierten*) and temporary present participles (*den im Auto Wartenden*).
- Adjectives that do not inflect are excluded (*\*die sexy*; *die Trendigen* is fine), which supports inflection-based licensing.
- Spelling capitalizes the human/abstract use but not the anaphoric use (*die Reichen* vs *die reichen \[Staaten\]*).
- Sources: Olsen 1987, 1988; Vater 1987; Haider 1988; Günther 2018 §2.2.
- For HPSG, see Netter 1994/1996, Nerbonne & Mullen 2000 and Müller 2022.

**French and Hebrew** (Borer & Roy).
- Both conversions and Adj-pro allow every article and need not be generic: *un faible*, *les faibles*; Hebrew *ha-nasuy*. Agreement identifies the *pro*.
- The split between the two classes shows up in other tests, including *en*-cliticization in French.

**Spanish** (Borer & Roy §5).
- *los/las importantes*, *una importante* and *tres importantes* are fine.
- *\*un importante* is bad. Borer & Roy say masculine singular *un* is underspecified and cannot license *pro*. Instead Spanish uses the overt pronoun *uno importante*, which moves to Num.
- Neuter *lo* + adjective (*lo bueno*, plus the degree use *lo guapa que es*) has its own literature:
  - Bosque & Moreno 1990, cited but not seen;
  - Leonetti 1999;
  - García Rodríguez 2022: degree *lo* combines with sufficiency-oriented APs;
  - Isogloss 2022: degree neuter relatives are free relatives, and *lo* contributes maximality;
  - Toquero-Pérez 2024 (Isogloss): there is no true neuter; *lo* is the default spell-out of a D that fails to agree with an underspecified noun.
- For the ERG question, the point is that Spanish has an article specialized for the abstract reading, which English lacks.

**Greek.**
- Giannakidou & Stavrou 1999 (*The Linguistic Review* 16: 295–331) separate nominal subdeletion, which is real ellipsis, from substantivization, which is nominalization and covers the human and abstract-concept types. They argue the two cannot be unified.
- Günther contests their judgments about adverbs and *one*.

**Dutch and others.**
- Kester 1996: the Dutch adjectival *-e* licenses *pro*.
- Corver & van Koppen 2011 (NLLT 29: 371–421): micro-variation in NP ellipsis with adjectival remnants.
- Alexiadou & Iordăchioaia 2014 (*Anglica Wratislaviensia* 52): deadjectival nominals in German, Greek and Romanian, including Romanian *săracul*. I only saw the abstract and did not find an Alexiadou paper specifically on *the poor*.
- Dryer 2007 (typology; reported second-hand through Qi et al.) separates the general use of adjectives without a noun (Spanish, Nkore-Kiga) from the restricted English *the poor*. He argues against ellipsis and in favor of the adjectives functioning as nouns.

**LFG, Cognitive Grammar, Construction Grammar.**
- I found no LFG analysis. Börjars & Lowe's "Noun phrases in LFG" (Handbook of LFG, 2023) is the place to check; I did not see its text.
- I could not verify a Langacker treatment of *the poor*.
- On the Construction Grammar side, Fillmore et al. 2012 (FrameNet Constructicon, in Boas & Sag eds., *Sign-Based Construction Grammar*, pp. 309–372) is the explicit account.

---

## (iv) Implemented grammars, and what to test in the ERG

### How implemented grammars handle it

**ERG 2025** (`/mnt/kesha/orca/data/erg/2025`):
- Human plurals are listed nouns of type `n_-_c-pl-def_le`: plural, specifier must be `def_q_rel`, `MODIFD notmod`. There are 94 lexicon lines, including *rich*, *poor*, *old*, *dead*, *needy*, *few*, *many*, *nouveau riche*.
- Abstract singulars are listed as `n_-_m-def_le` (mass, definite; example *The inevitable happened*). There are 23 lines, including *impossible*, *obvious*, *familiar*, *expected*, *absurd*.
- There is no productive rule. The partitive adjective rules `aj_prt-det-nc_c` / `-ncp_c` / `-of_c` cover only *the oldest (of these)*.

**SRG** (local `/mnt/kesha/grammars/srg-build`):
- `np_ell_phrase` and `np_ell-indef_phrase` are binary determiner + adjective rules. A C-CONT adds an `elliptical_n_rel` and the adjective's MOD is satisfied inside the rule, with no empty noun. This is close to Branco & Costa.
- I did not find how neuter *lo* + adjective is handled.

**Other HPSG grammars.**
- Müller's German grammars (Müller 1996; Müller & Kasper 2000) use unary rules that project noun modifiers to a noun-headed phrase (per Branco & Costa and Müller 2022, fn. 21).
- Branco & Costa's analysis is presumably the Portuguese LXGram's (unverified).
- I did not check Jacy or GG.

**Treebanks.**
- Penn Treebank (Santorini 1990 POS guidelines, as summarized by Qi et al.): tag the word JJ if an adverb can modify it (*The very rich(JJ)*), otherwise NN. The bracketing guidelines (Bies et al. 1995) put the adjective inside NP as head or as a modifier of a null head.
- I did not verify CCGbank, UD English, XTAG or ParGram English.

### ACE check of the current ERG

I ran ACE with `erg-2025.dat`, taking the top reading for each sentence. The derivations show the rule or lexical entry that was used.

| Input | Result |
|---|---|
| The rich are getting richer. | parsed, listed `rich_n2` |
| The very rich are getting richer. | parsed, `aj-hdn_norm_c(very_a1, rich_n2)`: *very* attaches as an adjective-type modifier of the noun |
| The obscenely rich / barely awake / compulsively addicted to chocolate … | no parse |
| The rich is getting richer. | parsed, but as singular `rich_n1` (spurious) |
| The voiceless need a champion. | wrong analysis: NP fragment "the voiceless need" (`need_n1`) |
| The privileged / impoverished … ; The poorer suffer most. | no parse |
| Asia's newly rich are investing. | no parse |
| The impossible happened. | parsed, listed `impossible_n1` |
| The unexpected / unfamiliar / uncanny / ordinary / seemingly mundane … | no parse |
| The real and the simulated merge. | wrong analysis: "simulated merge" as a noun phrase, inside a fragment |
| The rescuer and the rescued met. | wrong analysis: "rescued met" as a noun phrase, inside a fragment |
| A poor arrived. | no parse (correct) |

### What is worth testing

Model the options as alternative ERG rules and compare them on a targeted test suite.

- **(a) Status quo:** listed entries.
- **(b) Lexical rule:** A→N, plural definite, or mass definite.
- **(c1) MOD-driven unary rule:** Nom from an attributive AP, which reproduces an empty noun's predictions without an actual empty element.
- **(c2) Arnold & Spencer style unary rule:** Nom[DEF +, pl] from a predicative AP with empty WH. Add a sister rule for the abstract singular (mass) reading with a generic abstract predicate, and give the mother ERG-style semantics, either *person*/*thing*-like or the adjective's EP with ARG1 bound to the nominal index.

Keep a small listed residue for items with lexicalized meanings: *the faithful*, *the elect*, *the few*.

Each prediction below separates at least two of the options.

| Test item | (a) list | (b) lexical rule | (c1) MOD rule / empty N | (c2) predicative AP rule |
|---|---|---|---|---|
| *the obscenely rich*, *the merely skeptical*, *the seemingly mundane* | no (only *very*, as now) | only if a special rule lets adverbs modify the noun | yes | yes |
| *the compulsively addicted to chocolate*, *the difficult to define* | no | no | no (prenominal APs take no complements in the ERG) | yes |
| *the content*, *the genuinely sorry*, *the barely awake* (predicative-only) | no | depends on the input class | no | yes |
| *\*the alleged*, *\*the former*, *\*the mere* (attributive-only) | no (correct) | depends | yes (wrong) | no (correct) |
| *\*the how rich*, *\*the however rich* | no | depends | yes (wrong), unless restricted to WH empty | no (correct) |
| *the worried well* vs *the worriedly well*; *the unconventional beautiful* vs *the unconventionally beautiful* | only the adjective-modification version | only the adjective-modification version | both, but with one structure | both, with distinct semantics |
| *Asia's newly rich*, *those poor who were included* | depends on SPR | depends on SPR | depends on SPR | yes, any definite specifier |
| *the poorer*, *the poorest* (human plural) | no | yes, if the rule takes -er/-est forms | yes | yes; must not clash with the partitive superlative rule |
| *the rich are* / *\*is*; *the unknown is* / *\*are* | yes (for listed items) | yes | yes | yes |
| *the sociable but unattractive*; *the real and the simulated* | only listed pairs | the first needs coordinated nouns | yes | yes |

Things to measure:
- **Coverage gain** against new ambiguity. A unary AP→Nom rule applies to every AP, so the definite-SPR requirement should keep it from surfacing unless a determiner is present.
- **Interaction** with `np_frg_c` fragments and with existing *one* and partitive analyses.
- **Overgeneration** on attributive-only adjectives and on anaphoric uses (*\*the red* meaning "the red one"). Günther and Borer & Roy fn. 6 say *the blue* in "the blue or the red?" is infelicitous and *the blue one* is needed.

If (c2) wins on the predicative-only and attributive-only items and on *how/however*, Arnold & Spencer's claimed argument for a construction over an empty element is borne out in an implemented grammar. If Olga's corpora show *\*the content* to be unacceptable and *the alleged* to be acceptable, (c1) wins instead.

---

## (v) Bibliography

Key: **[V]** verified from the primary text or publisher page; **[S]** checked only through secondary citations or search summaries; **[U]** unverified.

- Allerton, D. J. 1995. Problems of modern English grammar IV: "Headless" noun phrases: How to describe the exceptional. *English Studies* 76(1): 81–90. [S]
- Alexiadou, A. & G. Iordăchioaia. 2014. [Deadjectival nominals in German, Greek and Romanian]. *Anglica Wratislaviensia* 52. [S; title not confirmed]
- Arnold, D. & A. Spencer. 2015. A constructional analysis for the skeptical. In S. Müller (ed.), *Proceedings of HPSG 2015 (NTU Singapore)*, 41–60. CSLI. DOI 10.21248/hpsg.2015.3. [V, full text read]
- Beavers, J. 2003. More heads and less categories: A new look at noun phrase structure. In S. Müller (ed.), *Proceedings of HPSG 2003 (Michigan State)*, 47–67. CSLI. DOI 10.21248/hpsg.2003.3. [S; full text not read; one listing gives the first page as 46]
- Bies, A. et al. 1995. *Bracketing Guidelines for Treebank II Style*. UPenn. [S]
- Borer, H. & I. Roy. 2010. The name of the adjective. In P. Cabredo Hofherr & O. Matushansky (eds.), *Adjectives: Formal Analyses in Syntax and Semantics* (Linguistik Aktuell 153), 85–114 (Arnold & Spencer give 85–113). Benjamins. [V, full text read]
- Börjars, K. & J. Lowe. 2023. Noun phrases in LFG. In M. Dalrymple (ed.), *Handbook of LFG*. Language Science Press. [U; content not checked]
- Bosque, I. & J. C. Moreno. 1990. Las construcciones con *lo* y la denotación del neutro. *Lingüística* 2. [U]
- Branco, A. & F. Costa. 2006. Noun ellipsis without empty categories. In S. Müller (ed.), *Proceedings of HPSG 2006 (Varna)*, 81–101. CSLI. [V]
- Corver, N. & M. van Koppen. 2011. NP-ellipsis with adjectival remnants: A micro-comparative perspective. *NLLT* 29: 371–421. [S]
- Dryer, M. 2007. Noun phrase structure. In T. Shopen (ed.), *Language Typology and Syntactic Description*, vol. 2, 2nd ed. CUP. [S, via Qi et al.; pages U]
- Eguren, L. 2010. Contrastive focus and nominal ellipsis in Spanish. *Lingua* 120: 435–457. [S]
- Fillmore, C. J., R. R. Lee-Goldman & R. Rhomieux. 2012. The FrameNet Constructicon. In H. C. Boas & I. A. Sag (eds.), *Sign-Based Construction Grammar*, 309–372. CSLI. [S, via Arnold & Spencer]
- García Rodríguez, M. 2022. [Degree *lo* in Spanish]. NWLC 37 proceedings, UBC. [S]
- Giannakidou, A. & M. Stavrou. 1999. Nominalization and ellipsis in the Greek DP. *The Linguistic Review* 16: 295–331. [S; abstract only]
- Ginzburg, J. & I. A. Sag. 2001. *Interrogative Investigations*. CSLI. [S]
- Günther, C. 2011. Noun ellipsis in English: Adjectival modifiers and the role of context. *English Language & Linguistics* 15(2): 279–301. [S]
- Günther, C. 2013. *The Elliptical Noun Phrase in English: Structure and Use*. Routledge. [S]
- Günther, C. 2018. The rich, the poor, the obvious: Arguing for an ellipsis analysis of "adjectives used as nouns." In A. H.-C. Leung & W. van der Wurff (eds.), *The Noun Phrase in English: Past and Present* (Linguistik Aktuell 246), 77–112. Benjamins. [V, author's preprint read; year and pages from the publisher listing]
- Haider, H. 1988. Die Struktur der deutschen Nominalphrase. *Zeitschrift für Sprachwissenschaft* 7: 32–59. [S]
- Huddleston, R. & G. K. Pullum (eds.). 2002. *The Cambridge Grammar of the English Language*. CUP. Esp. Payne & Huddleston, ch. 5 "Nouns and noun phrases," 323–523 (fused heads §9, pp. 410ff, subtypes p. 411, *the second* p. 412, special fused heads p. 417); Pullum & Huddleston, ch. 6 "Adjectives and adverbs," 525–595 (pp. 529, 551, 553). [S; page references via Günther, Arnold & Spencer and ADS-L; the book itself was not read]
- Jespersen, O. 1946 (25th impression, 1987). *Essentials of English Grammar*, 80–81. [S]
- Kester, E.-P. 1996. Adjectival inflection and the licensing of empty categories in DP. *Journal of Linguistics* 32: 57–78. [S]
- Kester, E.-P. 1996. *The Nature of Adjectival Inflection*. PhD dissertation, Utrecht University. [S, record only]
- Langacker, R. W. 1987/1991/2008, Cognitive Grammar works. [U for any treatment of *the poor*]
- Leonetti, M. 1999. In Bosque & Demonte (eds.), *Gramática descriptiva de la lengua española*. [S, cited by Borer & Roy]
- Lobeck, A. 1995. *Ellipsis: Functional Heads, Licensing, and Identification*. OUP. [S]
- Müller, S. 2022. Headless in Berlin: Headless (nominal) structures in HPSG. In U. Freywald, H. J. Simon & S. Müller (eds.), *Headedness and/or Grammatical Anarchy?*, 73–121. Language Science Press. DOI 10.5281/zenodo.7142691. [V]
- Nerbonne, J. & T. Mullen. 2000. Null-headed nominals in German and English. In F. Van Eynde, I. Schuurman & N. Schelkens (eds.), *Computational Linguistics in the Netherlands 1998* (Language and Computers 29). Rodopi. [S; text not obtained. Pages conflict: 125–146 per the HPSG Handbook, 143–164 per Arnold & Spencer]
- Netter, K. 1994. Towards a theory of functional heads: German nominal phrases. In J. Nerbonne, K. Netter & C. Pollard (eds.), *German in HPSG*, 297–340. CSLI. [S]
- Netter, K. 1996. *Functional Categories in an HPSG for German*. Dissertation, Saarbrücken. [S]
- Nykiel, J. & J.-B. Kim. 2024. Ellipsis. In S. Müller et al. (eds.), *HPSG: The Handbook*, 2nd ed., ch. 19. Language Science Press. [V; no coverage of *the rich*]
- Olsen, S. 1987. Zum "substantivierten" Adjektiv im Deutschen: Deutsch als eine pro-Drop-Sprache. *Studium Linguistik* 21: 1–35. [S]
- Olsen, S. 1988. Das "substantivierte" Adjektiv im Deutschen und Englischen. *Folia Linguistica* 22: 337–372. [S]
- Panagiotidis, P. 2003. Empty nouns. *NLLT* 21(2): 381–432. [S]
- Payne, J., G. K. Pullum, B. C. Scholz & E. Berlage. 2013. Anaphoric *one* and its implications. *Language* 89(4): 794–829. [S]
- Pullum, G. K. 1975. People deletion in English. *OSU Working Papers in Linguistics* 14: 95–101. [S; a CORE copy carries the header "OSU WPL 18, 172–183," so check the volume]
- Qi, L., Y. Han & Z. Xie. 2024. J2N: Nominal adjective identification and its application. arXiv:2409.14374. [V]
- Quirk, R., S. Greenbaum, G. Leech & J. Svartvik. 1985. *A Comprehensive Grammar of the English Language*. Longman. [S for p. 423; section numbers 7.23ff U]
- Santorini, B. 1990. *Part-of-Speech Tagging Guidelines for the Penn Treebank*. [S]
- Sleeman, P. 1996. *Licensing Empty Nouns in French*. PhD dissertation, University of Amsterdam. [S]
- Toquero-Pérez, L. M. 2024. [*lo* as a non-neuter determiner]. *Isogloss* 10(2). [S]
- Van Eynde, F. 2006. NP-internal agreement and the structure of the noun phrase. *Journal of Linguistics* 42(1): 139–186. [S]
- Van Eynde, F. 2024. Nominal structures. In S. Müller, A. Abeillé, R. D. Borsley & J.-P. Koenig (eds.), *HPSG: The Handbook*, 2nd ed., ch. 8, 295–334. Language Science Press. DOI 10.5281/zenodo.13644961. [V]
- Vater, H. 1987. Zu sogenannten "substantivierten Adjektiven" im Deutschen. In *Festschrift K. Hyldgaard-Jensen*, 279–290. Reitzel. [S]
- Wescoat, M. T. 2002. *On Lexical Sharing*. PhD dissertation, Stanford. [S]
- Wunderlich, D. 1987. Vermeide Pronomen – Vermeide leere Kategorien. [S, via Müller 2022]
- Zamaraeva, O., L. S. Allegue & C. Gómez-Rodríguez. 2023/2024. Spanish Resource Grammar version 2023. arXiv:2309.13318. [V; the paper does not discuss *lo* + adjective]

Local files: the ERG types are in `/mnt/kesha/orca/data/erg/2025/lextypes.tdl` (`n_-_c-pl-def_le` around line 8851, `n_-_m-def_le` at 8160). The SRG ellipsis types are in `/mnt/kesha/grammars/srg-build/src/srtypes.tdl` (lines 2439–2535). The ACE test input and output are in `/tmp/claude-1001/-mnt-kesha-orca/6a7d5c31-3d07-4fe8-9d15-9d50ab5e962b/scratchpad/ss.txt` and `out.txt` in the same folder. No repo files were changed.

---

### Loose ends
- **Not read in full:** Nerbonne & Mullen (2000) (page ranges conflict), Beavers (2003), CGEL and Quirk (pages known only through other authors), Kester's dissertation, Panagiotidis (2003), Lobeck (1995), and Giannakidou & Stavrou (abstract only).
- **Not found or not checked:** the "Glass" corpus study, any Alexiadou paper specifically on *the poor*, an LFG analysis (Börjars & Lowe not read), Langacker, and how CCGbank, UD English, XTAG, ParGram, Jacy and GG handle the construction.
- **Conflicting judgments in the sources:**
  - AP complements in English: Arnold & Spencer accept them, Günther stars *the interested in …* but cites attested cases;
  - predicative-only adjectives: Günther excludes them, Arnold & Spencer allow them;
  - determiners other than *the*: Borer & Roy exclude them, Arnold & Spencer and Günther attest them.
  
  These need native-speaker or corpus judgments before they go into a test suite.
- **Not covered in the literature:** *many poor* with an adjective, and the abstract singular type in HPSG; Arnold & Spencer cover only the human plural.
- **The ACE check is small:** 20 sentences, top reading only. A real comparison needs the rule variants (b), (c1) and (c2) implemented, plus a test suite with negative items. Olga has to decide whether that is worth doing.
- **Not verified:** that the SRG's handling of *lo* is absent rather than simply not found.
