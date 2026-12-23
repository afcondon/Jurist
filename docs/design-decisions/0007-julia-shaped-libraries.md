# 0007. Julia-shaped libraries: descriptions across, handles back

- Status: Accepted (2026-06-09)
- Date: 2026-06-08

## Context

Jurist's motivating force is leveraging Julia's numeric engine — the
specializing JIT, BLAS/LAPACK, DifferentialEquations / DynamicalSystems /
Catlab. The question this record settles in principle (and the design note
[`../julia-shaped-libraries.md`](../julia-shaped-libraries.md) develops in
full) is *how* an FFI-heavy library should be shaped so PureScript gains those
powers without paying the curried-Dict glue cost (~325 ns/call,
[0001](0001-runtime-representation.md)) on every operation, and without making
Julia's specializer interpret foreign closures.

## Decision ~~(Proposed)~~

Adopt the **"descriptions across, handles back"** doctrine as the shape for all
Julia-leveraging libraries:

1. PureScript builds a typed *description* (a typed handle, or an eDSL term —
   tagless-final / row-typed, the [ADT-precision](0001-runtime-representation.md)
   and HATS sensibility);
2. the seam is crossed **once**, carrying the description;
3. Julia computes/metaprograms it natively (BLAS, `ModelingToolkit`,
   `RuntimeGeneratedFunctions`);
4. results return as **handles** to Julia-owned data, scoped to an ST-style
   region (rank-2 `run`, so they cannot escape) _(only Tier 1's are; see the
   note of 2026-12-22 under Consequences)_;
5. an explicit `freeze` / `sample` materializes data back into PureScript.

**Callbacks across the seam are the anti-pattern** — a PS closure per inner-loop
evaluation is both slow (the glue cost) and opaque to the specializer. Tiers:
**1** typed ST arrays/matrices, **2** the `NumExpr` / `SystemSpec` eDSL onto
Symbolics/MTK, **3** Catlab / AlgebraicJulia.

~~Status is **Proposed** because only Tier 1 is built; Tier 2+ will promote it.~~

> **Note, 2026-12-22.** Accepted since 2026-06-09, when Tier 2 landed (the
> progress notes below); the index went on saying Proposed until today. Tier 3
> followed on 2026-06-10 (`0f57805`). Nothing re-ran any of it until
> 2026-11-19, when the demo lane (`bin/demos.py`, Jurist#10, `e948f52`) began
> rebuilding the examples and holding them to committed output. CI runs it.

> **Progress (2026-06-09):** Tier-2 increments 1 & 2 landed —
> `examples/numexpr-edsl`.
> - **Increment 1** (`Data.NumExpr`): a numeric-expression ADT with
>   `Ring`/`Semiring` ergonomics crosses the seam once (folded through
>   handed-in Julia builders, ADR-0002) and Julia metaprograms it into a native
>   function via `eval` of a generated lambda. A pure PS interpreter gives the
>   reference semantics; the Julia-compiled function matches it byte-for-byte.
> - **Increment 2** (`Data.SystemSpec`): a row-typed system of ODEs — state
>   space and params are PureScript rows, RHS accessed by typed field
>   (`s.x`/`p.sigma`; a misspelt field is a compile error). The vector field is
>   compiled to native Julia and integrated by a native RK4 loop; the Lorenz
>   system reproduces the independent `lorenz-leaf` RK4 (maxZ ≈ 47.83). This is
>   the "Native" evidence-category keystone (Marginalia 220).
>
> (The `record`-package shims the row-typed surface needs — Record.Builder,
> Record.Unsafe.Union — are now built-in `purejl` shims as of 2026-06-09.)

> **Progress (2026-06-09): Tier-2 increment 3 — ModelingToolkit denotation.**
> `Data.MTKSystem` denotes the *same* `SystemSpec` into ModelingToolkit instead
> of the hand-written RK4. The seam is unchanged — PureScript hands across the
> ordered variable names and one RHS `JExpr` per equation (the increment-1
> currency); Julia binds them to Symbolics variables, evaluates the Exprs into a
> symbolic `System`, `mtkcompile`s it, derives the **analytic Jacobian**
> (`calculate_jacobian` — derivatives never written in PureScript), and solves
> with SciML's default adaptive polyalgorithm (auto-switching to a stiff method
> via the Jacobian). The MTK-solved Lorenz matches the increment-2 RK4 /
> `lorenz-leaf` envelope (maxZ ≈ 47.69 vs 47.83 — chaotic, so envelope-agreeing
> not bit-identical), and a genuinely **stiff** Robertson system is solved
> cleanly (mass conserved Σy = 1.0) — something the fixed-step RK4 can't do.
> This is the first non-stdlib Julia dependency (a dedicated `julia-env/`,
> ModelingToolkit v11). `MTKField`/`Solution` are opaque handles; the `Solution`
> samples the dense interpolant lazily (`sampleAt`/`finalState`/`maxComponent`)
> — the "handles back" half, indexed **symbolically** so it is robust to
> `mtkcompile` reordering the unknowns. MTK uses RuntimeGeneratedFunctions
> internally, so increment 3 has no `invokelatest` boundary.
>
> With increment 3 landed, the doctrine is demonstrated across all of Tier 1,
> Tier 2's hand-rolled path, and Tier 2's full symbolic-stack denotation.

> **Progress (2026-06-09): RGF cleanup — status now Accepted.** `Data.NumExpr`
> and `Data.SystemSpec` now compile their staged lambdas with
> `RuntimeGeneratedFunctions` (`@RuntimeGeneratedFunction`) instead of
> `Base.eval` + `Base.invokelatest`: the generated functions are native,
> specialize on their argument types, and are callable in the current world age,
> so the per-call `invokelatest` boundary is gone from the hot loops. Results are
> byte-identical (increment-1 staging faithful; increment-2 Lorenz maxZ 47.834).
> The doctrine is now realised end-to-end with no interpreter/world-age glue on
> any tier, so this ADR is **Accepted**.
>
> Future extensions (not blockers): windowed `SolutionHandle` streaming, and
> Tier-3 (Catlab / AlgebraicJulia).

> **Progress (2026-06-09): Tier-2 increment 4 — DAEs + a Hylograph frontend.**
> `Data.DAESystem` extends the row-typed surface from ODEs to
> **differential-algebraic** systems: a third row of *algebraic variables* with
> no time derivative, plus one closing *constraint* per algebraic variable (the
> constraint lambda returns a `Record alg`, so the count is pinned by type). The
> demo is a double pendulum in Cartesian coordinates; MTK denotes it (state and
> algebraic vars are both functions of `t`, params are not), `mtkcompile`s an
> index-1 DAE keeping the tensions as algebraic unknowns, and `Rodas5P` — an
> implicit stiff integrator — holds the rigidity constraints by Newton iteration
> at every step (rod drift ~2.8e-8 through fully chaotic motion; the result
> crosses back to PureScript, which computes the drift). This is squarely in
> Julia-exclusive territory: `scipy.solve_ivp` has no DAE/algebraic-variable
> support, and the WASM backend has neither a symbolic stack nor an implicit
> solver. The validated formulation uses the *acceleration-level* constraint
> (nonsingular, dividing by `Lᵢ² ≠ 0`) rather than full automatic index reduction
> to an ODE, which introduces a coordinate singularity when a rod is vertical.
>
> The trajectory is materialised to JSON (`dumpFramesJSON`, Julia-side) and
> rendered by **`examples/numexpr-edsl/viz`** — a standalone Hylograph (HATS)
> Halogen app, its own spago workspace on registry set `77.5.0`, connected to the
> backend only by that file. It is a pure *player*: per-tick it advances a frame
> index and re-renders the rods, joints, and bob-2 trail as a declarative SVG
> tree. The chaotic curve drawn in the browser is one it could never have
> integrated — the cross-runtime thesis made visible (one typed description; the
> Julia runtime computes; a PureScript/JS runtime draws).

> **Progress (2026-06-09): overhead benchmark — the staged abstraction is free.**
> ~~`examples/numexpr-edsl/bench/overhead.jl`~~
> `examples/numexpr-edsl/julia/bench/overhead.jl` measures the keystone question: does
> describing a computation in PureScript and crossing the seam once cost anything
> in the hot loop versus hand-written Julia? It integrates Lorenz with one RK4
> loop over three RHS variants (min over 80 samples, post-warmup). Result: a
> single **fused** RuntimeGeneratedFunction over the state/param vectors runs at
> **1.006× hand-written Julia** — the abstraction is free, because the seam is
> crossed once at staging and the hot loop is native Julia calling native code.
> The benchmark also exposed that the *naive* staging shape (N per-equation RGFs
> in a `Vector{Any}`, called `f(args...)` with a runtime-length splat) was ~**21×**
> slower — a per-evaluation dynamic dispatch + splat. `compileFieldJ` was changed
> to emit the fused lambda; Lorenz maxZ is unchanged (47.834). This validates the
> doctrine quantitatively: the cost is in callbacks-per-element (the rejected
> anti-pattern), not in a typed description that compiles once. (This isolates
> FFI/staging overhead, not "Julia vs Python" — that cross-runtime comparison,
> native specialised RHS vs a per-step `scipy` Python callback, is separate.)

> **Correction (2026-12-22): that benchmark does not measure the shipping
> path.** `overhead.jl` writes its "staged" variants by hand, in the shape the
> foreign file emits, and runs nothing that PureScript produced. So 1.006× is a
> figure for that shape, from June 2026, not re-run since, and "the staged
> abstraction is free" is more than it shows. (The bench's README has said so
> since 2026-11-20.) What has been measured on code PureScript emitted is
> `examples/staged-integrator/compare-with-hand-kernel.jl`: 0.92 and 1.16 of
> the hand-written time for the stability atlas's two kernels (M4, 4 threads,
> 2026-11-20). Neither is gated.

> **Progress (2026-06-10): the description runs on a second runtime — Node.**
> The doctrine's "develop-anywhere" claim — a typed description carries a
> *pure* denotation that needs no Julia — is now realised literally in the build
> graph, not just asserted. `examples/numexpr-edsl` was split into three spago
> workspaces: a backend-agnostic **`core`** package holding the FFI-free
> description (`Data.NumExpr` — ADT + `eval`/`render`; `Data.SystemSpec` — the
> row-typed surface + `integratePure`, a pure-PureScript RK4), and two
> denotation workspaces that each depend on `core` by path. The Julia foreign
> imports moved out of the shared modules into companion **`*.Julia`** modules
> (`Data.NumExpr.Julia`, `Data.SystemSpec.Julia`) in the **`julia/`** workspace
> (purejl backend, unchanged behaviour). A new **`node/`** workspace depends only
> on `core` and runs `integratePure` on the **stock JavaScript backend** — no
> Julia, no FFI: the *same* `lorenz` description integrates to `maxZ
> 47.833954…`, in the chaotic envelope and matching the Julia native RK4's
> 47.834. Lorenz's RHS is pure +,−,× (no transcendentals), so the two runtimes
> run identical IEEE-754 doubles in identical step order — the cross-runtime
> agreement is exact, not merely close. This is the "same typed API deploys
> in-process and elsewhere" consequence below, made concrete for a second
> backend.
>
> **And a third — the BEAM (same session).** A `beam/` workspace runs the same
> `integratePure` on the Erlang VM via `purs-backend-erl` (stock `purs` → CoreFn
> → Erlang), depending only on `core` against the purerl `erl-0.15.3` package set.
> Result: `maxZ 4.78339540885981975293e+01` — the *same* IEEE-754 double as the
> Node run, first/last states bit-identical. One typed `lorenz` description, three
> pure runtimes (Julia / Node / BEAM), one orbit. The one wrinkle: `core`'s
> reference interpreter needs the transcendental primitives (`sin`/`pow`/…), and
> the package sets disagree on where they live (`Data.Number` on the modern JS
> sets and purejl; the deprecated `Math` on the purerl set). Rather than fork
> `core`, it now declares those six as its only `foreign import`s, shimmed one
> line per backend (`.js` → `Math.*`, `.erl` → `math:*`, `.jl` → `Base.*`) — the
> irreducible machine math behind a uniform interface, the textbook use of FFI.
> Lorenz invokes none of them, so the cross-runtime agreement is exact regardless.

> **Progress (2026-06-11): — and a fourth: Python.** A `python/` workspace runs
> the same `integratePure` on CPython via the rebooted sibling backend
> (`purescript-python-new`, "purepy", same-day at 422/426 on the shared
> conformance corpus — its ADR-0001/0002). Same arrangement as `julia/`
> (`backend: cmd "true"`, shims in `ffi-py/` — core's six math foreigns are one
> line each, the `.py` row of the per-backend table). Result: maxZ
> `47.8339540885982` and output **byte-identical to the Node run** except the
> two banner lines naming the runtime — same IEEE-754 doubles, same JS number
> formatting, same `deferred —` verb renders. One typed `lorenz` description,
> four runtimes (Julia / Node / BEAM / Python), one orbit. The Python column is
> the matrix's natural *middle* tier — and its first production verbs landed
> the same day: `exprLatex`/`gradientLatex` answer `Computed` via sympy (the
> NumExpr tag-tuple walks once into a sympy expression; the showpiece gradient
> prints `20 x - y + \frac{1}{x} | - x + \cos(y)`, real CAS output on the
> Python runtime), while `provenRoots` (certification), `solveDAE`, `knapsack`
> and `validateUnits` stay honestly `Deferred`. One `VerbsDemo` run now shows
> the guess-vs-proof gradient across tiers. The remaining middle-tier verbs
> (lambdify+Radau integrate, sympy polynomial-case root proofs) are designed
> in `purescript-python/docs/python-shaped-libraries.md`.

> **Progress (2026-06-10): "descriptions *back*" — two Julia-only demos on the
> same eDSL.** The doctrine's return half is usually a *handle* to Julia-owned
> data; these two increments show the richer case where what crosses back is
> itself a *description* or a *certificate*, computed by a Julia library the JS /
> WASM backends have no equivalent of.
> - **Increment 5 — differentiation round-trip** (`Data.Differentiate`). Hand a
>   `NumExpr` across; Julia binds its variables to Symbolics scalars,
>   differentiates symbolically, and returns the derivative **as LaTeX**
>   (`Latexify`) — the chain rule and fractions typeset, never written in
>   PureScript. A KaTeX page (`diff-viz/`) renders the showpiece gradient and the
>   Lorenz analytic Jacobian.
> - **Increment 6 — rigorous root finding** (`Data.Roots`). Hand a single-variable
>   `NumExpr` to `IntervalRootFinding`; it returns **proven** root enclosures, each
>   certified unique, the search exhaustive (none missed) — and "no roots" is
>   itself a proof. The same JExpr becomes a single-var RGF that runs on Float64
>   *and*, because IntervalArithmetic overloads the ops, rigorously on a *box*.
>   `roots-viz/` plots each curve with its proven roots; `x²+1` proven to have none
>   is the discriminator a `scipy`/JS solver can't produce.
>
> Both are the un-dismissable case (memory `demos-must-be-undismissable`): the
> *substance* — symbolic differentiation, validated numerics — is the only-Julia
> part, while the presentation (KaTeX) is deliberately good-enough, not gold-plated.

## Consequences

- Tier 1 is implemented and verified — `examples/st-number-vector`
  (`STNumberVector` over `Vector{Float64}` + BLAS, `STMatrix` over
  `Matrix{Float64}` + LAPACK factorizations). The region discipline and the
  `freeze`-only materialization hold; the FFI obeys [0002](0002-ffi-shim-doctrine.md).

  > **Note, 2026-12-22. The region discipline is Tier 1's alone.** Decision 4
  > reads as a rule for every tier. The handles of Tier 2 (`Field`,
  > `MTKField`, `Solution`, `DAEField`, `DAESolution`, both `Compiled`) are plain
  > opaque types used in `Effect`, with no region parameter, so nothing stops one
  > escaping. The Tier 3 bindings (`petri-julia`, `pattern-julia`,
  > `migration-julia`, `code-graph-julia`) return no handle at all: they answer
  > with materialised arrays. Decisions 1 to 3 hold in both tiers.
  > Whether 4 should be extended or narrowed is open.

- Units, sizes, and uncertainty all land on the Tier-2 eDSL (same staging:
  structure crosses once, propagation stays Julia-side) rather than on a
  closure-per-element API.
- The same typed API is intended to deploy in-process (this backend) and, over
  the wire, as a remote-handle protocol — region types then expressing
  *placement*, not just lifetime.

## Alternatives considered

- **Thin API wrappers over Julia libraries.** Rejected as the *shape*: they
  push a callback per evaluation through the seam, defeating specialization and
  paying the glue cost in the hot loop — the exact failure this doctrine avoids.
- **A general `mapNum :: (Number -> Number) -> …`.** Rejected for the same
  reason at micro scale; replaced by a vocabulary of fused kernels plus the
  Tier-2 eDSL for the general case.

## Addendum (2026-06-10): `Answer` — the typed IOU for production verbs

The "one description, many denotations" doctrine raised an honest objection:
why have an interpreter on Node/the BEAM at all if it can't do the powerful
thing? The answer now in the code (`examples/numexpr-edsl`):

- **`Data.Answer`** (core, FFI-free): `data Answer a = Computed a | Deferred
  String`. A production verb evaluated where its production interpreter
  doesn't exist returns a typed IOU — never fake data (an empty array from a
  stubbed `provenRoots` would be indistinguishable from "proven: no roots",
  the exact lie the verb exists to prevent). The type forces every host to
  handle the pending case.
- **`Data.Verbs`** — the portable verb surface, supplied per workspace
  (module-level backend selection, the same trick as core's per-backend math
  shims, one level up). Node/BEAM: every verb answers `Deferred` with a
  `render` of the description it would consume. Julia: the same signatures
  wrap the real interpreters (`Data.Differentiate`, `Data.Roots`) in
  `Computed`.
- **`VerbsDemo`** — byte-identical module in all three workspaces. Verified
  2026-06-10: Node and the BEAM print `deferred — ∇[10x² − xy + sin y +
  log x] …`; Julia prints the real Symbolics gradient and the proven
  enclosure `[2.0945514815072483, 2.0945514815774047]` (unique) for x³−2x−5.

This recovers the develop-anywhere story honestly: the host (browser/Hylograph,
BEAM/live-rig, ShapedSteer) holds, type-checks, renders and pipelines the
description — heavy cells marked pending — and the Julia leaf fills them in.
`Deferred` is the DAG-node placeholder ShapedSteer wants, arrived early. The
verb taxonomy this implies: *same answer, cruder* (eval/integrate — real pure
dummies exist), *guess vs proof* (roots/optima — any runtime can answer, only
Julia can prove), *no dummy possible* (DAE/stiff — the irreducible core).

## Addendum (2026-06-11): every production verb graduated; `Answer` extracted

The remaining six verbs now answer `Deferred` on Node and the BEAM — the
interpreter matrix on the site has no "not yet stubbed" chips left.
Restructuring that made it honest (every dashed chip is a real run, not a
claim):

- **`answer`** (`examples/answer/`) — `Data.Answer` extracted from
  numexpr-core into its own FFI-free package: the IOU is family-wide, not
  NumExpr-specific. Referenced by path from every workspace that has a
  `Data.Verbs`.
- **`Data.DAESpec`** hoisted into numexpr-core (the pure half of the old
  `Data.DAESystem`: the row-typed spec, `daeSystem`, the accessors). The
  julia workspace keeps the foreign half. So `solveDAE` can be *described*
  anywhere and *solved* only where ModelingToolkit lives.
- **numexpr `Data.Verbs`** gains `jacobianSource` (now spec-level — it takes
  the `SystemSpec`, not an MTK handle), `solveDAE` (answers the differential
  state at `t1`, in row order), and `knapsack`. `VerbsDemo` (still
  byte-identical ×3) exercises them: Node/BEAM print three more `deferred —`
  lines; Julia prints the real MTK Jacobian, the pendulum's final state
  (x² + y² = 1.0 to 7 digits — the rod stayed rigid), and the certified
  optimum `[18.0, gap 0.0, proven]`.
- **Catlab examples split** (petri-catlab, catlab-patterns,
  catlab-migration): each is now `core/` (pure description language + the
  demo models as shared values — `sir`, `depGraph`/`circular`, `codeGraph`)
  plus the julia workspace (`Data.X.Julia` foreigns and a `Data.Verbs`
  wrapping the real call in `Computed`).
- **`examples/catlab-portable/`** — node and beam workspaces that import the
  *same model values* from those cores and run `odeLaws` / `matches` /
  `moduleGraph` against a `Deferred`-answering `Data.Verbs`. Output verified
  byte-identical between Node and the BEAM (the new stubs avoid `show`ing
  floats, dodging purerl's verbose float rendering).

## Addendum (2026-12-22): library modules apart from programs

The Julia denotations that other code could take are now packages of their
own, with no `Main` and no `Data.Verbs`: `st-numeric`
(`examples/st-number-vector/numeric`), `quantity-julia`
(`examples/dimensioned/julia`), `petri-julia` (`examples/petri-catlab/julia`)
and `numexpr-solvers` (`examples/numexpr-edsl/solvers`). The workspace that
held each one keeps the program and takes the package by path. Where the
sections above say a `julia` workspace holds the foreign half, read these
packages for those four.

A package cannot declare the Julia packages its foreign files import; the
program's `julia-env/` supplies them, and the library's `spago.yaml` lists
them in its description.

> **Note, 2026-12-22.** Three more followed the same day: `migration-julia`
> (`examples/catlab-migration/julia`), `pattern-julia`
> (`examples/catlab-patterns/julia`) and `code-graph-julia`
> (`examples/catlab-schema/julia`). The last holds its types and its binding
> in one module, `Data.CodeGraph`, so unlike the others it has no FFI-free
> half that could be taken alone.

> **Correction (2026-12-22).** "The library's `spago.yaml` lists them" holds
> for seven of the eight binding libraries. `numexpr-staging` needs
> RuntimeGeneratedFunctions and its description does not say so. The gap has
> its own record, [0014](0014-declaring-julia-packages.md).

## Addendum (2026-12-22): what the sections above say that has moved

- **Paths and packages.** `examples/numexpr-edsl` was three workspaces in June.
  It is now `core` (`numexpr-core`: the descriptions and `integratePure`),
  `interpreter` (`numexpr-interpreter`: `Data.NumExpr.Program` and
  `Data.Simulation`, which need ST), `staging` and `solvers` (the Julia
  libraries), and the programs `julia`, `node`, `beam` and `python`. The `Data.*`
  modules named above are in `solvers`, except `Data.NumExpr.Julia`, which is in
  `staging`. No example has an `ffi-jl/` any more. `python/` keeps `ffi-py/`.
- **The BEAM column was broken from 2026-11-19 to 2026-12-22.** `numexpr-core`
  had taken a dependency on `st`, which the purerl package set lacks, and
  nothing ran that column. Splitting `interpreter` out repaired it
  (`9f4a8bd`).
- **Which runtimes are held.** The demo lane runs Julia, Node and the BEAM, and
  the BEAM's doubles must equal Node's. `python/` is not run by any gate here,
  because it needs `purepy`; that column's claims rest on June 2026. Its backend
  is the directory `purescript-python`, renamed from `purescript-python-new`.
- **`lorenz-leaf` is no longer an independent check.** Its hand-written Julia RK4
  was removed on 2026-11-20 (`656b72e`): the example is now a `Data.Simulation`
  description compiled through `numexpr-staging`. The June comparisons above
  were against the old one.
- **`catlab-portable`** is one source package with a `node` and a `beam`
  workspace over it, both in the demo lane. There `odeLaws` now answers
  `Computed`, because the laws are read off the net in plain PureScript; the other
  verbs still answer `Deferred`.
- **`viz`** is on package set 87.4.0, not 77.5.0.

## Addendum (2026-12-22): which of these libraries the registry can take

The PureScript registry checks a package by compiling it with plain `purs
compile`, for JavaScript, which needs a `.js` file for every module with foreign
imports. So a library that carries `.js` foreigns as well as its others can be
published there, and a Julia-only one cannot.

- **Multi-backend libraries** go to the registry. `numexpr-core` is the case in
  hand: its six math functions have `.js`, `.jl` and `.erl` beside the source.
  It is not published yet.
- **Julia-only binding libraries** (the eight above) stay unpublished until
  there is an overlay package set to put them in. Whether to build one is
  deferred until someone outside this repository wants one of them.

That a co-located `.jl` survives publication is an **inference**. The registry's
packaging code includes everything under `src/` (`includedGlobs` in
registry-dev), and a local simulation of the installed layout
(`.spago/p/<name>-<version>/`) built and ran. No registry package carrying a
`.jl` has been published or fetched.

## Addendum (2026-12-23): the libraries and their programs left this repository

Everything this record places under `examples/`, and the demo lane
(`bin/demos.py`) that holds it, is in the repository
[jurist-examples](https://github.com/afcondon/jurist-examples), at the same paths
([0015](0015-examples-in-their-own-repository.md)). The doctrine stays here,
because it says how to write a library for this backend. The figures and claims
above are held by that repository's lane and no longer by this one's CI.
