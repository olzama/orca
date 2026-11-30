Draft reply to the review of https://github.com/delph-in/ace/pull/2 (arademaker, inline comments on main.c and one general comment). Not posted; post only with Olga's approval, after pushing the second commit (0002-per-item-disable-acknowledge-directives-stricter-mat.patch) to the fork's per-item-disable branch.

---

Thank you for the careful review! I've pushed a second commit that addresses the inline comments; the PR description is updated to match.

1. **No response for `#DISABLE` lines.** Every `#DISABLE` line is now answered on stdout with one line, `NOTE: #DISABLE: 3 lexeme name(s) disabled for the following inputs` (or `NOTE: #DISABLE: restored the -L setting for the following inputs` for a bare `#DISABLE`), followed by two empty lines, the same terminator that ends every parsed item. I chose this format after reading how pydelphin consumes ACE output: `ACEParser` reads until it has seen two empty lines and files `NOTE:` lines under `NOTES`, so `interact('#DISABLE ...')` now returns a response with that note and no results, and the following sentences stay in step. I tested this with pydelphin 1.11 in both console and `--tsdb-stdout` mode (with the first version of the patch, the same script blocked on the first directive). The acknowledgement is printed in every mode, so the rule is simply one response per input line. Two caveats: pydelphin checks `cmdargs` against its own list of ACE options and currently refuses `--per-item-disable`, so pydelphin users would need a one-line change there to pass the flag (I'm happy to open a pydelphin PR if this one is merged); and I haven't tried `art`.

2. **Prefix check.** A directive is now `#DISABLE` followed by the end of the line or a space, tab, CR or LF. `#DISABLED items follow` is parsed as an ordinary sentence, with the same output as without the option.

3. **Generation/transfer mode.** I took the simpler option: ACE now refuses `--per-item-disable` outside parsing mode (`ERROR: --per-item-disable is only available in parsing mode`, nonzero exit). The check runs right after the grammar is loaded, since transfer mode is only known at that point.

4. **Trailing trim.** It now strips tabs too, like the leading trim.

5. **Substring matching in `-L`.** You're right: `strstr(disable_signs, lex->word)` disables every lexeme whose name occurs anywhere in the list, and with the ERG that matters in practice, since short names such as `i`, `in` and `on` occur inside thousands of other entry names. I'd like to keep this PR's matching identical to `-L`, and I'd be glad to send a follow-up PR that splits the list into whole names and matches them exactly, for `-L` and `#DISABLE` alike, if you agree that changing `-L`'s behavior that way is fine.

I reran the earlier checks on the new commit (ERG 2025, 300 Redwoods dev sentences): without the option, output is byte-identical to `main` (first-best and 20-best); with it, one process fed `#DISABLE <list>` before each sentence gives the same parses as `main` started once per sentence with `-L <list>`, item by item, with exactly one acknowledgement per directive. I also checked the four fixes above directly. (One thing I learned on the way: `--timeout` is wall-clock time, so on a busy machine a sentence close to the limit can be cut off in one run and not in another; the comparisons are clean when run without it.)
