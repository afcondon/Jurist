# Design Decisions

This directory records the significant architectural decisions for Jurist —
the PureScript → Julia backend — as lightweight
[ADRs](https://adr.github.io/) (Architecture Decision Records).

Each record captures **one** decision: the context that forced it, the
decision itself, its consequences, and the alternatives that were rejected
and why. A record's original text is never deleted-and-replaced — history is
preserved in place (see [Maintaining records](#maintaining-records)). A
genuinely *reversed* decision is retired by a new record that supersedes it,
not by rewriting the old one.

The format and maintenance discipline here are deliberately the same as the
sibling [`purescript-backend-wasm`](https://github.com/katsujukou/purescript-backend-wasm)
backend's, so the wider PureScript-backends family stays legible to a reader
(or a contributing agent) moving between them. Several sentences of this file are
taken from that project's unchanged; its notice is in
[`THIRD-PARTY-NOTICES.md`](../../THIRD-PARTY-NOTICES.md).

## Format

```plain
# <NNNN>. <Title>

- Status: Proposed | Accepted | Superseded by <NNNN>
- Date: YYYY-MM-DD

## Context
## Decision
## Consequences
## Alternatives considered
```

## Maintaining records

When a record drifts from the implementation, **do not delete and replace the
original text.** Keep the original readable as history and mark the change in
place:

- **Correction / progress addendum** — strike the obsolete text with `~~…~~`
  and append a dated note, e.g. `> **Progress (YYYY-MM-DD):** …`.
- **Status promotion** — keep the old status struck through and add the new
  one with a dated rationale, e.g.
  `- Status: ~~Proposed~~ **Accepted** _(YYYY-MM-DD: implemented in …)_`.
- **Reversal** — a genuinely overturned decision is retired by a new record
  that supersedes it (`Status: Superseded by <NNNN>`), not by rewriting it.
- **The index below is the exception** — it is edited by direct overwrite, as
  a derived table that must always show each record's current status.

## Index

| # | Title | Status |
| - | - | - |
| 0001 | [Runtime representation of PureScript values in Julia](0001-runtime-representation.md) | Accepted (amended 2026-10-26: `PSData`, `PSEff`; superseded in part 2026-11-27 by 0012) |
| 0002 | [FFI shim doctrine: real-JS foreigns and representation independence](0002-ffi-shim-doctrine.md) | Accepted |
| 0003 | [Tail-call optimization via self-tail-call dispatch loops](0003-tco-trampoline.md) | Accepted (amended 2026-11-27: how a step says it is done) |
| 0004 | [The differential suite as conformance mechanism](0004-differential-conformance.md) | Accepted |
| 0005 | [Reproducing JS `Number.prototype.toString` formatting](0005-js-number-formatting.md) | Accepted |
| 0006 | [Module-per-module layout, topological loader, lazy-thunk runtime](0006-module-layout-loader.md) | Accepted |
| 0007 | [Julia-shaped libraries: descriptions across, handles back](0007-julia-shaped-libraries.md) | Accepted (2026-06-09) |
| 0008 | [Same-seed differential fuzzing](0008-differential-fuzzing.md) | Proposed (not implemented as of 2026-12-22) |
| 0009 | [Two implementations: `purejl` the oracle, `backend-jl` the optimizer consumer](0009-two-implementations.md) | Accepted |
| 0010 | [Saturated calls and the purs inliner set](0010-saturated-calls-and-inliner.md) | Accepted (2026-10-27; supersedes 0001's "uncurried rejected" in part) |
| 0011 | [`Foreign.Object` is an ordered object, and JSON is the backend's own](0011-foreign-object-and-json.md) | Accepted (2026-11-19) |
| 0012 | [Records are `PSRecord`, a NamedTuple Julia can see through](0012-records-as-named-tuples.md) | Accepted (2026-11-27; supersedes 0001's record and dictionary rows) |
| 0013 | [Core-library foreigns live in the backend, not in forked libraries](0013-core-foreigns-in-the-backend.md) | Accepted (backfill; true since 2026-06-05) |
| 0014 | [A library cannot yet declare the Julia packages it needs](0014-declaring-julia-packages.md) | Proposed (an open problem; nothing is decided) |
| 0015 | [The examples are a repository of their own](0015-examples-in-their-own-repository.md) | Accepted (2026-12-23) |

## Scope

Jurist is a from-scratch CoreFn → Julia code generator (Haskell; the `purejl`
binary), sibling of Pythia (`purescript-python`). It consumes the CoreFn JSON that
`purs` emits when a spago workspace sets `workspace.backend.cmd`, and writes
one Julia `module` per PureScript module plus a topologically-ordered loader.
Working today: Hello-World through the core libraries (prelude, effect,
console, refs, st, arrays incl. `Data.Array.ST`, strings, foldable-traversable,
integers, numbers, unfoldable, enums); self-tail-call TCO; a cross-backend
differential suite against the reference JS backend, whose current figures
are whatever `bin/conformance.sh` prints (no count is quoted here: they move
with the corpus).

Since 2026-07-31 the repo holds a **second implementation**, `backend-jl/` — a
PureScript consumer of `purescript-backend-optimizer`'s IR ([0009](0009-two-implementations.md)).
`purejl` remains the correctness oracle. Both are diffed against JavaScript over
the same corpus. The second lane exists for that, and so that TCO, inlining and
dead-code elimination are tracked upstream rather than re-solved three times
across the backend family.

The authoritative, up-to-date status lives in the repo
[`README.md`](../../README.md); these records capture *why* the backend is
shaped the way it is. Not yet decided, or decided and not built: a real
`Data.String.Regex`, mutual recursion in `purejl` (`backend-jl` has it,
[0009](0009-two-implementations.md)), same-seed differential fuzzing
([0008](0008-differential-fuzzing.md)), and how a library declares its Julia
packages ([0014](0014-declaring-julia-packages.md)). They will get records, or have theirs
updated, as they are settled.
