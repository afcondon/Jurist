#!/usr/bin/env bash
# run-backend-jl.sh PUREJL_OUT PROGRAM MODULE
#
# Each program is emitted for its own main, because --main prunes every binding
# that main does not reach. So the emit step is here and not in the build, and
# a module that cannot be emitted fails by itself.
set -euo pipefail
backend="$(cd "$(dirname "${BASH_SOURCE[0]}")/../backend-jl" && pwd)"
rm -rf "$2"
mkdir -p "$2"
node "$backend/run.mjs" --corefn-dir "$1/output" --output-dir "$2" --main "$3" >&2
cp "$1/output-jl/purejl_runtime.jl" "$1"/output-jl/*_foreign.jl "$2/"
exec julia "$2/main.jl"
