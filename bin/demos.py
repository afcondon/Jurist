#!/usr/bin/env python3
"""The demo lane: rebuild every example and hold it to what it committed.

Until November 2026 nothing gated the examples. Every figure on the demo
site came from a run in June to August 2026, the runtime representation
changed underneath them in October, and nothing showed they still built. A
review found claims on the site that the code did not support. This lane is
the gate that was missing.

For each example it does what the example's README tells a reader to do:

    spago build
    purejl output output-jl
    julia --project=julia-env output-jl/main.jl

and then checks what came out, in one of two ways:

  * DATA.  The example writes a data file (`patterns.js`, `petri.js`, ..)
    and a copy is committed in its `*-viz/` directory for the page to draw.
    The fresh file must match the committed one: exactly, or number by
    number within a stated tolerance where a solver produced the numbers.
    Text between the numbers must always match exactly.
  * TRANSCRIPT.  The example only prints. Its standard output must equal the
    committed `expected-output.txt` beside it.

Some examples run the same program on Node and on the BEAM as well. Each of
those is an entry of its own, `NAME-node` and `NAME-beam`: built by the
backend its spago.yaml names, run, and held to its own transcript. The BEAM
entry is also held to Node's transcript, value for value: the two runtimes
write a number differently (47.8339540885982, 4.78339540885981975293e+01),
so each number is parsed and the two doubles must be equal, with no
tolerance, and everything between the numbers must be the same text. The
BEAM needs Erlang on PATH and `npm ci` in examples/numexpr-edsl/beam.

An example whose reference data belongs to a library it takes from the
registry (Glassbox) gets that data from the library's repository, at the tag
of the version `spago.lock` resolved, so its code and its data are always of
one version. That needs git, and the network the first time.

It also checks that every file under `site/data/` is the copy the site says
it is, and that every spago workspace in the directories below is either run
here, run by `bin/conformance.sh`, or named in NOT_CHECKED with the reason,
which it prints.

A lane that cannot run prints NOT RUN and says why; it never passes
silently. The last line says how many examples were checked, how many
failed and how many did not run, and the exit code is non-zero if any
failed. With --strict, a NOT RUN fails too.

Usage:
    bin/demos.py                 # every example
    bin/demos.py petri-catlab    # the named ones
    bin/demos.py --record NAME   # rewrite NAME's committed copy from this
                                 # run. A deliberate act: say why in the
                                 # commit message.
    bin/demos.py --list

Prereqs on PATH: stack, purs, spago, julia, node, git, python3. The Julia
packages come from each example's `julia-env/` (Project.toml and the
committed Manifest.toml), installed on first use by `Pkg.instantiate()`.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
SITE_DATA = ROOT / "site" / "data"

# Seconds of the pendulum run held tightly; see pendulum_check.
PENDULUM_TIGHT_UNTIL = 5.0

# The Erlang backend for PureScript, installed by `npm ci` in the directory
# above node_modules/. Every BEAM workspace names this one copy as its backend.
PURS_BACKEND_ERL = EXAMPLES / "numexpr-edsl/beam/node_modules/.bin/purs-backend-erl"

NUMBER = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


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


@dataclass
class Output:
    """A file the example writes, and the committed copy it must match."""

    produced: str            # relative to the example's run directory
    committed: str           # relative to examples/
    rtol: float = 0.0        # 0 and 0: the files must be byte-identical
    atol: float = 0.0
    # A regular expression with one group holding a comma-separated list
    # whose order the example does not determine (a foreign library printing
    # a hash-ordered collection). Both sides have each such list sorted
    # before they are compared; everything else is held as above.
    unordered: str | None = None
    # A check written for this one file, used in place of the comparison
    # above when the two texts are not identical: (fresh, committed) ->
    # (ok, what was found).
    check: Callable[[str, str], tuple[bool, str]] | None = None


@dataclass
class Source:
    """The repository of a registry package whose data files an example reads.

    The registry ships a package's code and not the rest of its repository.
    Only the repository is named here. The version is the one the example's
    `spago.lock` resolved, and the checkout is of its tag, `v<version>`, so
    moving the dependency moves the data with it.
    """

    package: str             # its name in the registry, and in spago.lock
    repository: str          # git URL


@dataclass
class SameValues:
    """The transcript of the same program on another runtime.

    What this example prints must be that transcript, except that a number
    may be written differently as long as it parses to the same double.
    """

    committed: str           # relative to examples/
    # Where the two programs name the runtime they are on: (this example's
    # words, the other's). Each must occur, or the pair has gone stale.
    wording: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class Demo:
    name: str
    directory: str                       # relative to examples/, where it runs
    # What runs it: "julia", "node" (the stock JavaScript backend) or "beam".
    # The fields that name Julia's environment, threads and arguments, and
    # the ones that name files it writes, apply to "julia" only.
    runtime: str = "julia"
    julia_env: str | None = "julia-env"  # None: plain julia, no packages
    outputs: list[Output] = field(default_factory=list)
    transcript: bool = False             # compare stdout to expected-output.txt
    threads: str | None = None
    # A dependency whose repository the example reads files from. `{checkout}`
    # in `args` and in `directories` stands for the clone of it.
    source: Source | None = None
    args: list[str] = field(default_factory=list)   # passed to main.jl
    # (produced directory, committed directory): the same file names, each
    # byte-identical. The produced one is relative to the run directory.
    directories: list[tuple[str, str]] = field(default_factory=list)
    # The transcript of another example, relative to examples/, that this
    # one's standard output must equal byte for byte. Unlike same_values it
    # allows a number no other spelling, and it is never recorded from here.
    same_output: str | None = None
    # Further modules of a "node" example, each run for its `main`, and the
    # committed file, relative to examples/, its standard output must equal.
    modules: list[tuple[str, str]] = field(default_factory=list)
    # A directory, relative to the example's, holding the same computation
    # for the stock JavaScript backend. It is built and run on Node, and
    # every line it prints must appear, character for character, in what
    # the Julia program printed: the two runtimes computed the same values.
    node: str | None = None
    same_values: SameValues | None = None


# A tolerance is a claim about the example, so each one says where it comes
# from. Exact (no tolerance) is the default and is right wherever the result
# is combinatorial: a homomorphism search either finds the same matches or
# it does not.
DEMOS = [
    Demo("catlab-patterns", "catlab-patterns",
         outputs=[Output("patterns.js", "catlab-patterns/pattern-viz/patterns.js")]),
    Demo("catlab-schema", "catlab-schema",
         outputs=[Output("schema.js", "catlab-schema/schema-viz/schema.js")]),
    Demo("catlab-migration", "catlab-migration",
         outputs=[Output("migration.js", "catlab-migration/migration-viz/migration.js")]),
    # An adaptive ODE solve (Tsit5 at default tolerances), sampled at 201
    # points. The committed run and a fresh one differ only if the solver or
    # its dependencies moved; 1e-6 relative is far inside the solver's own
    # 1e-3 default and far outside floating-point noise.
    Demo("petri-catlab", "petri-catlab", transcript=True,
         outputs=[Output("petri.js", "petri-catlab/petri-viz/petri.js", rtol=1e-6, atol=1e-9)]),
    Demo("dimensioned", "dimensioned",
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
    Demo("numexpr-edsl", "numexpr-edsl/julia",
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
    # Glassbox: a state machine as a data file, and a claim that every runtime
    # answers it the same way. Its unmodified core, compiled to Julia,
    # regenerates the conformance table for every machine in Glassbox's
    # repository, at the tag of the version the core came from, and each file
    # must be byte-identical to the one committed there, which Node
    # generated. No tolerance: it is all text and integers.
    Demo("glassbox", "glassbox", julia_env=None,
         source=Source("glassbox", "https://github.com/afcondon/purescript-glassbox.git"),
         args=["{checkout}/machines", "vectors"],
         directories=[("vectors", "{checkout}/conformance/vectors")]),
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
    Demo("staged-integrator", "staged-integrator", transcript=True, threads="auto", node="node",
         outputs=[Output("cr3bp-survival.jl", "staged-integrator/kernel/cr3bp-survival.jl"),
                  Output("cr3bp-chaos.jl", "staged-integrator/kernel/cr3bp-chaos.jl")]),
    # The atlas's service in check mode: no socket, only what it computes.
    # Its survival sweep (compiled from the PureScript description) and its
    # chaos-indicator sweep (still hand-written) must match the reference
    # kernel in native/ on every pixel, and every frame of two orbits must
    # be the state Atlas.Dynamics reaches, which is what the browser replays.
    # The counts are exact comparisons. The transcript also prints a Jacobi
    # drift per orbit, a double computed by correctly rounded operations.
    Demo("stability-atlas", "stability-atlas/service", transcript=True, threads="auto",
         args=["check"]),
    Demo("st-number-vector", "st-number-vector", julia_env=None, transcript=True),
    Demo("lorenz-leaf", "lorenz-leaf", transcript=True),
    # The descriptions on the two runtimes that are not Julia. From
    # 2026-11-19 to 2026-12-22 the BEAM one did not build, because
    # numexpr-core had taken a dependency its package set lacks, and nothing
    # said so. Lorenz is add, subtract, multiply and divide in a fixed
    # order, so the doubles are equal and not close.
    #
    # DumpOrbit, in the Node workspace, writes the orbit the site's Lorenz
    # page draws, to three decimals.
    Demo("numexpr-edsl-node", "numexpr-edsl/node", runtime="node", transcript=True,
         modules=[("DumpOrbit", "../site/data/lorenz.js")]),
    Demo("numexpr-edsl-beam", "numexpr-edsl/beam", runtime="beam", transcript=True,
         same_values=SameValues("numexpr-edsl/node/expected-output.txt", wording=[
             ("on the BEAM (purs-backend-erl)", "on the JS/Node backend"),
             ("on BEAM)", "on Node)"),
         ])),
    Demo("catlab-portable-node", "catlab-portable/node", runtime="node", transcript=True),
    Demo("catlab-portable-beam", "catlab-portable/beam", runtime="beam", transcript=True,
         same_values=SameValues("catlab-portable/node/expected-output.txt")),
    # The atlas's wire codec and its dynamics in plain PureScript, on both
    # runtimes: Julia must print exactly what Node prints.
    Demo("atlas-parity-node", "stability-atlas/parity-node", runtime="node", transcript=True),
    Demo("atlas-parity-jl", "stability-atlas/parity-jl", julia_env=None,
         same_output="stability-atlas/parity-node/expected-output.txt"),
    # The atlas's benchmark, for its checksum only: the two runtimes must
    # reach the same number after two million steps. Nothing here times it.
    Demo("atlas-bench-node", "stability-atlas/bench-node", runtime="node", transcript=True),
    Demo("atlas-bench-jl", "stability-atlas/bench-jl", julia_env=None,
         same_output="stability-atlas/bench-node/expected-output.txt"),
]

# Where to look for workspaces, relative to the repository.
WORKSPACE_ROOTS = ["examples", "perf", "perf-seam", "test-project"]

# Workspaces `bin/conformance.sh` runs, relative to the repository.
RUN_BY_CONFORMANCE = ["examples/repr-canary", "perf"]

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
    "perf-seam":
        "a timing canary run by hand (perf-seam/run_seam.py)",
    "test-project":
        "an early smoke test with no expected output; test-suite/ covers the backend",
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


class NotRun(Exception):
    pass


class Failed(Exception):
    pass


def annotate(kind: str, message: str) -> None:
    """A GitHub Actions annotation; plain text anywhere else."""
    print(f"::{kind}::{message}")


def run(cmd: list[str], cwd: Path, log: Path, timeout: int = 3600) -> str:
    """Run a step, append everything it prints to the log, return stdout."""
    with log.open("a") as out:
        out.write(f"\n$ {' '.join(cmd)}   (in {cwd})\n")
    try:
        done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise Failed(f"`{' '.join(cmd)}` did not finish in {timeout} s")
    with log.open("a") as out:
        out.write(done.stdout)
        out.write(done.stderr)
    if done.returncode != 0:
        tail = "\n".join((done.stdout + done.stderr).strip().splitlines()[-12:])
        raise Failed(f"`{' '.join(cmd)}` exited {done.returncode}\n{tail}")
    return done.stdout


def first_difference(fresh: str, committed: str, context: int = 80) -> str:
    """Where two texts part, with enough of each side to read the cause.

    A failure on a machine nobody is sitting at (a CI runner) is only
    diagnosable from what the lane prints, so it prints the place.
    """
    at = next((i for i, (a, b) in enumerate(zip(fresh, committed)) if a != b),
              min(len(fresh), len(committed)))
    start = max(0, at - context // 2)
    return (f"at character {at} (lengths {len(fresh)} / {len(committed)}), "
            f"fresh {fresh[start:at + context]!r} against committed "
            f"{committed[start:at + context]!r}")


def sort_lists(text: str, pattern: str) -> str:
    """Sort the comma-separated list in group 1 of every match of `pattern`."""
    def sort_one(m: re.Match) -> str:
        items = sorted(item.strip() for item in m.group(1).split(","))
        return m.group(0).replace(m.group(1), ", ".join(items))
    return re.sub(pattern, sort_one, text)


def compare(fresh: str, committed: str, rtol: float, atol: float) -> tuple[bool, str]:
    """Hold a fresh file to its committed copy.

    Returns (ok, what was found). With no tolerance the two must be
    identical. With one, the text between the numbers must be identical and
    each number must agree within `atol + rtol * |committed|`.
    """
    if fresh == committed:
        return True, "identical"
    if rtol == 0.0 and atol == 0.0:
        return False, ("differs, and this output is held to exact equality: "
                       + first_difference(fresh, committed))
    if NUMBER.split(fresh) != NUMBER.split(committed):
        return False, ("the text between the numbers differs: "
                       + first_difference(fresh, committed))
    worst_rel = 0.0
    worst = None
    for a, b in zip(NUMBER.findall(fresh), NUMBER.findall(committed)):
        x, y = float(a), float(b)
        gap = abs(x - y)
        if gap > atol + rtol * abs(y):
            worst = worst or (a, b)
        if y != 0.0:
            worst_rel = max(worst_rel, gap / abs(y))
    if worst:
        return False, (f"numbers differ beyond rtol {rtol:g} / atol {atol:g}: "
                       f"first {worst[0]} against committed {worst[1]}; "
                       f"largest relative difference {worst_rel:.3g}")
    return True, f"within tolerance (largest relative difference {worst_rel:.3g})"


def compare_values(fresh: str, other: str, wording: list[tuple[str, str]]) -> tuple[bool, str]:
    """Hold one runtime's transcript to another's; see SameValues."""
    for ours, theirs in wording:
        if ours not in fresh or theirs not in other:
            return False, f"the wording pair {ours!r} / {theirs!r} no longer occurs"
        fresh = fresh.replace(ours, theirs)
    if NUMBER.split(fresh) != NUMBER.split(other):
        return False, ("the text between the numbers differs: "
                       + first_difference(NUMBER.sub("#", fresh), NUMBER.sub("#", other)))
    pairs = list(zip(NUMBER.findall(fresh), NUMBER.findall(other)))
    differ = [(a, b) for a, b in pairs if float(a) != float(b)]
    if differ:
        return False, (f"{len(differ)} of {len(pairs)} numbers are different doubles: "
                       f"first {differ[0][0]} against {differ[0][1]}")
    return True, f"the same text, and all {len(pairs)} numbers are the same doubles"


def locked_version(package: str, lock: Path) -> str:
    """The registry version of `package` that a spago.lock resolved."""
    if not lock.exists():
        raise Failed(f"{lock.relative_to(ROOT)} is missing, so nothing says which "
                     f"version of {package} the example was built with")
    entry = json.loads(lock.read_text()).get("packages", {}).get(package)
    if entry is None:
        raise Failed(f"{lock.relative_to(ROOT)} resolves no package `{package}`")
    if entry.get("type") != "registry" or not entry.get("version"):
        raise Failed(f"{lock.relative_to(ROOT)} takes `{package}` as "
                     f"{entry.get('type')!r}, not as a registry version, so no tag "
                     "says where its data is")
    return entry["version"]


def fetch_source(source: Source, cwd: Path, log: Path) -> tuple[Path, str]:
    """A clone of the source's repository at the tag of the locked version,
    and that tag.

    There is no fallback to a branch: data from any other commit would not be
    what the claim is about. An existing clone is used again only if it is at
    the tag and untouched. It is kept inside `.spago/` because spago takes any
    `spago.yaml` it finds below the example for a member of the workspace, and
    `.spago/` is where it does not look.
    """
    if shutil.which("git") is None:
        raise NotRun("`git` is not on PATH")
    tag = "v" + locked_version(source.package, cwd / "spago.lock")
    clone = cwd / ".spago" / "demo-sources" / f"{source.package}-{tag}"

    def git(*args: str) -> str | None:
        done = subprocess.run(["git", "-C", str(clone), *args],
                              capture_output=True, text=True)
        return done.stdout.strip() if done.returncode == 0 else None

    # The top-level check matters: in a directory that is not itself a clone,
    # git would answer for the repository around it. So does the tag check: a
    # clone whose fetch failed has neither a tag nor a HEAD, and the two would
    # compare equal.
    at_tag = git("rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}")
    if (at_tag is not None
            and git("rev-parse", "--show-toplevel") == str(clone.resolve())
            and git("remote", "get-url", "origin") == source.repository
            and git("rev-parse", "HEAD") == at_tag
            and git("status", "--porcelain", "--ignored") == ""):
        return clone, tag
    shutil.rmtree(clone, ignore_errors=True)
    clone.parent.mkdir(parents=True, exist_ok=True)
    # `--branch` takes a branch of that name too, so ask for the tag itself.
    run(["git", "init", "--quiet", str(clone)], cwd, log)
    run(["git", "remote", "add", "origin", source.repository], clone, log)
    run(["git", "fetch", "--quiet", "--depth", "1", "origin",
         f"refs/tags/{tag}:refs/tags/{tag}"], clone, log)
    run(["git", "-c", "advice.detachedHead=false", "checkout", "--quiet",
         f"refs/tags/{tag}"], clone, log)
    return clone, tag


def need(*tools: str) -> None:
    for tool in tools:
        if shutil.which(tool) is None:
            raise NotRun(f"`{tool}` is not on PATH")


def run_node_module(module: str, cwd: Path, log: Path) -> str:
    """Run the `main` of one module of a workspace already built for Node."""
    return run(["node", "--input-type=module", "-e",
                f"import {{ main }} from './output/{module}/index.js'; main();"],
               cwd, log)


def run_on_node(cwd: Path, log: Path) -> str:
    """Build a workspace with the stock JavaScript backend and run its Main."""
    need("spago", "node")
    run(["spago", "build"], cwd, log)
    return run_node_module("Main", cwd, log)


def run_on_beam(cwd: Path, log: Path) -> str:
    """Build a workspace with purs-backend-erl and run its Main on the BEAM."""
    need("spago", "node", "erl", "erlc")
    if not PURS_BACKEND_ERL.exists():
        raise NotRun(f"{PURS_BACKEND_ERL.relative_to(ROOT)} is missing; install it with "
                     f"`npm ci` in {PURS_BACKEND_ERL.parents[2].relative_to(ROOT)}")
    # Both are cleared so that a module which is no longer generated cannot
    # be found from an earlier build.
    ebin = cwd / "ebin"
    for stale in (cwd / "output-erl", ebin):
        shutil.rmtree(stale, ignore_errors=True)
    ebin.mkdir()
    run(["spago", "build"], cwd, log)
    generated = sorted(str(p) for p in (cwd / "output-erl").rglob("*.erl"))
    if not generated:
        raise Failed("the build wrote no Erlang to output-erl/")
    # Data.Maybe exports a function named `maybe`, a keyword from OTP 27 on.
    run(["erlc", "-disable-feature", "maybe_expr", "-o", "ebin", *generated], cwd, log)
    # The encoding is stated because Erlang otherwise takes it from the
    # locale, and in the C locale prints every non-ASCII character escaped.
    return run(["erl", "-noshell", "-kernel", "standard_io_encoding", "unicode",
                "-pa", "ebin", "-eval", "('main@ps':main())(), init:stop()."],
               cwd, log)


def check_transcript(demo: Demo, stdout: str, record: bool) -> tuple[list[str], list[str]]:
    """Hold what the example printed to what it committed: (found, problems)."""
    lines: list[str] = []
    problems: list[str] = []
    if demo.transcript:
        expected = EXAMPLES / demo.directory / "expected-output.txt"
        if record:
            expected.write_text(stdout)
            lines.append(f"stdout: RECORDED to {expected.relative_to(ROOT)}")
        elif not expected.exists():
            raise NotRun(f"{expected.relative_to(ROOT)} is not committed; "
                         f"record it with `bin/demos.py --record {demo.name}`")
        elif stdout == expected.read_text():
            lines.append(f"stdout: identical ({len(stdout.splitlines())} lines)")
        else:
            problems.append("stdout differs from expected-output.txt")
    if demo.same_output:
        other = EXAMPLES / demo.same_output
        if not other.exists():
            problems.append(f"no committed transcript at {other.relative_to(ROOT)}")
        elif stdout == other.read_text():
            lines.append(f"stdout: identical to {other.relative_to(ROOT)} "
                         f"({len(stdout.splitlines())} lines)")
        else:
            problems.append(f"stdout differs from {other.relative_to(ROOT)}: "
                            + first_difference(stdout, other.read_text()))
    if demo.same_values:
        other = EXAMPLES / demo.same_values.committed
        if not other.exists():
            problems.append(f"no committed transcript at {other.relative_to(ROOT)}")
        else:
            ok, found = compare_values(stdout, other.read_text(), demo.same_values.wording)
            (lines if ok else problems).append(f"against {other.relative_to(ROOT)}: {found}")
    return lines, problems


def check_demo(demo: Demo, record: bool, logs: Path) -> list[str]:
    """Build, run and check one example. Returns the lines to report."""
    cwd = EXAMPLES / demo.directory
    log = logs / f"{demo.name}.log"
    log.write_text("")
    if demo.runtime != "julia":
        runner = {"node": run_on_node, "beam": run_on_beam}[demo.runtime]
        lines, problems = check_transcript(demo, runner(cwd, log), record)
        for module, name in demo.modules:
            fresh = run_node_module(module, cwd, log)
            committed = (EXAMPLES / name).resolve()
            if record:
                committed.write_text(fresh)
                lines.append(f"{module}: RECORDED to {committed.relative_to(ROOT)}")
            elif not committed.exists():
                problems.append(f"{module}: no committed copy at {committed.relative_to(ROOT)}")
            else:
                ok, found = compare(fresh, committed.read_text(), 0.0, 0.0)
                (lines if ok else problems).append(
                    f"{module}: against {committed.relative_to(ROOT)}: {found}")
        if problems:
            raise Failed("\n".join(problems + lines))
        return lines
    need("stack", "spago", "julia")

    julia = ["julia"]
    if demo.threads:
        julia += ["-t", demo.threads]
    if demo.julia_env:
        env = cwd / demo.julia_env
        if not (env / "Manifest.toml").exists():
            raise NotRun(f"{env.relative_to(ROOT)}/Manifest.toml is missing, so the "
                         "packages are not pinned; resolve it once with "
                         "`julia --project=julia-env -e 'using Pkg; Pkg.instantiate()'` "
                         "and commit it")
        julia += [f"--project={demo.julia_env}"]
        run(julia + ["-e", "using Pkg; Pkg.instantiate()"], cwd, log)

    for stale in [o.produced for o in demo.outputs]:
        (cwd / stale).unlink(missing_ok=True)
    for produced, _ in demo.directories:
        shutil.rmtree(cwd / produced, ignore_errors=True)
        (cwd / produced).mkdir(parents=True)
    run(["spago", "build"], cwd, log)
    run(["stack", "exec", "--stack-yaml", str(ROOT / "stack.yaml"), "purejl", "--",
         "output", "output-jl"], cwd, log)

    checkout = ""
    if demo.source:
        clone, tag = fetch_source(demo.source, cwd, log)
        checkout = str(clone)
    args = [a.replace("{checkout}", checkout) for a in demo.args]
    stdout = run(julia + ["output-jl/main.jl"] + args, cwd, log)

    lines = []
    problems = []
    if demo.source:
        lines.append(f"{demo.source.package}: repository at {tag}, "
                     "the version in spago.lock")
    for o in demo.outputs:
        produced = cwd / o.produced
        committed = EXAMPLES / o.committed
        if not produced.exists():
            problems.append(f"{o.produced}: the run did not write it")
            continue
        if record:
            committed.write_text(produced.read_text())
            lines.append(f"{o.produced}: RECORDED to {committed.relative_to(ROOT)}")
            continue
        if not committed.exists():
            problems.append(f"{o.produced}: no committed copy at {committed.relative_to(ROOT)}")
            continue
        fresh_text, committed_text = produced.read_text(), committed.read_text()
        if o.check and fresh_text != committed_text:
            ok, found = o.check(fresh_text, committed_text)
        elif o.unordered and fresh_text != committed_text:
            fresh_text = sort_lists(fresh_text, o.unordered)
            committed_text = sort_lists(committed_text, o.unordered)
            ok, found = compare(fresh_text, committed_text, o.rtol, o.atol)
            if ok:
                found = "identical once the unordered list is sorted"
        else:
            ok, found = compare(fresh_text, committed_text, o.rtol, o.atol)
        (lines if ok else problems).append(f"{o.produced}: {found}")

    for produced, committed in demo.directories:
        fresh_dir = cwd / produced
        committed_dir = Path(committed.replace("{checkout}", checkout))
        if record:
            problems.append(f"{produced}/: its committed copy belongs to another "
                            "repository and is not recorded from here")
            continue
        want = sorted(p.name for p in committed_dir.iterdir() if p.is_file())
        have = sorted(p.name for p in fresh_dir.iterdir() if p.is_file())
        if not want:
            problems.append(f"{produced}/: nothing committed to compare with in {committed_dir}")
        if want != have:
            problems.append(f"{produced}/: the run wrote {have}, the committed set is {want}")
        same = [n for n in want if n in have
                and (fresh_dir / n).read_bytes() == (committed_dir / n).read_bytes()]
        differ = [n for n in want if n in have and n not in same]
        if differ:
            problems.append(f"{produced}/: differ from the committed files: {', '.join(differ)}")
        if same:
            lines.append(f"{produced}/: {len(same)} of {len(want)} files identical")

    if demo.node:
        on_node = run_on_node(cwd / demo.node, log)
        printed = [line for line in on_node.splitlines() if line.strip()]
        on_julia = set(stdout.splitlines())
        missing = [line for line in printed if line not in on_julia]
        if not printed:
            problems.append(f"{demo.node}/: the Node program printed nothing")
        elif missing:
            problems.append(f"{demo.node}/: {len(missing)} of {len(printed)} lines Node printed "
                            f"are not in the Julia output; first: {missing[0]!r}")
        else:
            lines.append(f"{demo.node}/: all {len(printed)} lines Node printed "
                         "are in the Julia output")

    found, wrong = check_transcript(demo, stdout, record)
    lines += found
    problems += wrong

    if problems:
        raise Failed("\n".join(problems + lines))
    return lines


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
    by_module = {Path(name).name for d in DEMOS for _, name in d.modules
                 if (EXAMPLES / name).resolve().parent == SITE_DATA}
    known = set(SITE_COPIES) | {"pendulum.js"} | by_module
    for extra in sorted(p.name for p in SITE_DATA.iterdir() if p.name not in known):
        problems.append(f"site/data/{extra}: nothing in this lane says where it comes from")
    if problems:
        raise Failed("\n".join(problems))
    return [f"{len(SITE_COPIES) + 1} files are the committed copies",
            *(f"{name} is held to a fresh run by its example" for name in sorted(by_module))]


def check_workspaces() -> list[str]:
    """Every workspace is run by a gate, or named as one that is not."""
    listed = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard",
                             "--", *WORKSPACE_ROOTS],
                            cwd=ROOT, capture_output=True, text=True, check=True).stdout
    found = {str(Path(name).parent) for name in listed.splitlines()
             if Path(name).name == "spago.yaml" and (ROOT / name).exists()
             and re.search(r"^workspace:", (ROOT / name).read_text(), re.M)}
    here = {f"examples/{d.directory}" for d in DEMOS}
    here |= {f"examples/{d.directory}/{d.node}" for d in DEMOS if d.node}
    accounted = here | set(RUN_BY_CONFORMANCE) | set(NOT_CHECKED)
    problems = [f"{w}: no gate runs it, and NOT_CHECKED does not say so"
                for w in sorted(found - accounted)]
    problems += [f"{w}: named in this lane, but there is no such workspace"
                 for w in sorted(accounted - found)]
    problems += [f"{w}: in NOT_CHECKED, but this lane runs it"
                 for w in sorted(set(NOT_CHECKED) & here)]
    if problems:
        raise Failed("\n".join(problems))
    return [f"{len(found)} workspaces: {len(here)} run here, "
            f"{len(RUN_BY_CONFORMANCE)} by bin/conformance.sh, {len(NOT_CHECKED)} by nothing",
            *(f"{w} is NOT CHECKED: {why}" for w, why in NOT_CHECKED.items())]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("names", nargs="*", help="examples to check (default: all)")
    ap.add_argument("--record", action="store_true",
                    help="rewrite the committed copies of the NAMED examples from this run")
    ap.add_argument("--strict", action="store_true", help="a NOT RUN fails the lane")
    ap.add_argument("--list", action="store_true", help="list the examples and exit")
    args = ap.parse_args()

    by_name = {d.name: d for d in DEMOS}
    if args.list:
        for d in DEMOS:
            print(d.name)
        return 0
    unknown = [n for n in args.names if n not in by_name]
    if unknown:
        print(f"unknown example(s): {', '.join(unknown)}; see --list", file=sys.stderr)
        return 2
    if args.record and not args.names:
        print("--record needs the examples named: it rewrites committed files", file=sys.stderr)
        return 2
    chosen = [by_name[n] for n in args.names] if args.names else DEMOS

    logs = ROOT / "examples" / ".demo-logs"
    logs.mkdir(exist_ok=True)
    ok, failed, not_run = [], [], []

    for demo in chosen:
        print(f"==> {demo.name}", flush=True)
        began = time.time()
        try:
            for line in check_demo(demo, args.record, logs):
                print(f"    {line}")
            print(f"    OK ({time.time() - began:.0f} s)")
            ok.append(demo.name)
        except NotRun as why:
            print(f"    NOT RUN: {why}")
            annotate("warning", f"demo lane: {demo.name} NOT RUN: {why}")
            not_run.append(demo.name)
        except Failed as why:
            for line in str(why).splitlines():
                print(f"    {line}")
            print(f"    FAILED (log: {(logs / (demo.name + '.log')).relative_to(ROOT)})")
            annotate("error", f"demo lane: {demo.name} FAILED")
            failed.append(demo.name)

    if not args.names:
        for name, check in [("site/data", check_site_copies), ("workspaces", check_workspaces)]:
            print(f"==> {name}")
            try:
                for line in check():
                    print(f"    {line}")
                ok.append(name)
            except Failed as why:
                for line in str(why).splitlines():
                    print(f"    {line}")
                print("    FAILED")
                failed.append(name)

    print()
    print(f"demo lane: {len(ok)} ok, {len(failed)} failed, {len(not_run)} not run"
          + (f"  (failed: {', '.join(failed)})" if failed else "")
          + (f"  (not run: {', '.join(not_run)})" if not_run else ""))
    if failed or (args.strict and not_run):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
