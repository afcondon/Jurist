# CLAUDE.md — Jurist (PureScript → Julia, `purejl`)

Guidance for agents working in this repo. Read the family section once. It
is the same in both backend repos, and it carries the intent that the
rest of the design follows from. The part after it is specific to Jurist.

Jurist is the family's **reference architecture**. The ADR format, the
differential-conformance method and the shared `Test.*` corpus started here,
and Pythia follows it. A change to the method here is a change for
the family.

<!-- FAMILY SECTION: identical in Jurist and Pythia. Edit both together. -->

## What this family is for

Jurist (Julia) and Pythia (Python) are full backends for the PureScript
language, peers of the JavaScript backend, built on one shared architecture.
(Gnomon, for Go, was the third until December 2026. It is retired in favour
of googoo, another author's Go backend, and its repo is not held to this
section.) They exist for one claim:

> **One typed model of your state, checked once, running wherever the
> computation belongs.**

That claim has two halves, and they differ in how well they are established:

1. **Assurance.** The ADTs, records and types you write mean the same thing
   on every backend you target. "Make illegal states unrepresentable" then
   holds across a multi-language computation, not just within one runtime.
   PureScript is the consistent typed layer above the runtimes. It is chosen
   as a satisfice, not out of purity. This half is what the conformance
   harness exists to prove, and it is the load-bearing half.
2. **Reach.** Each runtime has things the others lack. Julia has symbolic
   computation and ModelingToolkit, and real shared-memory threading. Python
   has gravity: numpy, scipy, pandapower, DuckDB. A computation should run
   where it is most cleanly expressed, as mathematicians move a problem into
   the representation where it is easiest to solve. That analogy is the
   motivation, not the argument: the argument stands without it.

The layout comes from Kevin Jameson's *Multi-Platform Code Management*
(O'Reilly, 1994), with one change: his shared source still carried
per-platform `#ifdef`, and ours carries **none**. Program logic lives in one
FFI-free core, and all per-runtime variation is pushed to the FFI seam.
Write-once-run-anywhere is neither achievable nor desirable, because it would
annul the differences that make a second runtime worth having. So the rule
is: **divergence is surfaced, never concealed.**

## Rules that follow from it

**Should this be on another runtime at all?** Decide in this order:

- **Capability:** it is impossible on JS (a CAS). Proceed:
  the cost of crossing the seam is a design input, not a decision input.
- **Frontier:** the point is a foreign library. Price the seam:
  `tax ≈ 1 + prop + (fixed_µs + perNumber_ns × N/1000) / W`, where W is the
  µs of library work per crossing and N is the Numbers PureScript folds per
  crossing. Measured fixed costs are about 6.6 µs on Julia and 3.3 µs on
  Python (re-measured November 2026; it was 8.0), plus well under 1 % of
  the call. A tax over 1.05
  means the seam is too fine-grained, not that the runtime is too slow.
- **Neither:** stay on JS. Where the same source has been measured on
  another backend it was slower: hot numeric loops on Julia ran about 70×
  slower than on Node. Elsewhere it is unmeasured, and the structural
  reasons (V8's JIT; curried closures and `Effect` thunks in our output)
  point the same way. Never claim, or chase, a same-algorithm speed-up.

**The seam rule.** The FFI holds a call into a foreign library, **never your
algorithm**. A core that is FFI-free compiles under the stock JS backend too,
and that is what lets the differential harness check your logic byte for
byte. Logic that drifts into a foreign file escapes the harness.

**Descriptions across, handles back.** For library-shaped work, PureScript
builds a typed *description* (a value, an eDSL term) and crosses the seam
once. The runtime computes natively and returns *handles*, and an explicit
step materialises results back. Callbacks across the seam per inner-loop
step are the anti-pattern: slow, and opaque to the runtime's optimiser.

**Representation independence.** User and library foreigns never depend on
how this backend represents an ADT or record. The PureScript side hands in
constructors and eliminators (`fooImpl Just Nothing`), and only the
primitive contracts may be assumed. The core-library shims are the one
exception: they are co-maintained with the code generator and may encode
the representation.

**Reference semantics are flagged by name.** When code must match another
language to the bit (Haskell's 64-bit `Int`, Parsec's errors), the
divergence lives in a module named for the reference (`Haskell.Int`, one
day `Julia.Float`). That module is held to the reference by an oracle that
runs the reference itself, and it never redefines a standard name with a
different meaning.

**Coerce foreign values at the seam.** A `Number` that comes back from a
library may be `numpy.float64`, `Float32` or `BigFloat`. Normalise it where
it crosses, because the differential corpus cannot see that population.

## The harness comes first, always

The project stands or falls on consistency. The harness's job is to mark,
clearly, **what can and cannot be relied on as multi-platform code**. When a
harness fix and a performance win compete, fix the harness, then re-measure
the win through it.

- **The JavaScript backend is the reference.** The shared `Test.*` corpus
  (FFI-free) is run on this backend and compared line for line, including the
  lines that are not `TEST` results, with what it prints on stock `purs` and
  Node. A line passes if it is byte-identical, or if it matches a ledger
  entry exactly.
- **The corpus, the reference values and the judge live in the conformance
  kit**, `afcondon/purescript-backend-conformance`. Each backend takes it at
  the commit in its own `bin/kit-pin` (`bin/kit` fetches it), and
  `test-suite/adapter.toml` says how to build and run the corpus here. The
  kit serves backends that are not ours too, so nothing about this family
  goes into it.
- **The divergence ledger** is the finite, enumerated list of deliberate
  differences. From the X3 harness work on (October 2026) it is
  `test-suite/divergences.json`. Each entry records the JS value, this
  backend's value and a cause, and one judge (the kit's) serves every lane:
  - **MISMATCH** when a value, on either side, moves off its recorded one;
  - **STALE** when an entry stops being needed, whichever side moved;
  - **UNEXERCISED** when an entry's test did not run.

  All three fail the run. `ledger.py` is no longer in the backend repos: a
  change to the judge is made in the kit, with a negative control that the
  old judge gets wrong. The gate runs those controls first.

  Causes include `INT32-WRAP` (JS wraps Int to 32 bits), `ASTRAL` (UTF-16
  code units against code points) and `STACK`.
  The cause is a field, so no rule may depend on a test's name. Before X3
  the ledger was a bare list of names that passed whatever they printed.
  That is the hole X3 closed; don't reintroduce it.
- **Two implementations, on purpose.** The Haskell compiler walking raw
  CoreFn is the reference implementation, and the correctness claims rest on
  it. The PureScript implementation `backend-*/`, which consumes
  `purescript-backend-optimizer`'s IR, is the fast path. **Both lanes are
  diffed against JS**, not against each other. The Haskell side only
  supplies the runtime and shims that the optimizer lane must reuse rather
  than fork.
- **`tests/purs/passing`**, the compiler team's own suite, is a second
  corpus, because ours only covers cases someone thought of. It is run by
  hand through the sibling `purs-corpus` harness, and **nothing gates on
  it**.
- **Know what "CI is green" vouches for.** It covers the oracle lane, the
  optimizer lane (CI checks out `purescript-backend-optimizer` at the commit
  in `bin/optimizer-pin`) and the perf checksums. Runners have no machine
  baseline, so the perf drift gate shows **NOT RUN** there. Run it locally
  before claiming it.
- **A claim is whatever the gate says, and nothing more.** Our ADRs and
  READMEs have been wrong: an ADR claimed TCO the code didn't have, and a
  README claimed an `Int` wrap that didn't happen. Verify against the code
  and the gate, and fix the document when they disagree.
- **Never get to green by weakening a test**: no new name-pattern
  exemptions, no ledger entry without the JS value, no skipped lane passing
  silently. If a lane cannot run somewhere, it must print **NOT RUN** and
  say why.
- **Don't quote conformance figures from memory or from a README.** They
  move with the corpus. Run the gate and quote its output, with the kit
  commit it prints: a claim that names no commit cannot be checked.
- **Fix it in the family.** The backends share a skeleton, a corpus and a
  judge, so a bug in one is a question for the other. In October 2026 the
  same wrong `div` for negative divisors turned up in every member. In
  December 2026 each backend's extra tests found bugs in the other within
  a day: number formatting at ties in both, and reserved-word escaping and
  `Ref.modify` in Jurist. Fix the backend itself, never shim around it in a
  program that uses it.
- **A new test goes into the kit**, and is run on both backends before it is
  merged there (`KIT=/path/to/kit bin/conformance.sh`). Each backend then
  moves its pin in a change of its own, with the fix or the ledger entry the
  test asks for. A backend that fails it stays green at its old pin, with an
  issue that names the test. The kit never drops a test because a backend
  fails it.

## How we work here

- **ADR discipline** (`docs/design-decisions/`). One decision per record.
  Never delete old text: strike it through and append a dated note. A
  reversal is a new record that supersedes the old one. Only the index is
  edited by overwrite. Numbering is per repo, so name the repo when citing an
  ADR from outside it.
- **Performance claims** come from the repo's own canaries (`perf/`,
  `perf-seam/`), as before and after, with the machine named. From X3 on,
  drift is gated in four ways:
  - **per-machine baselines** in `perf/baselines/<host>-<cpu>.json`, because
    a baseline from one machine does not transfer to another;
  - a **speed index against JS**, which catches a change that moves every
    benchmark at once;
  - **`--repeat`**, with a NOISY label when runs disagree;
  - **first calls and start-up** (from October 2026): a first-call index
    against JS and start-up in ms, each with a tolerance per runtime,
    strict on Julia and loose or not gated on Python. The output
    says which numbers are not gated.

  A deliberate speed change re-records this machine's baseline
  (`--update-baseline`) in the same PR.
- **Read the existing docs before designing.** The big decisions (runtime
  representation, the FFI doctrine, TCO, conformance) are in the ADRs, and a
  change that reverses one needs a new ADR, not just code.
- **Words with a local meaning:**
  - *core*: the FFI-free logic.
  - *seam*: the FFI boundary.
  - *lane*: one harness run path (the oracle lane, the optimizer lane, a seam
    lane).
  - *ledger*: the divergence list.
  - *canary*: a regression guard. The performance canary measures each
    backend against its own baseline and, from X3 on, against JS. Jurist
    also has a representation canary, which pins its ADR-0001 table.
  - *oracle*: whatever a lane is checked against. That is JS for both
    implementations here, and GHC for `Haskell.*` modules. The Haskell
    implementation is also called "the oracle" in the ADRs, meaning the
    reference implementation. Pythia's nickname, "the oracle", is
    unrelated.

<!-- END FAMILY SECTION -->

## This backend: Jurist

**Why Julia.** Capability first:
- symbolic computation and model transformation (Symbolics, ModelingToolkit,
  Catlab);
- genuine shared-memory threading over 10⁴–10⁵ independent tasks;
- the SciML stack as the production semantics for small typed languages
  (dynamical systems, optimisation models, Petri nets).

Julia's strength is its **specialising JIT**, which wants the whole problem
before it runs. That is why "descriptions across, handles back"
([ADR-0007](docs/design-decisions/0007-julia-shaped-libraries.md),
`docs/julia-shaped-libraries.md`) matters most here. A hot numeric loop
written in PureScript is still not the best thing to hand Julia. On the one
benchmark measured (`Atlas.Bench`, 2026-11-27) it runs at about Node's speed
(0.88× to 0.96×) since records became `PSRecord`, where it had been 27× to
70× slower, and level with the hand-written kernel since tail-call loops
stopped dispatching dynamically (ADR-0003, amended). That is one benchmark
of one kind of loop. Prefer
a description to an inner loop, and don't quote the figure beyond that
benchmark: see `docs/PERFORMANCE-FINDING-2026-07-30.md`.

**Two implementations** ([ADR-0009](docs/design-decisions/0009-two-implementations.md)):
- `purejl` (`src/`, Haskell, raw CoreFn) is the oracle.
- `backend-jl/` (PureScript, on backend-optimizer's IR) emits module bodies
  only. It consumes `purejl`'s `purejl_runtime.jl` and `<Module>_foreign.jl`
  unmodified, and `bin/conformance.sh` fails if a second copy appears.

**Representation** ([ADR-0001](docs/design-decisions/0001-runtime-representation.md)):
- **Functions:** a function value is a curried unary closure. A known-arity
  top-level function is also a method, `_ps_sat_<name>(a, b, ..)`, and a call
  with enough arguments goes straight to it; `purejl` also inlines purs's JS
  inliner set (`runFnN`, primitive ops through a known dictionary, saturated
  constructors)
  ([ADR-0010](docs/design-decisions/0010-saturated-calls-and-inliner.md)).
- **ADTs:** one `PSData` struct for every constructor: the tag at `[1]`,
  fields from `[2]` (the 2026-10-26 amendment to ADR-0001; tag-tuples before
  that). The struct's type does not grow with the value.
- **Records and dictionaries:** `PSRecord`, an immutable struct over a
  NamedTuple, built by `_ps_rec`, read by `_ps_get`, updated by `_ps_update`
  ([ADR-0012](docs/design-decisions/0012-records-as-named-tuples.md)).
  - Fields are held in label order. A field keeps its concrete type only
    when it is a scalar, a `String` or a plain-bits record; every other
    field is `Any`, so the type cannot grow with the value.
  - It is an `AbstractDict{String,Any}` too, so foreigns read `rec["x"]` as
    before, and a `Dict{String,Any}` is still accepted as a record. It
    cannot be assigned to: `copy` gives a mutable `Dict`.
  - A literal at module top level is built by `_ps_rec_dyn`, which compiles
    nothing for its shape. `_ps_rec` compiles once per tuple of field
    types, and every closure has its own, so don't route top-level literals
    back through it: that cost 3 ms per literal at load.
- **Arrays:** 1-based `Any[...]`. The shims translate PureScript's 0-based
  API.
- **`Effect`:** callable with zero arguments: a closure, or a `PSEff` box
  when built by `bind` (same amendment), so a recursive Effect loop does not
  nest its type either.
- **`Foreign.Object` and JSON objects:** `PSObject`, a `Dict` with its keys
  kept in JavaScript's enumeration order
  ([ADR-0011](docs/design-decisions/0011-foreign-object-and-json.md)). A
  record coerced to an `Object` comes out sorted.
- **`Int`:** `Int64`. This is an argued decision for numerics: keep it, and
  record its divergences in the ledger under the cause `INT32-WRAP`.

**Performance on Julia is mostly compile time.** Each new type is a new
specialisation to infer and compile:
- Values whose *type* grows with the value make Julia compile a fresh
  specialisation for every list length or loop depth. Nested tag-tuples and
  `bindE` closures did this until Jurist#3 (merged 2026-10-26) replaced them
  with `PSData` and `PSEff`. See
  `docs/PERFORMANCE-FINDING-2026-08-01-type-nesting.md`, and don't
  reintroduce a representation whose type depends on depth.
- Every `case` is emitted as a closure call, and every anonymous function is
  another type to compile. Plausibly the next large share of compile time,
  but unmeasured.

So a speed claim must report **first-call and steady-state time
separately**.

**FFI.**
- Mirror the real JS foreign's exact semantics ([ADR-0002](docs/design-decisions/0002-ffi-shim-doctrine.md)).
  Translate only the indexing base, and qualify with `Base.` any name the
  module shadows (`log`, `error`, `read`, `write`).
- Saturated `Fn`/`EffectFn` foreigns are real multi-argument Julia
  functions.
- A user or library foreign is `Foo.jl` beside `Foo.purs`, defining the
  mangled foreign names; `ffi-jl/<Module_Name>_foreign.jl` at the project root
  is the older layout and the fallback. Either replaces a built-in shim of the
  same module, silently, and only in part where the compiler inlines the
  operation (ADR-0002, "Which shim is used"). A foreign that `Main` reaches and
  nothing supplies stops `purejl`. `conformance/foreign-files/run.py` holds
  this, on both lanes.
- The core shims live as Haskell string lists, not in forked libraries
  ([ADR-0013](docs/design-decisions/0013-core-foreigns-in-the-backend.md)), so
  every shim edit costs a GHC rebuild. They are held to the package set in
  the kit's `corpus/spago.yaml`, and nothing else records that. So a kit pin
  can move the package set, and then the shims move with it.
- A library cannot declare the Julia packages its foreigns import; the program's
  `julia-env/` must list them
  ([ADR-0014](docs/design-decisions/0014-declaring-julia-packages.md), open).

**Commands:**
- `stack build`
- `bin/purejl`: the compiler every lane runs, and the one place that names it:
  this checkout's build, or the binary `PUREJL` names. `bin/purejl --which`
  says which, and every lane prints that first.
- `bin/conformance.sh`: the gate; CI runs exactly this.
- `python3 "$(bin/kit)/judge/run.py" --adapter test-suite/adapter.toml`: the
  differential suite, both lanes. `--lane purejl` for one, `--skip-build` to
  reuse the build, a module name to run only that.
- `cd perf && python3 run_perf.py` (`--repeat`, `--update-baseline`) and
  `perf-seam/run_seam.py`: the canaries.
- `conformance/run.py`: programs that judge the backend, run inside
  `bin/conformance.sh`. `conformance/repr-canary` pins ADR-0001's
  representation table; `conformance/glassbox` regenerates Glassbox's
  conformance vectors on Julia and must match them byte for byte.
- `conformance/foreign-files/run.py` (`--backend-jl` for both lanes): where a
  module's foreign file is found, and what happens when there is none. Also run
  by `bin/conformance.sh`.
- `bin/demos.py`: **the demo lane** (November 2026). Rebuilds every example
  and holds the data file it writes to the committed copy the site draws
  from, exactly or within a stated tolerance. Two examples also run on Node and on the BEAM
  (`numexpr-edsl-node`, `-beam`, and `catlab-portable`'s pair), where the
  BEAM's numbers must be the same doubles as Node's; that needs Erlang on
  PATH and `npm ci` in `examples/numexpr-edsl/beam`. CI runs it with `--strict`. `--record NAME` rewrites a
  committed copy, which is a deliberate act: say why in the commit message.
  A workspace no gate runs is named in its `NOT_CHECKED` with the reason, and
  the lane fails on one that is neither run nor named.
  Until this lane existed nothing gated the examples, and a review found
  claims on the site the code did not support. An example with no entry in
  `bin/demos.py` is an example nothing vouches for.
- `bin/lane.py`: **the engine of both** tables above: how an entry is built,
  run and compared. It takes the table and its directory from the caller, so
  the examples can move to a repository of their own and still import this
  one file. Change what "held" means here, never in a table.
- `bin/portability-index.py`: which libraries need foreigns Julia doesn't
  supply.

The Haskell and PureScript toolchain comes from Nix via `.envrc`. Run
`stack` inside that shell, because a build outside it fails. **That shell
has no `julia`**: put one on PATH yourself, for example Nix's `julia-bin`,
or the `purejl` lane fails at its first module. CI pins GHC 9.8.4 to match
`lts-23.18`. Don't let it float. CI takes 20–30 minutes, mostly Julia
compiling.

**Known traps:**
- The scrutinee name `__v__`, and the runtime's `_tco_*` and
  `_pattern_fail`, are legal PureScript identifiers, so a user binding can
  shadow them.
- A `case` with k guarded alternatives emits 2^k copies of its fall-through.
- The optimizer lane takes `purescript-backend-optimizer` as a sibling
  checkout at the commit in `bin/optimizer-pin` (`4810dc0`; upstream
  `b8d96a9` broke the lane). At any other commit the lane prints **NOT RUN**
  rather than testing something unpinned. Move the pin in its own PR, with
  the lane green at the new commit.

