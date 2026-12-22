#!/usr/bin/env python3
"""The library conformance lane: programs that judge the backend.

`test-suite/` compares two runs of a corpus written here. The entries below
hold the backend to something else: the representation table its shims are
written against, and a third party's own conformance vectors.
`bin/conformance.sh` runs this, so CI does. They live here and not among the
examples because they are evidence about the backend, and stay with it
wherever the examples go.

How an entry is built, run and compared is in bin/lane.py, the engine the
demo lane (bin/demos.py) uses too.

Usage:
    conformance/run.py                       # every entry
    conformance/run.py glassbox              # the named ones
    conformance/run.py --record repr-canary  # rewrite its committed
                                             # transcript. A deliberate act:
                                             # say why in the commit message.

Prereqs on PATH: stack (or PUREJL naming a built purejl; see bin/purejl),
spago, purs, julia, git, python3; and the network the
first time, for Glassbox's repository.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bin"))

import lane  # noqa: E402
from lane import Entry, Source, Workspaces  # noqa: E402

ENTRIES = [
    # A white-box pin on ADR-0001's representation table, the thing every
    # core shim is written against. It throws at the first contract that
    # does not hold; the transcript also holds the list of contracts, so one
    # cannot be dropped unnoticed.
    Entry("repr-canary", "repr-canary", julia_env=None, transcript=True),
    # Glassbox: a state machine as a data file, and a claim that every runtime
    # answers it the same way. Its unmodified core, compiled to Julia,
    # regenerates the conformance table for every machine in Glassbox's
    # repository, at the tag of the version the core came from, and each file
    # must be byte-identical to the one committed there, which Node
    # generated. No tolerance: it is all text and integers.
    Entry("glassbox", "glassbox", julia_env=None,
          source=Source("glassbox", "https://github.com/afcondon/purescript-glassbox.git"),
          args=["{checkout}/machines", "vectors"],
          directories=[("vectors", "{checkout}/conformance/vectors")]),
]

# The workspaces outside examples/, which the demo lane answers for.
WORKSPACES = Workspaces(
    roots=["conformance", "test-suite", "backend-jl", "perf", "perf-seam", "test-project"],
    elsewhere={
        "test-suite": "bin/conformance.sh",
        "backend-jl": "bin/conformance.sh",
        "conformance/foreign-files": "bin/conformance.sh",
        "perf": "bin/conformance.sh",
    },
    not_checked={
        "perf-seam":
            "a timing canary run by hand (perf-seam/run_seam.py)",
        "test-project":
            "an early smoke test with no expected output; test-suite/ covers the backend",
    })

if __name__ == "__main__":
    sys.exit(lane.main(lane.Lane(
        title="library conformance",
        command="conformance/run.py",
        root=ROOT,
        base=ROOT / "conformance",
        entries=ENTRIES,
        workspaces=WORKSPACES,
    )))
