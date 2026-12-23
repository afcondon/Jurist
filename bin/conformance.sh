#!/usr/bin/env bash
# Conformance lane (ADR-0002, ADR-0004): the mechanical gate for any change to
# the code generator, the runtime, or a core shim. Runs the representation
# canary, a library's own conformance vectors and the cross-backend
# differential suite; exits non-zero if any drifts. CI calls this; a
# contributor can run it locally before pushing.
#
# Jurist has TWO implementations (ADR-0009), and the lanes below answer
# different questions:
#
#   1. The DIFFERENTIAL suite — the same FFI-free source on JS and Julia,
#      diffed byte-for-byte, through the ORACLE (`purejl`). Answers "does this
#      mean the same thing on both runtimes?", and is what any correctness
#      claim rests on. The representation canary guards the ADR-0001 table it
#      depends on, and Glassbox's vectors hold a real library to answers a
#      third party committed (both in conformance/, run by conformance/run.py).
#   2. The OPTIMIZER lane — backend-jl/ consuming
#      purescript-backend-optimizer's IR. Same corpus, different path through
#      the compiler.
#   3. FOREIGN FILES — where a user's or a library's own Julia foreign is
#      found (conformance/foreign-files, ADR-0002). The corpus is FFI-free, so
#      lane 1 only ever reaches the built-in shims.
#   4. The NO-FORK check — backend-jl must not carry its own copy of the
#      runtime or of any foreign shim. Gnomon kept two Go runtimes, they
#      diverged by two symbols, and only a red CI found it; the cheap gate is
#      to assert the second copy does not exist.
#
# Prereqs on PATH: stack, purs, spago, julia, node, git, python3.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# The corpus, the reference and the judge are the conformance kit's, at the
# commit in bin/kit-pin. Without it there is no gate, so no kit is a failure
# and not a NOT RUN.
echo "==> the conformance kit (bin/kit)"
kit="$(bin/kit)"

# The judge first. A hole in it makes every lane below green for nothing, and
# this needs no compiler and takes a moment.
echo "==> the judge's own negative controls"
python3 "$kit/judge/test_judge.py"

# bin/purejl is the compiler every step below runs. PUREJL names a prebuilt
# one, and then nothing is built and this gate vouches for that binary, not for
# the sources here; the lines it prints say which.
if [[ -z "${PUREJL:-}" ]]; then
  echo "==> building purejl (stack)"
  stack build
fi
echo "==> the compiler under test"
bin/purejl --which

# The representation canary and Glassbox's vectors. --strict: an entry that
# does not run fails this gate, here as on CI.
echo "==> library conformance (conformance/)"
conformance/run.py --strict

# The optimizer is a sibling checkout, PINNED to the commit in
# bin/optimizer-pin. Unpinned, upstream b8d96a9 (2026-07-24) changed an API
# backend-jl uses and the lane broke without anyone changing this repo (review
# X7). A checkout at any other commit is not the lane this repo vouches for,
# so it is NOT RUN, with the reason, rather than run and trusted. CI checks
# out exactly the pin, so the lane runs there.
opt_pin="$(head -1 bin/optimizer-pin)"
opt_dir=../purescript-backend-optimizer
opt_why=""
if [[ ! -d "$opt_dir" ]]; then
  opt_why="$opt_dir is not checked out beside this repo"
elif [[ "$(git -C "$opt_dir" rev-parse HEAD)" != "$opt_pin" ]]; then
  opt_why="$opt_dir is at $(git -C "$opt_dir" rev-parse --short HEAD), not the pinned ${opt_pin:0:7} (bin/optimizer-pin)"
fi
lanes=(--lane purejl)
if [[ -z "$opt_why" ]]; then
  lanes+=(--lane backend-jl)
fi

# Both lanes are in test-suite/adapter.toml; the ledger is ours, beside it.
echo "==> differential suite: the kit's corpus, on both lanes (test-suite)"
python3 "$kit/judge/run.py" --adapter test-suite/adapter.toml "${lanes[@]}"

if [[ -n "$opt_why" ]]; then
  echo "    backend-jl NOT RUN — $opt_why."
  echo "    To run it: git -C $opt_dir checkout $opt_pin (see backend-jl/README.md)."
  if [[ "${GITHUB_ACTIONS:-}" == "true" ]]; then
    echo "::warning title=Optimizer lane NOT RUN::backend-jl was not tested: $opt_why. Nothing here vouches for the optimizer lane."
  fi
fi

echo "==> foreign files: beside the module, in ffi-jl/, in a library, missing (conformance/foreign-files)"
# Through the optimizer lane as well, wherever that lane ran just above.
if [[ -z "$opt_why" ]]; then
  conformance/foreign-files/run.py --backend-jl
else
  conformance/foreign-files/run.py
  echo "    NOT RUN through the optimizer lane — $opt_why."
fi

echo "==> no-fork check: backend-jl owns no runtime and no foreign shims"
strays="$(find backend-jl -name 'purejl_runtime.jl' -o -name '*_foreign.jl' 2>/dev/null || true)"
if [[ -n "$strays" ]]; then
  echo "$strays"
  echo "::error::backend-jl must consume the oracle lane's runtime and shims, not carry copies (ADR-0009)"
  exit 1
fi
echo "    none, as required"

echo "==> performance canary (perf)"
# Gates on CHECKSUMS — the shapes must compute the same answers on both
# backends, and a benchmark that is quietly wrong is how a perf suite stays
# green while what it measures rots.
#
# Timing drift gates too (--gate-drift), wherever this machine has its own
# baseline (perf/baselines/<machine>.json). Where it has none, which includes
# every CI runner, run_perf.py says the drift gate was NOT RUN, in the log and
# as an annotation; checksums gate everywhere. The canary also runs the
# backend-jl lane when the optimizer is checked out, and says NOT RUN when
# it is not.
#
# The drift gate did not gate when the lane was built. What changed is not
# the per-shape tolerance, which is still 2.0x, but the POPULATION it applies
# to. Six back-to-back runs of all three backends on an
# idle machine (2026-08-01) put the worst run-to-run spread over ALL measured
# rows at 5.74x — a 2.0x gate over that would have fired on noise nearly every
# run. Restricted to rows the runner marks as gated — largest n of each shape,
# and only above an absolute floor where the timing carries information — the
# worst spread was 1.69x and the median 1.10x. See CALIBRATION,
# GATE_MIN_STEADY_US and TOLERANCE in run_perf.py.
(
  cd perf
  python3 run_perf.py --gate-drift
)

# Report, not a gate: regenerating here is what stops the index going stale,
# since it is read off the backends' own source. Requires the sibling repos and
# a resolved package set; skipped rather than failed when either is absent.
echo "==> portability index (report)"
if python3 bin/portability-index.py -o /dev/null 2>/dev/null; then
  python3 bin/portability-index.py -o "$ROOT/../../docs/kb/reference/portability-index.md" \
    || echo "note: index generated but not written (docs repo not found)"
else
  echo "note: skipped — sibling backends or resolved package set not available"
fi

echo "==> conformance lane GREEN"
