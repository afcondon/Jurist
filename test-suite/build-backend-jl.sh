#!/usr/bin/env bash
# Not silenced: against an optimizer whose API had moved the build failed, the
# lane ran whatever stale output/ it found, and reported on a program nobody
# had built (review X7). A failure here fails the lane, and it runs nothing.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../backend-jl"
spago build >&2
