#!/usr/bin/env python3
"""The foreign-file lane: where purejl finds a module's Julia foreign.

The corpus in test-suite/ is FFI-free, so it can only ever reach the built-in
shims. This lane holds the rest of ADR-0002's "Which shim is used", on a small
program whose foreigns have a JavaScript and a Julia side, so that every run
is compared with Node:

  - a `.jl` beside the `.purs` is found, and wins over `ffi-jl/`;
  - `ffi-jl/` still serves a module that has none;
  - a library's foreign travels with it, both as a package of the same
    workspace and in the layout a registry package is installed in
    (`.spago/p/<name>-<version>/src/...`);
  - a user's file replaces a built-in shim of the same module, and for an
    operation the compiler inlines it does so only in part (a hazard, pinned);
  - a foreign that Main reaches and nothing supplies stops purejl, also when an
    earlier build left a copy in the output directory; one that Main does not
    reach does not.

Everything is built in a scratch directory, so nothing here can pass on what
an earlier run left behind. It is not an entry of conformance/run.py because
an entry is one program built once, and this is one program built many ways.
Pythia has the same lane (its conformance/foreign-files): change both.

Usage: run.py [--backend-jl]     The flag also runs the program through the
optimizer lane; backend-jl must be built.

Prereqs on PATH: stack (or PUREJL naming a built purejl; see bin/purejl),
purs, spago, julia, node.
"""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "bin"))

from lane import PUREJL, which_compiler  # noqa: E402

EXPECTED = """\
TEST beside: beside the module
TEST beside-curried: 5
TEST fallback: FFI-JL
TEST packaged: hello from the library, program!
TEST add-known: 10
TEST add-dictionary: 10
"""

failures = []


def check(what, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {what}", flush=True)
    if not ok:
        failures.append(what)
        for line in str(detail).strip().splitlines()[-12:]:
            print(f"         {line}")


def run(cwd, *cmd):
    return subprocess.run([str(c) for c in cmd], cwd=cwd,
                          capture_output=True, text=True)


def must(cwd, *cmd):
    r = run(cwd, *cmd)
    if r.returncode != 0:
        sys.exit(f"{' '.join(map(str, cmd[:3]))} failed ({r.returncode}) "
                 f"in {cwd}\n{r.stdout}{r.stderr}")
    return r.stdout


def program_output(cwd, *cmd):
    r = run(cwd, *cmd)
    return r.stdout if r.returncode == 0 else f"exit {r.returncode}\n{r.stdout}{r.stderr}"


def purejl(work, out="output-jl"):
    return run(work, PUREJL, "output", out)


def on_node(work):
    return program_output(work, "node", "--input-type=module", "-e",
                          'import("./output/Main/index.js").then(m => m.main())')


def on_julia(work, out="output-jl"):
    return program_output(work, "julia", f"{out}/main.jl")


def through_backend_jl(work):
    """The optimizer lane. It takes the runtime and every foreign from purejl's
    output, so it inherits the rule: the copies are its README's."""
    out = work / "output-jl-opt"
    shutil.rmtree(out, ignore_errors=True)
    must(ROOT / "backend-jl", "node", "run.mjs", "--corefn-dir", work / "output",
         "--output-dir", out, "--main", "Main")
    for f in [work / "output-jl/purejl_runtime.jl",
              *(work / "output-jl").glob("*_foreign.jl")]:
        shutil.copy(f, out)
    return on_julia(work, "output-jl-opt")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend-jl", action="store_true")
    args = ap.parse_args()

    found, said = which_compiler()
    print(f"compiler: {said}\n", flush=True)
    if not found:
        return 2

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp).resolve()

        def compile_and_run(work, label):
            r = purejl(work)
            check(f"{label}: purejl succeeds", r.returncode == 0, r.stdout + r.stderr)
            js, jl = on_node(work), on_julia(work)
            check(f"{label}: Node prints what is expected", js == EXPECTED, js)
            check(f"{label}: Julia prints the same", jl == js, jl)
            if args.backend_jl:
                jl = through_backend_jl(work)
                check(f"{label}, through backend-jl: Julia prints the same", jl == js, jl)

        # 1. A program and a library, two packages of one workspace.
        work = tmp / "workspace"
        shutil.copytree(HERE, work, ignore=shutil.ignore_patterns(
            ".spago", "output", "output-jl", "run.py", "__pycache__"))
        must(work, "spago", "build")
        sources = must(work, "spago", "sources", "-p", "foreign-files").split()
        must(work, "purs", "compile", "--codegen", "corefn,js", *sources)
        compile_and_run(work, "workspace")

        # 2. The same library as spago installs a registry package: only what
        # is under .spago/p/, with no trace of where it was written.
        work2 = tmp / "installed"
        work2.mkdir()
        for d in ("src", "ffi-jl"):
            shutil.copytree(work / d, work2 / d)
        shutil.copytree(work / ".spago/p", work2 / ".spago/p")
        package = work2 / ".spago/p/packaged-greeting-1.0.0"
        shutil.copytree(work / "library/src", package / "src")
        installed = [s for s in sources if not s.startswith("library/")]
        if len(installed) == len(sources):
            sys.exit(f"spago sources names no library/ path: {sources}")
        must(work2, "purs", "compile", "--codegen", "corefn,js", *installed,
             ".spago/p/packaged-greeting-1.0.0/src/**/*.purs")
        compile_and_run(work2, "installed")

        # 3. The negative control. The output directory still holds the copy
        # the run above made; it must not be mistaken for a supplied file.
        shim = package / "src/Packaged/Greeting.jl"
        text = shim.read_text()
        shim.unlink()
        for label, out in (("over an earlier build", "output-jl"),
                           ("into an empty directory", "output-fresh")):
            r = purejl(work2, out)
            said = r.stdout + r.stderr
            check(f"a missing foreign stops purejl, {label}", r.returncode == 1, said)
            check("  and it names the module and both places it looked, on stderr",
                  all(s in r.stderr for s in (
                      "Packaged.Greeting",
                      ".spago/p/packaged-greeting-1.0.0/src/Packaged/Greeting.jl",
                      "ffi-jl/Packaged_Greeting_foreign.jl")), said)
            check("  and does not name the module Main does not reach",
                  "Local.Unreached" not in said, said)

        # With no Main there is no telling what a program will reach, so a
        # missing foreign is reported and does not stop the build.
        aside = tmp / "Main-corefn"
        shutil.move(work2 / "output/Main", aside)
        r = purejl(work2, "output-library")
        check("with no Main, a missing foreign is a warning on stderr",
              r.returncode == 0 and "Warning: Packaged.Greeting" in r.stderr,
              r.stdout + r.stderr)
        shutil.move(aside, work2 / "output/Main")

        shim.write_text(text)
        compile_and_run(work2, "installed, the file put back")

        # 4. Precedence. With no file beside it, a module takes ffi-jl/'s.
        (work2 / "src/Local/Beside.jl").unlink()
        purejl(work2)
        jl = on_julia(work2)
        check("ffi-jl/ serves a module with no file beside it",
              jl == EXPECTED.replace("beside the module", "ffi-jl"), jl)

        # A user's file replaces a built-in shim, by either route (the hazard
        # ADR-0002 records). Data.Unit has a built-in one.
        out = work2 / "output-jl/Data_Unit_foreign.jl"
        builtin = out.read_text()
        by_ffi, beside = "unit = nothing  # by ffi-jl\n", "unit = nothing  # beside\n"
        check("Data.Unit has a built-in shim to replace",
              "unit" in builtin and builtin not in (by_ffi, beside), builtin)
        (work2 / "ffi-jl/Data_Unit_foreign.jl").write_text(by_ffi)
        purejl(work2)
        check("a file in ffi-jl/ replaces a built-in shim",
              out.read_text() == by_ffi, out.read_text())
        [unit] = (work2 / ".spago/p").glob("prelude-*/src/Data/Unit.purs")
        unit.with_suffix(".jl").write_text(beside)
        purejl(work2)
        check("a file beside the module replaces both",
              out.read_text() == beside, out.read_text())

        # 5. HAZARD, pinned and not endorsed: the replacement is partial. The
        # compilers write `+` for `Int` addition at a known type and never ask
        # the shim; addition through a dictionary does. If one of these fails
        # the hazard has changed, for better or worse: read ADR-0002's note.
        ours = work / "output-jl/Data_Semiring_foreign.jl"
        builtin = ours.read_text()
        replaced = builtin.replace("intAdd(x) = y -> x + y", "intAdd(x) = y -> 999")
        check("Data.Semiring has a built-in intAdd to replace", replaced != builtin, builtin)
        (work / "ffi-jl/Data_Semiring_foreign.jl").write_text(replaced)
        purejl(work)
        partial = EXPECTED.replace("add-dictionary: 10", "add-dictionary: 999")
        jl = on_julia(work)
        check("HAZARD: a replaced intAdd changes `sum` and not `a + b`", jl == partial, jl)
        if args.backend_jl:
            jl = through_backend_jl(work)
            check("HAZARD, through backend-jl: the same", jl == partial, jl)

    if failures:
        print(f"foreign files: {len(failures)} checks FAILED")
        return 1
    print("foreign files: ALL CHECKS HOLD")
    return 0


if __name__ == "__main__":
    sys.exit(main())
