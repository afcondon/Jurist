# `backend-jl` — the optimizer-consumer lane for Jurist

A PureScript program that consumes
[`purescript-backend-optimizer`](../../purescript-backend-optimizer)'s optimized
IR (`BackendSyntax` / `NeutralExpr`) and lowers it to Julia.

**Setup.** The optimizer is a sibling checkout, pinned:

```bash
git clone https://github.com/aristanetworks/purescript-backend-optimizer.git ../../purescript-backend-optimizer
git -C ../../purescript-backend-optimizer checkout "$(head -1 ../bin/optimizer-pin)"
```

`bin/conformance.sh` and the perf canary run this lane only at the pinned
commit, and say NOT RUN, with the reason, at any other. CI checks out the
pin, so the lane runs there too. Moving the pin is a change to this repo,
made in a PR that shows the lane green at the new commit.

There are **two implementations in this repo on purpose** — see
[ADR-0009](../docs/design-decisions/0009-two-implementations.md). `purejl`
(`../src`, Haskell, raw CoreFn) is the correctness **oracle**; this is the
consumer lane. Correctness claims rest on the oracle, and the method is that
both lanes run the same corpus and are diffed against the same JavaScript
reference.

## Status

```
342/347 = 98.6%   tests/purs/passing @ v0.15.15      purs-corpus/run_corpus.py
```

The shared corpus is the lane's gate, and its figure is whatever
`../bin/conformance.sh` prints; none is quoted here, because it moves with
the corpus. The figure above is dated 2026-07-31, and nothing gates on it.

The oracle lane (`purejl`) scores 341/347 on the same corpus, run the same day
with the same harness. This lane fixes **three** — `3957` and `PartialTCO`
(mutual TCO), `StringEscapes` (lone surrogates) — and regresses **two**, both of
them upstream in the optimizer's CoreFn JSON decoder rather than in this
lowering (`NegativeIntInRange`, `StringEdgeCases`; the same two the Python lane
hit). Three failures are common to both lanes: `2136` (`Int` wrapping — a
representation decision, Gate C9's to settle), `TCOCase` (the tag-tuple ADT
encoding, see [ADR-0001](../docs/design-decisions/0001-runtime-representation.md)'s
2026-07-31 note) and `TCOMutRec` (join points, below). Test-by-test comparison
in [ADR-0009](../docs/design-decisions/0009-two-implementations.md).

## What it does not own

**No runtime, and no foreign shims.** `backend-jl` emits one Julia module per
PureScript module using `purejl`'s naming, so `purejl_runtime.jl` and every
`<Module>_foreign.jl` are produced by `purejl` and copied in unmodified. This is
deliberate and evidence-driven: Gnomon kept two ~2,400-line Go runtimes, they
diverged by two symbols, and only a red CI caught it. Here a fork is not
available, and `bin/conformance.sh` asserts the second copy does not exist.

Three helpers were added to the *shared* runtime for the PrimOps the IR lowers
with no foreign to fall back on — `_int32`, `_zshr`, `_int_div` — holding
exactly the semantics `Data_Int_Bits_foreign` and `Data_EuclideanRing_foreign`
hold for the oracle. One definition each, both lanes. Ordinary `Int` arithmetic
is untouched: Jurist's `Int` is `Int64`
([ADR-0001](../docs/design-decisions/0001-runtime-representation.md)), so only
the bit operations, whose laws demand JS `ToInt32`, wrap.

## Expression-oriented, and why that is the whole story

This is where the port parts company with `backend-py`, and the difference is
not stylistic.

Python's `lambda` takes an *expression*, so an expression-oriented emitter has
to encode blocks as `(lambda: ((x := e), body)[-1])()` — which is what `purepy`
does, and why it needs a lambda-lifting pass to stay under CPython's ~200-deep
parenthesis cap. `backend-py` answered that by emitting **statements**, and paid
for it: an IR scope stopped being a target scope, and four separate
name-collision classes followed (sibling `Let`s at the same de Bruijn level,
top-level bindings sharing module scope, loop dispatchers sharing module scope,
generated names colliding with user identifiers). Closing them took a
module-wide rename pass.

Julia has no such tension. `let x = v; body end` and `if c; a; else; b; end` are
**both scoped blocks and expressions**. So a `Let` is a `let`, a `Branch` is an
`if`/`elseif` chain, and every IR scope is a real Julia scope — the property
`backend-go` buys with an IIFE per binding, here for free. There is no statement
buffer, no lambda lifting, no rename pass, and no `Env.locals` map: the
optimizer's within-a-scope uniqueness of de Bruijn levels is exactly the
guarantee the target needs.

The one place statements are unavoidable is a TCO loop body, which has to
`return` a continue/stop signal. That walk (`genLoopStmts`) is the only
statement-mode code in the emitter, and it uses `let` for its bindings so the
scoping guarantee holds there too.

## Representation

`purejl`'s, because the foreigns are shared — and **1-based throughout**, which
is the systematic difference from the Python lane:

| | |
|---|---|
| ADT | one `PSData` struct for every constructor; tag at `[1]`, fields from `[2]` (a tag-tuple until October 2026) |
| Record / dictionary | `PSRecord` over a NamedTuple: `_ps_rec`, `_ps_get`, `_ps_update` (ADR-0012) |
| Array | `Any[]` vector, indexed from 1 while the PureScript API is 0-based |
| `Effect a` | callable with zero arguments: a closure, or a `PSEff` box when built by `bind` |
| `Ref` | one-element `Any[]` |
| Function | curried unary closure, `(f)(x)(y)`; a known-arity top-level function is also a method `_ps_sat_<name>(a, b, ..)` (ADR-0010) |
| `Int` / `Number` | `Int64` / `Float64` |
| String append | `*` |

## Tail calls

Self-recursive and directly mutually-recursive groups lower to an inline `while`
over a tagged pair — `purejl`'s own
[ADR-0003](../docs/design-decisions/0003-tco-trampoline.md) shape, so this lane
needs **no runtime support at all** for TCO. The function-call-per-iteration is
load-bearing: mutating the loop parameters in place would box and share them
across iterations, so any closure built in the body would capture the last
iteration's bindings.

Mutual recursion is where this lane goes past the oracle. `purejl` explicitly
does not trampoline it (ADR-0003 defers it, matching the JS backend's posture);
here a group of more than one member gets a leading branch register and shares
one dispatch loop, which is a codegen change only.

**Join points too.** A helper written in a `where` *nested* inside a loop member
— `TCOMutRec`'s `tco1` defines `g` inside `f`, and they tail-call each other —
is folded into the same dispatch group as another branch, so the cross-calls
become jumps rather than stack calls. All four of `TCOMutRec`'s positive cases
run in flat stack; verified byte-identical to the JavaScript reference at depth
100,000 and still correct at 10,000,000.

The mechanism worth knowing about is the **register file, which is keyed by
local rather than by position**. Folding a join point in lifts it out of the
member it was written inside, and it may have captured variables from there
(`tco4`'s `g y' = f (x + 2) y'` reads `f`'s parameter `x`). A jump leaves the
frame, so those have to travel too — one slot per distinct local, and `x` gets
the same slot whether it arrives as `f`'s parameter or as `g`'s capture. Free
variables bound further out than the group are left alone: the dispatch function
sits inside the enclosing scope and already sees them.

`TCOMutRec` as a whole still fails, but no longer for a reason in this lane: it
also asserts that four *non*-TCO-able shapes must overflow, and the optimizer
inlines two of those helpers away into plain self-loops that complete. See
[ADR-0009](../docs/design-decisions/0009-two-implementations.md).

## Usage

```bash
spago build

# emit Julia for a whole corefn output directory, pruned to one entry point
node run.mjs --corefn-dir ../test-suite/.conformance/purejl/output --output-dir out --main Test.ADTs

# the runtime and the foreigns come from the oracle lane
cp ../test-suite/.conformance/purejl/output-jl/purejl_runtime.jl out/
cp ../test-suite/.conformance/purejl/output-jl/*_foreign.jl out/

julia out/main.jl
```

`--main` prunes: every binding unreachable from that module's `main` is dropped,
along with any module left empty. `loader.jl` then `include`s what survives in
dependency order, and `main.jl` runs it.

## Conformance

```bash
cd ..
python3 "$(bin/kit)/judge/run.py" --adapter test-suite/adapter.toml --lane backend-jl
```

`purejl` is built first, for the runtime and the foreigns. The corpus and the
judge are the conformance kit's; the divergence ledger is ours.

## Layout

- `src/Main.purs` — CLI, entry reachability, module assembly, `loader.jl` and
  `main.jl`
- `src/PureScript/Backend/Optimizer/Codegen/Julia.purs` — the emitter
- `src/PureScript/Backend/Optimizer/Codegen/Julia/Builder.purs` — the build
  driver, a verbatim port of backend-es's (nothing ES-specific in it)
- `src/PureScript/Backend/Optimizer/Reachability.purs` — entry pruning, shared
  verbatim with `backend-go` and `backend-py`, and belonging upstream
