#!/usr/bin/env python3
"""The demo lane: rebuild every example and hold it to what it committed.

Until November 2026 nothing gated the examples. Every figure on the demo
site came from a run in June to August 2026, the runtime representation
changed underneath them in October, and nothing showed they still built. A
review found claims on the site that the code did not support. This lane is
the gate that was missing.

This file is the examples' table, and what is particular to them. How an
entry is built, run and compared is the engine's business: see the head of
lane.py, which belongs to the backend. The import below finds the engine
beside this file, or on PYTHONPATH.

The lane also checks that every file under `site/data/` is the copy the site
says it is, and that every workspace under examples/ is run here or named in
NOT_CHECKED with the reason.

Usage:
    bin/demos.py                 # every example
    bin/demos.py petri-catlab    # the named ones
    bin/demos.py --record NAME   # rewrite NAME's committed copy from this
                                 # run. A deliberate act: say why in the
                                 # commit message.
    bin/demos.py --list

Prereqs on PATH: stack (or PUREJL naming a built purejl; see bin/purejl),
purs, spago, julia, node, git, python3; for the BEAM
entries, Erlang, and `npm ci` in examples/numexpr-edsl/beam. The Julia
packages come from each example's `julia-env/` (Project.toml and the
committed Manifest.toml), installed on first use by `Pkg.instantiate()`.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import lane
from lane import Entry, Failed, Output, SameValues, Workspaces

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
SITE_DATA = ROOT / "site" / "data"

# Seconds of the pendulum run held tightly; see pendulum_check.
PENDULUM_TIGHT_UNTIL = 5.0


def pendulum_check(fresh: str, committed: str) -> tuple[bool, str]:
    """Hold a double-pendulum trajectory to what is true of it on any CPU.

    The run is chaotic: two machines that differ in the last bit of one
    step are visibly apart by its end. Measured 2026-11-19 against the M4's
    committed run, same Julia and Manifest: a Xeon runner ended 1.1e-4
    relative away, an EPYC runner 9.1e-2. No tolerance on the whole run
    survives that, and one wide enough to pass would check nothing. So:

      - everything that is not a coordinate (rod lengths, span, variable
        names, the 1200 sample times) must be equal;
      - the frames up to PENDULUM_TIGHT_UNTIL seconds, before the
        divergence has grown, must agree within 1e-6 relative;
      - every frame, to the end, must keep both rods at their lengths
        within 1e-6, which is the claim the page makes about the solve.
    """
    a, b = json.loads(fresh), json.loads(committed)
    for key in sorted(set(a) | set(b)):
        if key != "frames" and a.get(key) != b.get(key):
            return False, f"`{key}` differs from the committed run"
    if len(a["frames"]) != len(b["frames"]):
        return False, f"{len(a['frames'])} frames against {len(b['frames'])} committed"
    worst_early = 0.0
    worst_end = 0.0
    worst_drift = 0.0
    for t, fa, fb in zip(a["times"], a["frames"], b["frames"]):
        gap = max(abs(x - y) / (1e-3 + abs(y)) for x, y in zip(fa, fb))
        worst_end = max(worst_end, gap)
        if t <= PENDULUM_TIGHT_UNTIL:
            worst_early = max(worst_early, gap)
        x1, y1, x2, y2 = fa
        worst_drift = max(worst_drift,
                          abs(math.hypot(x1, y1) - a["l1"]),
                          abs(math.hypot(x2 - x1, y2 - y1) - a["l2"]))
    found = (f"first {PENDULUM_TIGHT_UNTIL:g} s agree to {worst_early:.3g}, "
             f"whole run to {worst_end:.3g} (chaotic, not held), "
             f"largest rod-length drift {worst_drift:.3g}")
    if worst_early > 1e-6:
        return False, "the trajectory differs before chaos can explain it: " + found
    if worst_drift > 1e-6:
        return False, "a rod changed length: " + found
    return True, found


# A tolerance is a claim about the example, so each one says where it comes
# from. Exact (no tolerance) is the default and is right wherever the result
# is combinatorial: a homomorphism search either finds the same matches or
# it does not.
ENTRIES = [
    Entry("catlab-patterns", "catlab-patterns",
          outputs=[Output("patterns.js", "catlab-patterns/pattern-viz/patterns.js")]),
    Entry("catlab-schema", "catlab-schema",
          outputs=[Output("schema.js", "catlab-schema/schema-viz/schema.js")]),
    Entry("catlab-migration", "catlab-migration",
          outputs=[Output("migration.js", "catlab-migration/migration-viz/migration.js")]),
    # An adaptive ODE solve (Tsit5 at default tolerances), sampled at 201
    # points. The committed run and a fresh one differ only if the solver or
    # its dependencies moved; 1e-6 relative is far inside the solver's own
    # 1e-3 default and far outside floating-point noise.
    Entry("petri-catlab", "petri-catlab", transcript=True,
          outputs=[Output("petri.js", "petri-catlab/petri-viz/petri.js", rtol=1e-6, atol=1e-9)]),
    Entry("dimensioned", "dimensioned",
          outputs=[Output("dimensioned.js", "dimensioned/dimensions-viz/dimensioned.js")]),
    # The pendulum is chaotic, so a difference in the last bit of one step
    # grows over the 20 s run. Measured 2026-11-19 on one machine (M4, Julia
    # 1.12.6): two runs on the same Manifest are byte-identical for every
    # output here, so the tolerances below are slack for another CPU, not
    # something this machine needs. If another machine exceeds them on the
    # pendulum, that is chaos and not a fault; say so here and widen it.
    #
    # It did, twice, and by amounts no tolerance covers: see pendulum_check,
    # which holds the pendulum to what survives a change of CPU. The other
    # four outputs were identical or within 1e-9 on both runners.
    Entry("numexpr-edsl", "numexpr-edsl/julia",
          outputs=[
              Output("derivatives.js", "numexpr-edsl/diff-viz/derivatives.js"),
              Output("roots.js", "numexpr-edsl/roots-viz/roots.js", rtol=1e-9, atol=1e-12),
              Output("optimize.js", "numexpr-edsl/opt-viz/optimize.js", rtol=1e-9, atol=1e-12),
              # The last line of the report is ModelingToolkit's own warning,
              # relayed verbatim, and it lists the two mismatched units in the
              # order Symbolics holds the sum's terms, which is a hash order:
              # the x86 runner printed them the other way round from the M4
              # (2026-11-19). Which units clash is the claim; their order is
              # not, so that one list is compared as a set.
              Output("units.js", "dimensioned/dimensions-viz/units.js",
                     unordered=r"units \[([^\]]*)\] do not match"),
              Output("double-pendulum.json", "numexpr-edsl/viz/public/double-pendulum.json",
                     check=pendulum_check),
          ]),
    # An integrator written in PureScript over expressions. The transcript is
    # a list of exact comparisons between its pure interpreter and the
    # function Julia compiles from the same program, so every line of it
    # that says `identical` must say `true`, and the final states it prints
    # are doubles that any CPU must reproduce: the arithmetic is IEEE
    # add, subtract, multiply, divide and sqrt, each correctly rounded, in a
    # fixed order. (The one `pow` computes a constant the transcript does
    # not print.) The generated kernel is held as text. The interpreter is
    # also run on Node, which must print the same steps, end time and final
    # state for the first run of each system.
    Entry("staged-integrator", "staged-integrator", transcript=True, threads="auto", node="node",
          outputs=[Output("cr3bp-survival.jl", "staged-integrator/kernel/cr3bp-survival.jl"),
                   Output("cr3bp-chaos.jl", "staged-integrator/kernel/cr3bp-chaos.jl")]),
    # The atlas's service in check mode: no socket, only what it computes.
    # Its survival sweep (compiled from the PureScript description) and its
    # chaos-indicator sweep (still hand-written) must match the reference
    # kernel in native/ on every pixel, and every frame of two orbits must
    # be the state Atlas.Dynamics reaches, which is what the browser replays.
    # The counts are exact comparisons. The transcript also prints a Jacobi
    # drift per orbit, a double computed by correctly rounded operations.
    Entry("stability-atlas", "stability-atlas/service", transcript=True, threads="auto",
          args=["check"]),
    Entry("st-number-vector", "st-number-vector", julia_env=None, transcript=True),
    Entry("lorenz-leaf", "lorenz-leaf", transcript=True),
    # The descriptions on the two runtimes that are not Julia. From
    # 2026-11-19 to 2026-12-22 the BEAM one did not build, because
    # numexpr-core had taken a dependency its package set lacks, and nothing
    # said so. Lorenz is add, subtract, multiply and divide in a fixed
    # order, so the doubles are equal and not close.
    #
    # DumpOrbit, in the Node workspace, writes the orbit the site's Lorenz
    # page draws, to three decimals.
    Entry("numexpr-edsl-node", "numexpr-edsl/node", runtime="node", transcript=True,
          modules=[("DumpOrbit", "../site/data/lorenz.js")]),
    Entry("numexpr-edsl-beam", "numexpr-edsl/beam", runtime="beam", transcript=True,
          same_values=SameValues("numexpr-edsl/node/expected-output.txt", wording=[
              ("on the BEAM (purs-backend-erl)", "on the JS/Node backend"),
              ("on BEAM)", "on Node)"),
          ])),
    Entry("catlab-portable-node", "catlab-portable/node", runtime="node", transcript=True),
    Entry("catlab-portable-beam", "catlab-portable/beam", runtime="beam", transcript=True,
          same_values=SameValues("catlab-portable/node/expected-output.txt")),
    # The atlas's wire codec and its dynamics in plain PureScript, on both
    # runtimes: Julia must print exactly what Node prints.
    Entry("atlas-parity-node", "stability-atlas/parity-node", runtime="node", transcript=True),
    Entry("atlas-parity-jl", "stability-atlas/parity-jl", julia_env=None,
          same_output="stability-atlas/parity-node/expected-output.txt"),
    # The atlas's benchmark, for its checksum only: the two runtimes must
    # reach the same number after two million steps. Nothing here times it.
    Entry("atlas-bench-node", "stability-atlas/bench-node", runtime="node", transcript=True),
    Entry("atlas-bench-jl", "stability-atlas/bench-jl", julia_env=None,
          same_output="stability-atlas/bench-node/expected-output.txt"),
]

# Workspaces no gate runs, relative to the repository, and why. Printed by
# every full run, so that a green lane does not seem to vouch for them.
NOT_CHECKED = {
    "examples/numexpr-edsl/python":
        "it needs purepy, the sibling Python backend, which this repository does not build",
    "examples/numexpr-edsl/viz":
        "a browser app; the lane checks the pendulum data it plays, not the app or its bundle",
    "examples/stability-atlas/web":
        "a browser app; the lane checks the service it talks to and their shared codec, "
        "not the app or its bundle",
}

# site/data/<file> must be the committed copy named here. `pendulum.js` is
# the pendulum JSON wrapped in a `window.PENDULUM = ...;` assignment.
SITE_COPIES = {
    "patterns.js": "catlab-patterns/pattern-viz/patterns.js",
    "schema.js": "catlab-schema/schema-viz/schema.js",
    "migration.js": "catlab-migration/migration-viz/migration.js",
    "petri.js": "petri-catlab/petri-viz/petri.js",
    "dimensioned.js": "dimensioned/dimensions-viz/dimensioned.js",
    "units.js": "dimensioned/dimensions-viz/units.js",
    "derivatives.js": "numexpr-edsl/diff-viz/derivatives.js",
    "roots.js": "numexpr-edsl/roots-viz/roots.js",
    "optimize.js": "numexpr-edsl/opt-viz/optimize.js",
}


def check_site_copies() -> list[str]:
    """Every file the site draws from must be the copy it claims to be."""
    problems = []
    for name, source in SITE_COPIES.items():
        site, viz = SITE_DATA / name, EXAMPLES / source
        if not site.exists() or not viz.exists():
            problems.append(f"site/data/{name}: missing, or its source {source} is")
        elif site.read_bytes() != viz.read_bytes():
            problems.append(f"site/data/{name} is not examples/{source}")
    wrapped = (SITE_DATA / "pendulum.js").read_text()
    inner = wrapped[wrapped.index("{"):wrapped.rindex("}") + 1]
    pendulum = (EXAMPLES / "numexpr-edsl/viz/public/double-pendulum.json").read_text()
    if json.loads(inner) != json.loads(pendulum):
        problems.append("site/data/pendulum.js is not the committed double-pendulum.json")
    # Files an example's own entry holds to a fresh run.
    by_module = {Path(name).name for e in ENTRIES for _, name in e.modules
                 if (EXAMPLES / name).resolve().parent == SITE_DATA}
    known = set(SITE_COPIES) | {"pendulum.js"} | by_module
    for extra in sorted(p.name for p in SITE_DATA.iterdir() if p.name not in known):
        problems.append(f"site/data/{extra}: nothing in this lane says where it comes from")
    if problems:
        raise Failed("\n".join(problems))
    return [f"{len(SITE_COPIES) + 1} files are the committed copies",
            *(f"{name} is held to a fresh run by its example" for name in sorted(by_module))]


if __name__ == "__main__":
    sys.exit(lane.main(lane.Lane(
        title="demo lane",
        command="bin/demos.py",
        root=ROOT,
        base=EXAMPLES,
        entries=ENTRIES,
        workspaces=Workspaces(roots=["examples"], not_checked=NOT_CHECKED),
        # Every BEAM workspace names this one copy as its backend.
        purs_backend_erl=EXAMPLES / "numexpr-edsl/beam/node_modules/.bin/purs-backend-erl",
        checks=[("site/data", check_site_copies)],
    )))
