# 0015. The examples are a repository of their own

- Status: Accepted
- Date: 2026-12-23

## Context

Until now one repository held the compiler, what judges it, and the programs
written with it: a dozen examples, the demo site and the lane that rebuilds
them. The examples need Catlab, ModelingToolkit and an Erlang toolchain, none of
which the compiler does. In the run on `main` of 2026-12-22 the demo lane took
30 of CI's 48 minutes, and it ran on every push that touched any code.

## Decision

The examples, the site, the films' slides, their design notes and the demo
lane are in `jurist-examples`, with their history. This repository keeps the
compiler and everything that says whether it is right. A program is
*conformance*, and stays, when it is evidence about the backend: the
representation canary, Glassbox's vectors and the foreign-file lane are in
`conformance/`.

- **The dependency runs one way.** The examples pin a commit of this repository
  and build its `purejl`, until there is a release with binaries to pin
  instead. No gate here needs them.
- **One engine.** `bin/lane.py` stays here and the examples import it from the
  Jurist they pin, so that "held" keeps one meaning.
- **A backend change that breaks an example is found nightly, not per push.**
  `.github/workflows/examples.yaml` runs the examples' lane against this
  repository's compiler on a schedule, and on a branch when asked.

## Consequences

- A green CI here vouches for no example. A break can reach `main` and stand
  for up to a day, or until somebody reads the nightly result, since nothing
  gates on it. Whoever changes the runtime, a shim or the engine should run the
  examples' lane first.
- The parts of `bin/lane.py` that only examples use (the Node and BEAM runtimes,
  tolerances) have no test here.
- The corpus is free of foreign code, so the examples were also the only
  sizeable user foreigns CI compiled. What is left is `conformance/`: the
  canary, Glassbox's adapter and the foreign-file lane.
- Paths under `examples/` in older records and commit messages are paths in
  `jurist-examples`. Links to `Jurist/tree/main/examples` no longer resolve.

## Alternatives considered

- **Keep them here and run the lane on a schedule.** Saves the same minutes, but
  leaves programs that will never publish in the compiler's repository, and its
  issues, notices and toolchain covering both.
- **Run the examples' lane in this repository's CI after the split.** The check
  purerl's arrangement lacks, and the first plan. Dropped because it keeps the
  whole cost on every push.
- **Copy `lane.py` to both.** Two copies drift; this repository already checks
  that the runtime has no second copy, for the same reason
  ([0009](0009-two-implementations.md)).
