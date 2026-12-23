# 0004. The differential suite as conformance mechanism

- Status: Accepted
- Date: 2026-06-08

(Decision made when the suite was built, 2026-06-06; this is a backfill.)

## Context

A from-scratch backend needs *evidence* that it matches the reference, not a
hope. "Jurist matches JS semantics" has to be a falsifiable, machine-checked
claim — and the places it deliberately does *not* match must be a finite,
named set rather than an open worry. This is also the project's headline
artifact: the harmonized-semantics thesis stands or falls on the divergence
set being enumerable.

## Decision

Compile the same `Test.*` modules **once** with `purs --codegen corefn,js`,
run each module on Node **and** on Julia (via `purejl`), and diff every
`TEST <name>: <value>` line. Byte-identical output is a pass.

- A curated `KNOWN_DIVERGENCES` set, keyed by `(module, test-name)` and
  prefixed by reason (`ASTRAL-` for UTF-16-vs-codepoint, `INT64-` for
  int32-wrap-vs-Int64), records each deliberate divergence **with the JS value
  shown** next to the Julia one. These are reported but do not fail the run.
- Test modules are **foreign-free** (differential testing requires every
  module to run on both backends; user FFI stays out — the seam demos live in
  ~~`examples/`~~ the repository `jurist-examples`, since 2026-12-23, instead).
- The runner (`test-suite/run_tests.py`) is stdlib-only with a CI-able exit
  code: 0 iff no *unexpected* divergence and no module-level error.

## Consequences

- 422/426 byte-identical; 4 documented divergences; 0 failures. This is the
  artifact that backs the backend's "strong claims".
- The suite has already paid for itself — it caught an inverted length
  tiebreak in `ordArrayImpl` (prefix-equal arrays compared backwards, because
  the PS caller re-inverts the foreign's sign convention).
- `KNOWN_DIVERGENCES` is the **divergence ledger**: it turns divergence from an
  unbounded liability into a finite, enumerated, machine-checked list — exactly
  the property the polyglot thesis needs.
- The suite is **black-box** (it compares printed values), so it cannot see a
  change in the *runtime representation* that prints the same. That gap is
  covered by the separate white-box representation canary (see
  [0002](0002-ffi-shim-doctrine.md)).

> **Note, 2026-11-19.** Two things above are as of June 2026 and no longer
> describe the code.
>
> - **The ledger.** `KNOWN_DIVERGENCES`, a set of names whose tests were
>   "reported but do not fail the run", passed whatever those tests printed.
>   The October 2026 harness work (X3) replaced it with
>   `test-suite/divergences.json`: each entry records the JS value, this
>   backend's value and a cause, `test-suite/ledger.py` judges every lane, a
>   value that moves is a MISMATCH, an entry no longer needed is STALE, and
>   both fail the run. The reason is a field, not a name prefix.
> - **The count.** 422/426 was the figure on 2026-06-10. The corpus and the
>   ledger have both grown since. The current figure is whatever
>   `bin/conformance.sh` prints, and no document should quote one.

> **Note, 2026-12-22.** STALE above was raised only when *this backend's* value
> moved to meet JavaScript's. `integers` 6.0.2 moved the reference to meet
> ours (`Int.rem 1 0`: `NaN` became `0`), and the entry, cause `REM-ZERO`, sat
> in the ledger unreported with a JS value JS no longer printed. The judge now
> compares both sides with the recorded values, and every entry has to be
> exercised by the run: identical on both sides is STALE whichever side moved,
> and an entry whose test did not run is UNEXERCISED. Both fail. The entry and
> its cause are gone, because the divergence is.
>
> The same day the judge took Pythia's three later checks: a test name printed
> twice, a module that printed no `TEST` line, and lines split at `\n` only
> each used to let a wrong output pass. `test-suite/test_ledger.py` holds one
> negative control for each hole closed so far, and the gate runs it before
> the suite.

> **Note, 2026-12-22. The ledger lists the divergences the corpus reaches, not
> all that are known.** These are stated in documents and have no entry, because
> no corpus test exercises them: ~~exact ties in `toFixed` and `toPrecision`
> ([0005](0005-js-number-formatting.md)),~~ _(closed the same day: the shim now
> rounds as JavaScript does, and `Test.Formatting` holds it)_ a record coerced to an `Object`,
> inherited names in `Foreign.Object.member`, and `null` as a fold accumulator
> ([0011](0011-foreign-object-and-json.md)), and `localeCompare` (the README). So
> "finite, enumerated, machine-checked" describes the ledger, not everything
> that differs.

> **Note, 2026-12-22 (later).** All of those are in the ledger or closed. The
> ties were a shim bug and are fixed. The rest have tests in
> `Test.ForeignObjects` and the new `Test.ReferenceEdges`, and entries under
> `RECORD-ORDER`, `INHERITED-NAME`, `NULL-STOP` and `COLLATION`. So the
> list above is enumerated; what nobody has noticed still is not, and
> `Data.String.Regex`, which is a stub that raises, is outside the corpus
> altogether.

> **Note, 2026-12-22 (later still). The corpus, the reference and the judge
> are in a repository of their own**,
> [`purescript-backend-conformance`](https://github.com/afcondon/purescript-backend-conformance),
> the conformance kit, which this repo takes at the commit in `bin/kit-pin`.
> The method above stands. What has moved:
>
> - `test-suite/src`, `run_tests.py`, `ledger.py` and `test_ledger.py` are
>   gone from here. `test-suite/adapter.toml` tells the kit's `judge/run.py`
>   how to build and run the corpus on both lanes, and
>   `judge/test_judge.py` holds the negative controls.
> - This suite no longer runs JavaScript beside Julia. What JavaScript prints
>   is committed in the kit, which regenerates it with the `purs`, package set
>   and Node it names.
> - `test-suite/divergences.json` stays here: a ledger is a backend's own.
>   The kit defines the causes.
> - A figure therefore names the kit commit as well as this repo's. A new
>   test goes into the kit, and reaches this repo when the pin moves.
>
> One corpus copied into two repos had to be kept level by hand, and was found
> uneven more than once.

## Alternatives considered

- **Port `purs`'s own test corpus as the conformance kit.** A strong future
  addition (it is the language's own definition of correct), but heavier to
  wire up; the focused differential modules came first.

  > **Progress (2026-07-31):** it runs, through the sibling `purs-corpus`
  > harness, by hand. Results are in [0009](0009-two-implementations.md) and
  > the README. Nothing gates on it.

- **Property / fuzz testing.** Complementary, not a replacement — the
  same-seed differential fuzzing frontier ([0008](0008-differential-fuzzing.md))
  builds *on* this mechanism.
- **Manual spot-checks.** Rejected: not falsifiable, not CI-able, not evidence.
