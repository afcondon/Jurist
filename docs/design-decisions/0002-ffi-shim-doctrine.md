# 0002. FFI shim doctrine: real-JS foreigns and representation independence

- Status: Accepted
- Date: 2026-06-08

## Context

A PureScript module with `foreign import`s needs a Julia counterpart
(`Module_Name_foreign.jl`). Two failure modes have to be designed out:

1. **Guessing semantics.** A shim author who reconstructs what a foreign
   "should" do — or who copies another backend's shim — gets the edge cases
   wrong (empty patterns, out-of-range indices, `NaN`/`-0.0`, the sign
   convention a PS caller re-inverts). The reference JS foreign modules in
   `.spago/p/` are the ground truth.
2. **Leaking the representation.** [0001](0001-runtime-representation.md)
   encodes ADTs as ~~tag-tuples and records as `Dict{String,Any}`~~ `PSData` and
   records as `PSRecord` (since October and November 2026). A shim that
   writes `("Nothing",)` or `Dict{String,Any}("l"=>…)` by hand couples user
   code to a compiler-internal encoding that may change, and undercuts the
   uniformity that makes a PS-skinned polyglot system worth building.

There is a tension to resolve with (2): Jurist's whole purpose is to complete
a computation in one go on the Julia runtime. If producing a PureScript
`Maybe`/record result forced a round-trip back into a PS interpreter, the rule
would fight the motivating force.

## Decision

**Read the real JS foreign; mirror its exact semantics.** Translate only the
indexing base (PS 0-based → Julia 1-based) and `Base.`-qualify any name the
module shadows. Saturated `Fn`/`EffectFn` foreigns are genuine multi-argument
Julia functions.

**Do not depend on — or force a user to depend on — the runtime
representation of a PureScript ADT or record.** Use the JS backend's own
pattern (`Data.Array.indexImpl(just, nothing, …)`):

- **Producing** a PS ADT/record in a shim → have the PS side hand the
  constructor / record-builder *in* as an argument and call it.
  `cholesky = choleskyImpl Just Nothing`;
  `lu = luImpl (\l u p -> { l, u, p })`.
- **Consuming** a PS ADT in a shim → take the *eliminator* (`maybe`, `either`)
  in; never destructure the tuple.
- Only the **primitive contracts** of [0001](0001-runtime-representation.md)
  may be assumed: Number↔Float64, Int↔Int64, String↔String, Char↔Char,
  Array↔Vector, Effect/ST↔nullary thunk, Unit↔`nothing`.

**Exception — the core library shims.** The built-in shims for `Data.Array`,
`Data.Maybe`, `Data.String`, … are co-maintained with the code generator and
*are* the backend's standard library; they legitimately encode the
representation. The representation-independence rule governs **user, example,
and Julia-shaped-library** shims.

## Consequences

- The tension dissolves: after compilation `Just`, `Nothing`, and a
  record-builder lambda are *ordinary Julia closures living in the Julia
  runtime* (~~`Just = (v0) -> ("Just", v0)`~~ a closure returning a `PSData`, in
  the generated `Data_Maybe.jl`).
  Julia runs the whole computation and calls the handed-in closure to assemble
  the result — no interpreter round-trip, no re-boxing across the seam. The
  doctrine strengthens to **"constructors across, handles back."**
- A change to the ADT/record encoding (e.g. a future move to struct ADTs)
  breaks only the co-maintained core shims, never user code.
- Verified in `examples/st-number-vector` (the library is its `numeric/`
  package, `st-numeric`, since 2026-12-22; `Data.STMatrix`'s `cholesky`
  returning `Maybe` and `lu` returning a record); the indefinite-matrix case
  yields `Nothing` with no hand-written tag-tuple anywhere in the shim.

> **Note, 2026-12-23.** ~~`examples/st-number-vector`~~, and every other path under
> `examples/` in this record, is now in the repository `jurist-examples`
> ([0015](0015-examples-in-their-own-repository.md)). The two library shims that
> return a literal `Dict{String,Any}` (last note on records below) went with
> it, so no gate here compiles them.

> **Hazard found 2026-07-31 — a shim cannot reach another module's shim.**
> A shim is `include`d INTO its owning module ([0006](0006-module-layout-loader.md)),
> so `Effect_Exception_foreign` is a *file*, never a module, and
> `Effect_Exception_foreign.PSError` does not resolve from anywhere. The
> `Test.Assert` shim wrote exactly that, which turned every FAILING assertion on
> Julia into an `UndefVarError` instead of the assertion message. It survived
> unnoticed because the line only runs when an assertion fails — the corpus's
> passing tests never reach it, and the differential suite has no failing
> assertions by construction. Found only when `TCOMutRec` got far enough to fail
> an assertion for a *different* reason.
>
> This is the same shape as the `Base.`-qualification hazard already recorded
> above, and gets the same rule: **a shim may depend on the runtime and on its
> own module's generated names, and on nothing else.** Where a shim needs an
> exception, throw a plain `Base.ErrorException` — under this ADR's doctrine a
> native Julia exception already IS an `Error`, so `catchException` and
> `checkThrows` treat the two alike, and it mirrors what the JS foreign does
> (`throw new Error(message)`).

## Residual dependency: acknowledged and pinned

"Constructors across" decouples user-shim **authoring** from the encoding —
if ADTs became structs, `Just`/`Nothing` would recompile to build structs and
`choleskyImpl Just Nothing` would keep working untouched. But the port as a
whole stays **irreducibly bound** to the codegen's translation of `Maybe` (and
every ADT/record):

- all generated pattern-matching is written against it (`__v__[1] == "Just"`);
- the co-maintained core shims encode it by exception;
- even the mild assumption that `Nothing` is a first-class handable value and
  `Just` a callable is a representation assumption at the FFI boundary.

This cannot be designed away **given the efficiency goal**: the only
representation-agnostic way to *consume* an ADT inside a shim is to pass
eliminators (`maybe`, `either`), which reintroduces a PureScript closure per
element across the seam — the callback anti-pattern that defeats the entire
reason for compiling to Julia. So the honest posture is *acknowledge and pin*,
not eliminate.

**The pin is a representation canary** (`examples/repr-canary`): a white-box
guard that hands compiled PS values to a Julia shim asserting their raw shape
(`Just x` is `("Just", x)`, `Nothing` is `("Nothing",)`, records are
`Dict{String,Any}`, newtypes are erased, `Effect` is a 0-arg thunk, `Array` is
a `Vector`) and `Base.error`s on any drift. Verified: a deliberately corrupted
expectation aborts the run with a non-zero exit and a `REPRESENTATION DRIFT`
message. If `purejl` ever changes an encoding, this fails first and loudly,
forcing a conscious update of the co-maintained shims rather than letting
hand-written FFI break silently. ~~It belongs in the CI conformance lane.~~ It is
in the CI conformance lane (note of 2026-12-22 below).

> **Note, 2026-11-19.** The shapes listed above are those of June
> 2026. Since the 2026-10-26 amendment to
> [ADR-0001](0001-runtime-representation.md) an ADT value is a `PSData`
> struct and an `Effect` built by `bind` is a `PSEff`. The canary was changed
> with the representation and asserts the current shapes
> (~~`examples/repr-canary/ffi-jl/Main__foreign.jl`~~
> `examples/repr-canary/src/Main.jl` since 2026-12-22, when the examples' shims
> moved beside their modules). The doctrine is unchanged:
> a user shim still never builds or inspects either.

> **Note, 2026-12-22.** A record is no longer a `Dict{String,Any}` either: since
> 2026-11-27 it is a `PSRecord` ([0012](0012-records-as-named-tuples.md)), and
> the canary asserts that.

> **Note, 2026-12-22.** The canary moved again the same day, with its shim,
> from `examples/repr-canary` to `conformance/repr-canary`: it judges the
> backend and is not an example of using it. `conformance/run.py` runs it,
> inside `bin/conformance.sh`, and holds its whole output to a committed
> transcript.

> **Note, 2026-12-22. This repository's own shims do not all follow the rule
> for records.** The Decision says a shim that produces a record is handed a
> builder. Two library shims under `examples/` return a literal
> `Dict{String,Any}` instead: `Data.MTKSystem` (`validateUnits`) and
> `Data.Simulation.Julia` (its outcome, sweep and frames). The second also
> reads its argument by field name, `spec["inputs"]`. Later records allow both:
> [0012](0012-records-as-named-tuples.md) keeps a `Dict` valid wherever a
> record is read and keeps `rec["x"]` working, and the root README tells shim
> authors to hand a JSON object back as a `Dict`. So for *records* the rule in
> force is weaker than the one written above: reading by field name and
> returning a `Dict` are supported, and what a shim must not do is test for
> `Dict` or assign into a record it was given. No record states that as a
> decision. For *ADTs* the rule stands as written, and no shim outside the core
> set and the canary builds or tests a `PSData`.

## Which shim is used: a package's own `.jl` replaces the backend's

> **Note, 2026-12-22.** This was true and unrecorded. `purejl` writes its
> built-in shims into the output directory first and copies user foreigns over
> them (`compile` and `copyUserForeign` in `Make.hs`). For each module that has
> foreign imports, the first of these that exists is used:
>
> 1. **`<file>.jl` beside the `.purs`**, found from the source path CoreFn
>    records for the module: `src/Data/Foo.purs` takes `src/Data/Foo.jl`, and
>    `src/Main.purs` takes `src/Main.jl`. Since 2026-06-19 (`9422181`).
> 2. **`ffi-jl/<Module_Name>_foreign.jl`**, the older layout. `Main`'s is
>    `Main__foreign.jl`, because the module is named `Main_` in Julia.
> 3. **The built-in shim** of that module name, if there is one.
>
> Both paths are relative to the directory `purejl` is run in. For the first
> that is harmless, since the recorded path starts from the same directory and
> reaches into a dependency's sources (`.spago/p/<package>/src/…`). The second
> is always the *taking program's* `ffi-jl/`, never a dependency's, so a
> library must keep its `.jl` beside its `.purs`.
>
> **The hazard.** The rule applies to every module, core ones included. A
> dependency that ships a `.jl` beside a core module's source, or a program with
> a `Data_Array_foreign.jl` in `ffi-jl/`, replaces that core shim for the whole
> program. Checked on 2026-12-22 with a `Data.Unit` that carried its own `.jl`:
> it won, by either route. `purejl` prints the line it prints for every user
> foreign (~~`FFI (user, co-located): Unit.jl`~~ `FFI (user, beside the module):`
> and the path) and nothing says that a built-in was replaced. ~~No gate covers
> the lookup order as such, and~~ The conformance claims are about the built-in
> shims only.

> **Note, 2026-12-22, later the same day: the order has a gate, and a foreign
> that nothing supplies is an error.** Pythia took this lookup order as its
> ADR-0006 and added both; they are now here too.
>
> *A foreign that nothing supplies is an error in `purejl`* when `Main` reaches
> the module: a message naming the module and both paths, on standard error, and
> exit status 1. Every generated module includes its foreign file, so such a
> program could never have started. The question is put to the sources and never
> to the output directory, which may hold a copy from an earlier build. With no
> `Main` there is no telling what a program will reach, and it is a warning.
> Before this it was a warning on standard output in both cases, and nothing at
> all over an output directory that held an old copy, which Julia then loaded.
> Only the file is checked, not the names in it. The rule and the messages are
> Pythia's.
>
> *HAZARD: the replacement of a built-in is partial* for the operations the
> compiler inlines ([0010](0010-saturated-calls-and-inliner.md)), as on Pythia.
> Checked with a `Data_Semiring_foreign.jl` whose `intAdd` answered 999: `a + b` at
> `Int` still added, and `sum [a, b]` was 999. `backend-jl`, where the optimizer
> does the inlining, does the same. Pinned, not endorsed.
>
> *What holds it:* `conformance/foreign-files/run.py`, a lane of
> `bin/conformance.sh`, through `purejl` and through `backend-jl`. The program has a
> JavaScript and a Julia side, so each run is compared with Node: both places,
> precedence, a library as a package of the same workspace and in the installed
> layout (`.spago/p/<name>-<version>/src/…`), replacement of a built-in and its
> partial effect, and the missing foreign with and without a stale copy. That a
> library's foreign survives publication to the registry is an inference from the
> simulated layout; none has been published.
>
> *`backend-jl` has no lookup of its own.* It takes the foreigns from `purejl`'s
> output, so it inherits the order. Nor does it notice a missing one: run alone it
> exits 0, and `purejl` is what refuses. `purejl` goes by what `Main` imports,
> before any pruning, so it also refuses a program whose missing foreign
> `backend-jl` would have pruned away.
>
> *One difference from Pythia.* `ffi-py/` is copied whole, helper files included.
> From `ffi-jl/` only the files named for a module are taken, so a shim there
> cannot `include` a neighbour by a relative path. Nothing in this repository keeps
> a shim in `ffi-jl/` any more except that lane's own fixtures.

## Alternatives considered

- **Let shims construct tag-tuples / `Dict`s directly.** Rejected: brittle and
  representation-leaking (see Context 2). Acceptable only inside the
  co-maintained core library shims.
- **A generated marshalling layer that reconstructs foreign signatures** (the
  wasm backend's ADR-0016 approach, driven by `externs.cbor`). Heavier
  machinery; Jurist's curried-closure representation makes the
  hand-it-the-constructor pattern sufficient without it. Revisit if the FFI
  surface grows beyond what manual shims comfortably cover.
