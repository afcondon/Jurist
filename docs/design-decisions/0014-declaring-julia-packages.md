# 0014. A library cannot yet declare the Julia packages it needs

- Status: Proposed (an open problem; nothing is decided)
- Date: 2026-12-22

## Context

A Julia-shaped library ([0007](0007-julia-shaped-libraries.md)) has a foreign
file that imports Julia packages. `petri-julia` needs AlgebraicPetri,
LabelledArrays and OrdinaryDiffEq; `numexpr-solvers` needs ten. The library has
nowhere to say so that any tool reads. The program that takes it must list them in
its own `julia-env/Project.toml`, and nothing checks that it has.

The only record is prose in the library's `spago.yaml` description, and it is
already wrong once: `numexpr-staging` needs RuntimeGeneratedFunctions and does not
say so.

When a package is missing, the build succeeds. The failure comes when Julia loads
the program: a shim is `include`d as its module loads, so the import fails before
`main` runs, whether or not the program would have used that library.

This does not hurt yet. Every taker is in ~~this repository~~, commits its
`Manifest.toml`, and is rebuilt by the demo lane.

> **Note, 2026-12-23.** Every taker is now in `jurist-examples`, beside the
> libraries it takes ([0015](0015-examples-in-their-own-repository.md)). The rest
> of the paragraph holds there.

## Decision

None. This record states the gap and the options.

1. **A file beside the library's source, which `purejl` gathers** into a
   `Project.toml` for the program. It is data, and it could carry version bounds.
   - `purejl` knows a module's source path but not its package's root, so the
     file has to be found from the module. It has to be under `src/` in any case:
     as far as we can tell the registry packages little else (the inference in
     0007's last addendum).
   - Bounds from two libraries have to be merged. Julia's own resolver can do
     that, but `purejl` does not run Julia today.
2. **A field in `spago.yaml`.** Not available as spago stands: 1.0.5 refuses an
   unknown field at the top level, under `package` and under `workspace` (tried on
   2026-12-22). It would need an upstream change.
3. **A check that fails the build** when a shim imports a package the environment
   lacks. It needs no declaration, so it cannot go out of date.
   - `purejl` would have to find the `import` and `using` lines in Julia text, and
     know which names are Julia's standard library.
   - It would have to be told which environment the program will run in. Today that
     is chosen when Julia is started (`--project`).
   - It finds a missing name, never a wrong version.
4. **Leave it to the program**, as now. It costs nothing and gives each program
   control of its versions. The taker learns of a missing package from a load
   error.

Options 1 and 3 can be combined.

## What would decide it

- **A taker outside this repository.** Until there is one, option 4 costs nobody
  anything.
- **One program taking two libraries whose version needs conflict.** That would
  show whether names are enough or bounds are needed, which separates 3 from 1.

Whatever is chosen should be settled before a Julia-only library is offered to
anyone else.

## Consequences

Until then, a binding library's description must list its Julia packages, and its
taker must copy them by hand.
