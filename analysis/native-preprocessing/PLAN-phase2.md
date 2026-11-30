# O101 phase 2: token mapping in Orca

Phase 1 (`orca/preprocess.py`) builds the lattice ACE has before token mapping: REPP tokens
with character spans and one tagger tag per token. On Redwoods dev it matches ACE on every item
(`phase1.json`). Phase 2 applies the ERG's token-mapping rules to that lattice, so that Orca
gets the final token chart without ACE. Today that chart comes from `orca/tokens.py`, which
runs ACE with `-vv`. This plan is based on ACE 0.9.34's `lattice-mapping.c` (read-only copy in
`third_party/ace-upstream`) and the 2025 ERG.

## What the rules are

- About 120 token-mapping rules (status `token-mapping-rule`). english.tdl loads them in this order:
  `tmr/gml, ptb, spelling, ne1, split, ne2, class, ne3, punctuation, pos, finis`. Their types
  (52 `*_tmt` types) are in `tmt.tdl`. `ptb.tdl` is in the load list too.
- A rule is a feature structure with four parts:
  - `+INPUT`: the tokens it consumes.
  - `+CONTEXT`: tokens that must be present and are kept.
  - `+OUTPUT`: the tokens it adds.
  - `+POSITION`: a string of position constraints.
  The constraints have the forms `I1<I2` (immediately precedes), `C1<<I1` (precedes, possibly
  with tokens in between), `O1@I1` (O1 covers I1), and `^<I1` (I1 starts the lattice). Chains
  such as `I1<I2<I3` count as several constraints. All 30 or so distinct strings are listed by
  `grep +POSITION data/erg/2025/{tmt,tmr/*}.tdl`.
- Strings can carry regular expressions written as TDL regex values (`^[[:upper:]].*$`), mostly
  on `+FORM`. About 90 rules use them. They include POSIX classes
  (`[[:upper:]]`, `[[:alpha:]]`, `[[:alnum:]]`, `[[:punct:]]`, `[[:digit:]]`).
- Outputs can copy pieces of input strings with backreferences: `${I1:+FORM:1}` (capture
  group 1 of the regex at `+FORM` of I1), `${C1:+FORM:2}`, and `${lc(I1:+FORM:1)}` /
  `${uc(...)}`. 28 rules use them.
- `+JUMP` (flow control) appears only in the post-generation rules, which are not needed here.

## What ACE does (the algorithm to copy)

1. **Order.** The rules run one at a time, in load order. A rule is applied again and again
   until it finds no match. Then the next rule runs. There is no global fixpoint and no
   return to earlier rules.
2. **Finding a match** (`apply_lattice_rule1`). The search is depth-first over the
   assignments of edges to the slots I1..In, C1..Cm, in that order. Edges are tried in the
   order of the lattice's edge array: initial tokens first, new edges appended, removed edges
   taken out. Each partial assignment is checked by `lattice_rule_matches`:
   - Position constraints between slots already filled. `<` means the end vertex of one slot
     equals the start vertex of the next. `<<` and `@` use vertex reachability.
   - The regexes of the newly filled slot. These are searched unanchored, but the ERG writes
     `^...$`. A string of 254 bytes or more never matches.
   - Unification of each filled slot with the rule's slot structure. This is done into the same
     temporary copy of the rule, so reentrancies between I and C slots apply. Failed
     unifications of an input tuple are cached per rule.

   A per-rule "possible map" first records which edges can fill which slot at all (each slot
   checked alone). This is a speed-up only.
3. **Output.**
   - The rule's output structures are copied, each separately, after the unifications. So
     they carry the input values that the rule shares through reentrancies.
   - `${...}` strings in the output are rewritten from the regex captures. This happens only
     where the rule itself has the `${` string, not where copied input text happens to
     contain one.
   - Output vertices come from the constraints. `O1@I1` takes I1's span. `O1@I1, O1@I2` spans
     from I1's start to I2's end. `O1<O2` makes a new vertex between them. `I1@O1, I1@O2,
     O1<O2` splits one token into two.
   - An output equivalent to an edge that already has the same span is not added. If that
     edge is one of the inputs, the input is kept.
   - All other inputs are removed.
4. **After mapping.** Vertices are renumbered in topological order (`sort_lattice`). This
   gives the `vtx [a-b]` numbers `orca/tokens.py` reads today.

## What Orca needs

| piece | where | size (rough) |
|---|---|---|
| Load rules by status `token-mapping-rule`, in file order; parse `+POSITION` strings | new `orca/tokenmap.py` | 80 lines |
| Pull regex values out of a rule's TDL (as `lexfilter._regexes` already does) and give those paths the plain type `string` before building the template. ACE removes them from the DAG; Orca's loader must not treat `^...$` as an atom. | `tokenmap.py`, maybe `grammar.py` | 40 lines |
| Regex engine with POSIX classes and Boost/Perl semantics: use the installed `regex` module (it supports `[[:upper:]]`) or translate the classes to Unicode categories. Match as ACE does: search, not full match. | `tokenmap.py` | 30 lines |
| Lattice: vertices, an ordered edge array, reachability (`follows`), adding and removing edges, the final topological numbering | `tokenmap.py` | 100 lines |
| Matcher: depth-first slot filling in ACE's order, position checks, regex checks, unification into one rule copy under `u.mark()`/`u.undo()`, failure cache | `tokenmap.py` | 150 lines |
| Output: copy each `+OUTPUT` element (`C.copy` exists in the core); backref substitution (a new string atom is a new type id; check that `FastGrammar.tid` accepts unseen strings, as token building already does); vertex assignment; duplicate check | `tokenmap.py` + one core function for structural equality of two FSs (ACE `equivalent_dg`), or compare `extract()` outputs in Python | 120 lines + 40 lines C |
| Initial token FSs from phase 1 (`InitialToken.tdl`, checked to build in `FastGrammar`) | done | – |
| Output in the form `token_chart()` returns, `[(start, end, cfrom, cto, tdl)]`, so `lattice_path` and replay are unchanged | `tokenmap.py` | 40 lines |
| Comparison with ACE's `-vv` final chart on dev (forms, spans, and full token TDL after renaming coreference tags) | `scripts/compare_token_mapping.py` | 150 lines |

In total this is about 600 to 700 lines of Python plus a small C addition. It is two to four
days of work, most of it on exactness:

- edge order and new-vertex numbering, so that `vtx` numbers and the order of alternatives
  match ACE's;
- regex corner cases (POSIX classes on non-ASCII letters; ACE matches with
  `setlocale(LC_ALL, "")`, here en_US.UTF-8);
- duplicate detection, which needs real FS equivalence;
- whether Orca's unifier and ACE's give the same result when a rule's string type meets a
  regex-bearing slot.

## Risks and open points

- **Speed.** ACE tries every edge for every slot of every rule. The possible map makes that
  about 120 rules × 30–60 edges × 1–3 slots, roughly 10^4 unifications for a 20-word sentence.
  At the core's microsecond unifications this is tens of milliseconds in Python. That is
  acceptable but slower than ACE. A first-slot index by `+FORM` regex or `+CLASS` type would cut
  it down.
- **Equivalence check.** ACE's `equivalent_dg(…, 1, 1, 0) == 2` is a two-way subsumption test.
  Orca has no subsumption. Comparing canonical `extract()` forms is exact but slower.
- **Wellformedness.** ACE builds outputs with `copy_dg_with_comp_arcs` after unification. Orca's
  unifier expands types as it goes, so the copies should already be well-formed. This is
  untested.
- **Lexical filtering** (`lfr.tdl`) uses the same rule machinery on the lexical chart. Once the
  matcher exists, it could replace the special-case code in `orca/tfs/lexfilter.py`. That is
  outside this task.

## How to verify

Run the dev items through `Preprocessor.lattice` and then the new token mapper. Compare with
`orca.tokens.token_chart` (ACE `-vv`) sentence by sentence:

- the same set of (vertex span, character span, `+FORM`);
- then the same token TDL, with coreference tags renamed in order of first occurrence.

Report the share that is identical and group the differences by the first rule whose
application differs. The ACE trace `debug_lattice_mapping list` names each rule as it applies.
