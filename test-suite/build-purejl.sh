#!/usr/bin/env bash
# build-purejl.sh KIT OUT: the corpus to CoreFn, and the CoreFn to Julia.
set -euo pipefail
purejl="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/bin/purejl"
"$purejl" --which >&2
"$1/corpus/compile.py" --codegen corefn --output "$2/output"
cd "$2"
"$purejl" output output-jl > purejl.log || { tail -20 purejl.log >&2; exit 1; }
{ grep Warning purejl.log || true; } >&2
