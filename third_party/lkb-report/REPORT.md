Draft, not sent. A report for the LKB-FOS maintainers (where to send it: see the end).

# `do-parse-tty` called twice in a row crashes LKB-FOS in batch use

## Summary

In a non-interactive LKB-FOS session, two consecutive calls to `lkb::do-parse-tty` can crash the
process. The parse summary is built in a separate thread (`show-parse-summary-really`, started
through `acl-compat.mp:process-preset`), and `do-parse-tty` returns before that thread finishes.
The next call starts parsing while the summary thread is still rebuilding full feature
structures, and the two threads interfere: the summary thread fails with a unification error,
and with `--non-interactive` the process quits. If the error is caught instead, later parses in
the same process fail with a variety of internal errors, so the state stays corrupted.

## Environment

- LKB-FOS 5.6, `lkb.linux_x86_64`, banner "Welcome to LKB 5.6 (built with SBCL, 07:15:03 20 Jun 2023)"
- English Resource Grammar 2025 (git tag `2025`, commit f017ef8), loaded with its `lkb/script`
- Ubuntu 24.04, x86-64

## Repro

`repro.lisp` (replace `ERG_DIR` with the path of the ERG checkout):

```lisp
(lkb::read-script-file-aux "ERG_DIR/lkb/script")
(dolist (s '("Where can i find your palmtops?" "Where can i find your palmtops?"))
  (format t "~%=== PARSING: ~a~%" s)
  (lkb::do-parse-tty s)
  (format t "~%=== RESULT: ~a parses~%" (length lkb::*parse-record*)))
```

```
lkb.linux_x86_64 --non-interactive --load repro.lisp
```

Output (full log in `repro-output.txt`):

```
=== PARSING: Where can i find your palmtops?
=== RESULT: 4 parses
=== PARSING: Where can i find your palmtops?
Unhandled SIMPLE-ERROR in thread #<SB-THREAD:THREAD "Anonymous" RUNNING {1006D11373}>: Unification failure (CYCLE (SYNSEM LOCAL))
...
3: (ERROR "~A~%Attempt to reunify ~A into rule ~A at < ~{~A ~^: ~}> failed when constructing full FS" "Unification failure (CYCLE (SYNSEM LOCAL))" #D[v_np_le ...] V_N3S-BSE_ILR (ARGS FIRST))
4: (REAPPLY-RULE #[rule V_N3S-BSE_ILR ] (#:EDGE137) NIL NIL)
5: ((LABELS REBUILD-FULL-FS-1 :IN REBUILD-FULL-FS) #:EDGE316)
...
10: (MAKE-NEW-PARSE-TREE #[Edge # 323: `flr-hd_wh-mc_c' <312 322> (0 c 31) ] 1 NIL)
11: (SHOW-PARSE-SUMMARY-REALLY (#[Edge # 323: ...] ...))
12: ((LAMBDA (&REST ACL-COMPAT.MP::ARGS) :IN ACL-COMPAT.MP:PROCESS-PRESET) ...)
...
unhandled condition in --disable-debugger mode, quitting
```

The same sentence parses without error when it is the first one in the session.

## Evidence that it is a race

- With `(sleep 5)` after each `do-parse-tty` call, the sentence parses three times in a row without error (4 parses each time).
- With `(setf lkb::*show-parse-p* nil)` and no pause, likewise: three times in a row, no error.
- Over a run of the 2,062 Redwoods dev sentences, one sentence after another with the default `*show-parse-p*`, roughly half of the sentences ended in an error once the first one occurred. The errors varied: `Inconsistency - incorrect arguments NULL-WITH-DIFF-LIST and #D[list-with-diff-list ...] to GREATEST-COMMON-SUBTYPE`, `The value STRING is not of type STRING when binding STRING`, `Inconsistency - missing quickcheck representation for type *TOP*`, `hypothesize-edge() failed to build even the 0th tree from a root`. Each of the sentences we rechecked parses without error on its own in a fresh process. With `*show-parse-p*` set to nil, the first 277 sentences of the same run produced no errors.

## Workaround

`(setf lkb::*show-parse-p* nil)` before batch parsing with `do-parse-tty`.

## Suggestion

Either have `do-parse-tty` wait for the summary thread before returning, or skip the summary
display when there is no display to show it on (`--non-interactive`, or no X display).

## Batch parsing through [incr tsdb()]

(Checked 30 Nov 2026, same 20 June 2023 build, default `*show-parse-p*` of T.) `(tsdb:tsdb :process "race")` on a
12-item profile whose first two items are the repro sentence parses both with 4 readings each and no error; the
other items parse or fail normally. So the [incr tsdb()] route does not hit the race, and the report reduces to
a note that `do-parse-tty` is not safe to call repeatedly from a script.

## Latest release

The same repro with the latest release (banner "Welcome to LKB 5.6 (built with SBCL, 15:11:43 24 Jul 2026)") fails
the same way, in two runs out of two: both parses report 4 readings, then the summary thread quits the process with
`Unification failure (CYCLE (SYNSEM LOCAL CAT VAL COMPS FIRST) NIL NIL)`, `Attempt to reunify #D[v_vp_mdl-p_le ...]
into rule V_AUX-SB-INV_DLR at < ARGS : FIRST > failed when constructing full FS`. With `(sleep 5)` after each call,
or with `*show-parse-p*` nil, there is no error (two and one runs). One of the three runs with the pause failed
before parsing, in the main thread, with an unrelated error from the display code: `There is no applicable method
for the generic function CLIM:DISPATCH-REPAINT when called with arguments (NIL #<CLIM-BACKEND:EVERYWHERE-REGION>)`.

## Where to send

LKB-FOS is maintained by John Carroll. The DELPH-IN Discourse forum has been the usual place for LKB questions (address to verify); a GitHub issue tracker for LKB-FOS, if there is one, was not checked. To confirm with Olga before sending.

## The fix (1 Dec 2026)

John Carroll sent a fix (`patch-1-dec-2026.lsp`): the parser lock moves from `display-parse-tree` into
`make-new-parse-tree`, which the parse-summary thread calls. Checked with the latest release (24 Jul 2026), the
ERG 2025 copy, and the patch loaded after the grammar.

`repro.lisp` itself could not be rerun: the only display available was a desktop session, and without a display the
summary window fails earlier for an unrelated reason (no X server). `race-test.lisp` does what the summary thread
does, without windows: after each parse, a new thread builds the full tree of every reading while the main thread
parses the next sentence.

| Run (`race-test.lisp`) | Without the fix | With the fix |
|---|---|---|
| 8 rounds, one core, two runs each | 1 error in a tree-building thread (`Unification of V_P-NP_LE and V_NP_LE failed`) | no error |
| 30 rounds, two cores, two runs each | both runs crash in the main thread within a few rounds (`The value STRING is not of type STRING`, in token mapping) | no error, all rounds done |

The fix removes the race in this setting. The window path itself remains unchecked here.
