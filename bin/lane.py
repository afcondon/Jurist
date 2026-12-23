"""The engine of a lane: build a table of programs and hold each to its record.

A program that says something about Jurist (an example, a library's own
conformance table, the representation canary) is an `Entry`: where it lives,
what runs it, and which committed file, directory or transcript its output is
held to. This module builds and runs entries and compares them. It holds no
entry of its own, and takes the table, the directory its paths are relative
to and the repository it is in from whoever calls it, as a `Lane`.

There are two tables:

    conformance/run.py    what judges the backend, run by bin/conformance.sh
    bin/demos.py          the examples and the data the demo site draws, in the
                          repository jurist-examples

There is one engine because there must be one meaning of "held". It lives
with the backend, never with the examples: they depend on the backend and
not the other way round. The examples' table imports this file from the
checkout of Jurist it takes `purejl` from, by putting that checkout's `bin/` on
the module path; nothing here assumes the two are the same repository. So the
names a table uses (Lane, Entry, Output, SameValues, Workspaces, Failed, main)
are an interface: change one, and the examples follow when they move their pin.

Every run begins by saying which `purejl` it used: the binary the environment
variable PUREJL names, or this checkout's own build (see bin/purejl).

For each Julia entry it does what a README tells a reader to do:

    spago build
    purejl output output-jl
    julia --project=julia-env output-jl/main.jl

and then checks what came out:

  * DATA.  A file the program writes must match a committed copy: exactly,
    or number by number within a stated tolerance where a solver produced
    the numbers. Text between the numbers must always match exactly. A whole
    directory of files must match by name and to the byte.
  * TRANSCRIPT.  The program's standard output must equal the committed
    `expected-output.txt` beside it.

An entry may run on Node or on the BEAM instead: built by the backend its
spago.yaml names, run, and held to its own transcript. It may also be held to
another entry's transcript, byte for byte, or value for value where two
runtimes write a number differently (47.8339540885982,
4.78339540885981975293e+01): each number is then parsed and the two doubles
must be equal, with no tolerance, and everything between must be the same.

An entry whose reference data belongs to a library it takes from the registry
gets that data from the library's repository, at the tag of the version
`spago.lock` resolved, so its code and its data are always of one version.
That needs git, and the network the first time.

A lane also checks that every spago workspace in the directories it answers
for is run by it, run by another gate it names, or named as not checked, with
the reason, which it prints.

An entry that cannot run prints NOT RUN and says why; it never passes
silently. The last line says how many were checked, how many failed and how
many did not run, and the exit code is non-zero if any failed. With --strict,
a NOT RUN fails too.
"""

from __future__ import annotations

import argparse
import functools
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

# The checkout of Jurist this engine is part of. Used for the compiler and for
# nothing else: every other path comes from the lane.
BACKEND = Path(__file__).resolve().parent.parent
# Runs the compiler, and says which one it is: $PUREJL, or BACKEND's own build.
PUREJL = BACKEND / "bin" / "purejl"

NUMBER = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


@dataclass
class Output:
    """A file the example writes, and the committed copy it must match."""

    produced: str            # relative to the example's run directory
    committed: str           # relative to the lane's base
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

    committed: str           # relative to the lane's base
    # Where the two programs name the runtime they are on: (this example's
    # words, the other's). Each must occur, or the pair has gone stale.
    wording: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class Entry:
    name: str
    directory: str                       # relative to the lane's base, where it runs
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
    # The transcript of another entry, relative to the base, that this
    # one's standard output must equal byte for byte. Unlike same_values it
    # allows a number no other spelling, and it is never recorded from here.
    same_output: str | None = None
    # Further modules of a "node" example, each run for its `main`, and the
    # committed file, relative to the base, its standard output must equal.
    modules: list[tuple[str, str]] = field(default_factory=list)
    # A directory, relative to the example's, holding the same computation
    # for the stock JavaScript backend. It is built and run on Node, and
    # every line it prints must appear, character for character, in what
    # the Julia program printed: the two runtimes computed the same values.
    node: str | None = None
    same_values: SameValues | None = None


@dataclass
class Workspaces:
    """The directories a lane answers for, and the workspaces in them that it
    does not run. All paths are relative to the lane's root."""

    roots: list[str]
    # Run by another gate: workspace -> that gate.
    elsewhere: dict[str, str] = field(default_factory=dict)
    # Run by nothing: workspace -> why. Printed by every full run, so that a
    # green lane does not seem to vouch for them.
    not_checked: dict[str, str] = field(default_factory=dict)


@dataclass
class Lane:
    """A table of entries, and where it is."""

    title: str               # "demo lane"
    command: str             # what a reader types to run it, for messages
    root: Path               # the repository the table is in
    base: Path               # what the entries' paths are relative to
    entries: list[Entry]
    workspaces: Workspaces
    # The Erlang backend for PureScript, for "beam" entries: installed by
    # `npm ci` in the directory above its node_modules/.
    purs_backend_erl: Path | None = None
    # Further checks of a full run: (name, check). A check returns the lines
    # to report or raises Failed.
    checks: list[tuple[str, Callable[[], list[str]]]] = field(default_factory=list)

    def shown(self, path: Path) -> str:
        """A path as a message names it: relative to the repository."""
        return str(path.relative_to(self.root)) if path.is_relative_to(self.root) else str(path)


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


def locked_version(lane: Lane, package: str, lock: Path) -> str:
    """The registry version of `package` that a spago.lock resolved."""
    if not lock.exists():
        raise Failed(f"{lane.shown(lock)} is missing, so nothing says which "
                     f"version of {package} the example was built with")
    entry = json.loads(lock.read_text()).get("packages", {}).get(package)
    if entry is None:
        raise Failed(f"{lane.shown(lock)} resolves no package `{package}`")
    if entry.get("type") != "registry" or not entry.get("version"):
        raise Failed(f"{lane.shown(lock)} takes `{package}` as "
                     f"{entry.get('type')!r}, not as a registry version, so no tag "
                     "says where its data is")
    return entry["version"]


def fetch_source(lane: Lane, source: Source, cwd: Path, log: Path) -> tuple[Path, str]:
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
    tag = "v" + locked_version(lane, source.package, cwd / "spago.lock")
    clone = cwd / ".spago" / "lane-sources" / f"{source.package}-{tag}"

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


@functools.cache
def which_compiler() -> tuple[bool, str]:
    """Whether there is a purejl to run, and which it is, or why there is none."""
    done = subprocess.run([str(PUREJL), "--which"], capture_output=True, text=True)
    return done.returncode == 0, (done.stdout or done.stderr).strip()


def run_node_module(module: str, cwd: Path, log: Path) -> str:
    """Run the `main` of one module of a workspace already built for Node."""
    return run(["node", "--input-type=module", "-e",
                f"import {{ main }} from './output/{module}/index.js'; main();"],
               cwd, log)


def run_on_node(lane: Lane, cwd: Path, log: Path) -> str:
    """Build a workspace with the stock JavaScript backend and run its Main."""
    need("spago", "node")
    run(["spago", "build"], cwd, log)
    return run_node_module("Main", cwd, log)


def run_on_beam(lane: Lane, cwd: Path, log: Path) -> str:
    """Build a workspace with purs-backend-erl and run its Main on the BEAM."""
    need("spago", "node", "erl", "erlc")
    backend = lane.purs_backend_erl
    if backend is None:
        raise Failed("this lane's table does not say where purs-backend-erl is")
    if not backend.exists():
        raise NotRun(f"{lane.shown(backend)} is missing; install it with "
                     f"`npm ci` in {lane.shown(backend.parents[2])}")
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


def check_transcript(lane: Lane, entry: Entry, stdout: str,
                     record: bool) -> tuple[list[str], list[str]]:
    """Hold what the entry printed to what it committed: (found, problems)."""
    lines: list[str] = []
    problems: list[str] = []
    if entry.transcript:
        expected = lane.base / entry.directory / "expected-output.txt"
        if record:
            expected.write_text(stdout)
            lines.append(f"stdout: RECORDED to {lane.shown(expected)}")
        elif not expected.exists():
            raise NotRun(f"{lane.shown(expected)} is not committed; "
                         f"record it with `{lane.command} --record {entry.name}`")
        elif stdout == expected.read_text():
            lines.append(f"stdout: identical ({len(stdout.splitlines())} lines)")
        else:
            problems.append("stdout differs from expected-output.txt")
    if entry.same_output:
        other = lane.base / entry.same_output
        if not other.exists():
            problems.append(f"no committed transcript at {lane.shown(other)}")
        elif stdout == other.read_text():
            lines.append(f"stdout: identical to {lane.shown(other)} "
                         f"({len(stdout.splitlines())} lines)")
        else:
            problems.append(f"stdout differs from {lane.shown(other)}: "
                            + first_difference(stdout, other.read_text()))
    if entry.same_values:
        other = lane.base / entry.same_values.committed
        if not other.exists():
            problems.append(f"no committed transcript at {lane.shown(other)}")
        else:
            ok, found = compare_values(stdout, other.read_text(), entry.same_values.wording)
            (lines if ok else problems).append(f"against {lane.shown(other)}: {found}")
    return lines, problems


def check_entry(lane: Lane, entry: Entry, record: bool, logs: Path) -> list[str]:
    """Build, run and check one entry. Returns the lines to report."""
    cwd = lane.base / entry.directory
    log = logs / f"{entry.name}.log"
    log.write_text("")
    if entry.runtime != "julia":
        runner = {"node": run_on_node, "beam": run_on_beam}[entry.runtime]
        lines, problems = check_transcript(lane, entry, runner(lane, cwd, log), record)
        for module, name in entry.modules:
            fresh = run_node_module(module, cwd, log)
            committed = (lane.base / name).resolve()
            if record:
                committed.write_text(fresh)
                lines.append(f"{module}: RECORDED to {lane.shown(committed)}")
            elif not committed.exists():
                problems.append(f"{module}: no committed copy at {lane.shown(committed)}")
            else:
                ok, found = compare(fresh, committed.read_text(), 0.0, 0.0)
                (lines if ok else problems).append(
                    f"{module}: against {lane.shown(committed)}: {found}")
        if problems:
            raise Failed("\n".join(problems + lines))
        return lines
    found, said = which_compiler()
    if not found:
        raise NotRun(said)
    need("spago", "julia")

    julia = ["julia"]
    if entry.threads:
        julia += ["-t", entry.threads]
    if entry.julia_env:
        env = cwd / entry.julia_env
        if not (env / "Manifest.toml").exists():
            raise NotRun(f"{lane.shown(env)}/Manifest.toml is missing, so the "
                         "packages are not pinned; resolve it once with "
                         "`julia --project=julia-env -e 'using Pkg; Pkg.instantiate()'` "
                         "and commit it")
        julia += [f"--project={entry.julia_env}"]
        run(julia + ["-e", "using Pkg; Pkg.instantiate()"], cwd, log)

    for stale in [o.produced for o in entry.outputs]:
        (cwd / stale).unlink(missing_ok=True)
    for produced, _ in entry.directories:
        shutil.rmtree(cwd / produced, ignore_errors=True)
        (cwd / produced).mkdir(parents=True)
    run(["spago", "build"], cwd, log)
    run([str(PUREJL), "output", "output-jl"], cwd, log)

    checkout = ""
    if entry.source:
        clone, tag = fetch_source(lane, entry.source, cwd, log)
        checkout = str(clone)
    args = [a.replace("{checkout}", checkout) for a in entry.args]
    stdout = run(julia + ["output-jl/main.jl"] + args, cwd, log)

    lines = []
    problems = []
    if entry.source:
        lines.append(f"{entry.source.package}: repository at {tag}, "
                     "the version in spago.lock")
    for o in entry.outputs:
        produced = cwd / o.produced
        committed = lane.base / o.committed
        if not produced.exists():
            problems.append(f"{o.produced}: the run did not write it")
            continue
        if record:
            committed.write_text(produced.read_text())
            lines.append(f"{o.produced}: RECORDED to {lane.shown(committed)}")
            continue
        if not committed.exists():
            problems.append(f"{o.produced}: no committed copy at {lane.shown(committed)}")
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

    for produced, committed in entry.directories:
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

    if entry.node:
        on_node = run_on_node(lane, cwd / entry.node, log)
        printed = [line for line in on_node.splitlines() if line.strip()]
        on_julia = set(stdout.splitlines())
        missing = [line for line in printed if line not in on_julia]
        if not printed:
            problems.append(f"{entry.node}/: the Node program printed nothing")
        elif missing:
            problems.append(f"{entry.node}/: {len(missing)} of {len(printed)} lines Node printed "
                            f"are not in the Julia output; first: {missing[0]!r}")
        else:
            lines.append(f"{entry.node}/: all {len(printed)} lines Node printed "
                         "are in the Julia output")

    found, wrong = check_transcript(lane, entry, stdout, record)
    lines += found
    problems += wrong

    if problems:
        raise Failed("\n".join(problems + lines))
    return lines


def check_workspaces(lane: Lane) -> list[str]:
    """Every workspace is run by a gate, or named as one that is not."""
    spaces = lane.workspaces
    listed = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard",
                             "--", *spaces.roots],
                            cwd=lane.root, capture_output=True, text=True, check=True).stdout
    found = {str(Path(name).parent) for name in listed.splitlines()
             if Path(name).name == "spago.yaml" and (lane.root / name).exists()
             and re.search(r"^workspace:", (lane.root / name).read_text(), re.M)}
    here = {lane.shown(lane.base / e.directory) for e in lane.entries}
    here |= {lane.shown(lane.base / e.directory / e.node) for e in lane.entries if e.node}
    accounted = here | set(spaces.elsewhere) | set(spaces.not_checked)
    problems = [f"{w}: no gate runs it, and this lane's table does not say so"
                for w in sorted(found - accounted)]
    problems += [f"{w}: named in this lane, but there is no such workspace"
                 for w in sorted(accounted - found)]
    problems += [f"{w}: said to be run elsewhere or by nothing, but this lane runs it"
                 for w in sorted((set(spaces.not_checked) | set(spaces.elsewhere)) & here)]
    if problems:
        raise Failed("\n".join(problems))
    others = "".join(f"{sum(g == gate for g in spaces.elsewhere.values())} by {gate}, "
                     for gate in sorted(set(spaces.elsewhere.values())))
    return [f"{len(found)} workspaces: {len(here)} run here, {others}"
            f"{len(spaces.not_checked)} by nothing",
            *(f"{w} is NOT CHECKED: {why}" for w, why in spaces.not_checked.items())]


def main(lane: Lane) -> int:
    """The command line of a lane: what `conformance/run.py` and its like run."""
    ap = argparse.ArgumentParser(prog=lane.command)
    ap.add_argument("names", nargs="*", help="entries to check (default: all)")
    ap.add_argument("--record", action="store_true",
                    help="rewrite the committed copies of the NAMED entries from this run")
    ap.add_argument("--strict", action="store_true", help="a NOT RUN fails the lane")
    ap.add_argument("--list", action="store_true", help="list the entries and exit")
    args = ap.parse_args()

    by_name = {e.name: e for e in lane.entries}
    if args.list:
        for name in by_name:
            print(name)
        return 0
    unknown = [n for n in args.names if n not in by_name]
    if unknown:
        print(f"unknown: {', '.join(unknown)}; see --list", file=sys.stderr)
        return 2
    if args.record and not args.names:
        print("--record needs the entries named: it rewrites committed files", file=sys.stderr)
        return 2
    chosen = [by_name[n] for n in args.names] if args.names else lane.entries

    # First, so that no transcript is ambiguous about what was tested.
    found, said = which_compiler()
    print(f"compiler: {said}\n", flush=True)
    if not found and os.environ.get("PUREJL"):
        return 2

    logs = lane.base / ".lane-logs"
    logs.mkdir(exist_ok=True)
    ok, failed, not_run = [], [], []

    for entry in chosen:
        print(f"==> {entry.name}", flush=True)
        began = time.time()
        try:
            for line in check_entry(lane, entry, args.record, logs):
                print(f"    {line}")
            print(f"    OK ({time.time() - began:.0f} s)")
            ok.append(entry.name)
        except NotRun as why:
            print(f"    NOT RUN: {why}")
            annotate("warning", f"{lane.title}: {entry.name} NOT RUN: {why}")
            not_run.append(entry.name)
        except Failed as why:
            for line in str(why).splitlines():
                print(f"    {line}")
            print(f"    FAILED (log: {lane.shown(logs / (entry.name + '.log'))})")
            annotate("error", f"{lane.title}: {entry.name} FAILED")
            failed.append(entry.name)

    if not args.names:
        for name, check in [*lane.checks, ("workspaces", lambda: check_workspaces(lane))]:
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
    print(f"{lane.title}: {len(ok)} ok, {len(failed)} failed, {len(not_run)} not run"
          + (f"  (failed: {', '.join(failed)})" if failed else "")
          + (f"  (not run: {', '.join(not_run)})" if not_run else ""), flush=True)
    if failed or (args.strict and not_run):
        return 1
    return 0
