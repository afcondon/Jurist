#!/usr/bin/env python3
"""
The divergence ledger, and the one judge every conformance lane uses.

A test either prints the same value on this backend as on the JS reference,
or it is in `divergences.json` WITH BOTH VALUES. Nothing else passes.

Two holes this closes (REVIEW-2026-10, X3 a and b):

  - A ledger of (module, test) NAMES passed a ledgered test whatever value it
    printed. A divergence is a claim about two specific values ("JS wraps to
    -2147483648, we print 2147483648"); if either value moves, the claim is
    no longer the one that was triaged, and the lane says so.
  - The optimizer lanes did not read the ledger at all. They exempted any
    diff line whose text matched INT64|ASTRAL|STACK|NEGZERO, so a regression
    in any test whose NAME carried one of those words could not fail them.
    Now every lane imports this module and reads the same file.

And it reports the opposite drift. The ledger is the published answer to "what
can I NOT rely on across platforms?", so an entry that is no longer true is as
wrong as a divergence that is missing from it. Every entry has to be exercised
by the run, and every way of not being true has a name that fails it:

  - MISMATCH: the two sides differ, but not by the two recorded values; or a
    lane declared identical is identical at a value that is not the recorded
    JS one. It does not matter which side moved.
  - STALE: the two sides print the same value, so there is no divergence. This
    too holds whichever side moved. It used to be raised only when OURS did:
    when `integers` 6.0.2 changed JS's `rem 1 0` from NaN to our 0, the entry
    stayed, recording a value JS no longer printed.
  - UNEXERCISED: the test the entry names did not run, so nothing is known
    about it. Restore the test, or remove the entry.

Usage as a library (run_tests.py):
    led = ledger.load()
    v = led.judge(module, js_stdout, backend_stdout)
    ...
    never_ran = led.unexercised(modules_judged)

Usage from a lane script:
    python3 ledger.py compare --lane backend-py Test.Foo js.txt be.txt
    python3 ledger.py stale --lane backend-py Test.Foo Test.Bar ...
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "divergences.json"
SCHEMA = 1

TEST_LINE = re.compile(r"^TEST ([^:]+): (.*)$")


def decode(output):
    """A program's output as text, with every byte still accounted for.

    Python's text mode turns CRLF and a lone CR into LF, so a program that
    printed one compared equal to a program that printed the other. And bytes
    that are not UTF-8 stay distinguishable from a real U+FFFD.
    """
    return output.decode("utf-8", errors="surrogateescape")


def parse_output(stdout):
    """-> (tests {name: value}, order [name], other [non-TEST lines])

    `order` keeps every repeat, so that `duplicates` can report it. `tests`
    keeps a name's first value; it used to keep the last, so a wrong value
    followed by a right one under the same name passed.
    """
    tests, order, other = {}, [], []
    # A line ends at "\n" and nowhere else. `str.splitlines` also breaks at
    # U+2028, U+2029, U+0085, \x0b, \x0c, \x1c to \x1e and "\r", so a value
    # holding one was cut short and its tail compared as something else.
    for line in (stdout or "").split("\n"):
        m = TEST_LINE.match(line)
        if m:
            tests.setdefault(m.group(1), m.group(2))
            order.append(m.group(1))
        else:
            other.append(line)
    return tests, order, other


def duplicates(order):
    """Test names that appear more than once, in first-seen order."""
    return [name for name, n in Counter(order).items() if n > 1]


class Verdict:
    """What one module's comparison found. `ok` is the only thing a lane
    needs; the lists are what it prints."""

    def __init__(self, module):
        self.module = module
        self.identical = 0
        self.known = []      # (name, js, be)           ledgered and exact
        self.fail = []       # (name, js, be)           unledgered divergence
        self.mismatch = []   # (name, js, be, entry)    ledgered, value moved
        self.stale = []      # (name, js)               ledgered, no divergence
        self.unexercised = []  # name                   ledgered, test never ran
        self.structure = []  # str                      output not comparable by name

    @property
    def ok(self):
        return not (self.fail or self.mismatch or self.stale
                    or self.unexercised or self.structure)

    @property
    def total(self):
        return self.identical + len(self.known) + len(self.fail) + len(self.mismatch)

    def lines(self, backend):
        out = []
        for name, js, be in self.known:
            out.append(f"  KNOWN     {self.module}/{name}: js={js!r} {backend}={be!r}")
        for name, js, be in self.fail:
            out.append(f"  FAIL      {self.module}/{name}: js={js!r} {backend}={be!r}"
                       f"  (not in the ledger)")
        for name, js, be, e in self.mismatch:
            out.append(f"  MISMATCH  {self.module}/{name}: js={js!r} {backend}={be!r}"
                       f"  (ledger says js={e['js']!r} {backend}={e['backend']!r})")
        for name, js in self.stale:
            out.append(f"  STALE     {self.module}/{name}: now identical ({js!r})"
                       f" — remove it from divergences.json")
        for name in self.unexercised:
            out.append(unexercised_line(
                self.module, name, "no such test in this module's output"))
        for s in self.structure:
            out.append(f"  STRUCTURE {self.module}: {s}")
        return out


def unexercised_line(module, name, why):
    return (f"  UNEXERCISED {module}/{name}: {why}"
            f" — restore the test, or remove the entry from divergences.json")


class Ledger:
    def __init__(self, data, lane):
        if data.get("schema") != SCHEMA:
            sys.exit(f"divergences.json: schema {data.get('schema')!r}, "
                     f"expected {SCHEMA}")
        self.backend = data["backend"]
        self.causes = data["causes"]
        self.lane = lane
        self.entries = {}
        for e in data["entries"]:
            key = (e["module"], e["test"])
            if key in self.entries:
                sys.exit(f"divergences.json: duplicate entry {key}")
            if e["cause"] not in self.causes:
                sys.exit(f"divergences.json: {key} cites unknown cause "
                         f"{e['cause']!r}")
            # Both sides recorded the same, on every lane: not a divergence,
            # and `judge` would read it as a declared-identical test.
            if all(v == e["js"]
                   for v in [e["backend"], *e.get("lanes", {}).values()]):
                sys.exit(f"divergences.json: {key} records no divergence: "
                         f"every value is {e['js']!r}")
            self.entries[key] = e

    def expected(self, entry):
        """The backend value this lane must print. A lane may differ from the
        oracle lane only where the entry says so, by lane name."""
        return entry.get("lanes", {}).get(self.lane, entry["backend"])

    def judge(self, module, js_stdout, be_stdout):
        v = Verdict(module)
        js, js_order, js_other = parse_output(js_stdout)
        be, be_order, be_other = parse_output(be_stdout)
        # A name is a key: one value per name, on each side. Two lines under
        # one name cannot both be judged, even when they agree.
        for side, order in (("js", js_order), (self.backend, be_order)):
            twice = duplicates(order)
            if twice:
                v.structure.append(
                    f"test names printed more than once on {side}: {twice}")
        # Two empty outputs are equal, and say nothing.
        if not js_order:
            v.structure.append("no TEST lines on js: nothing was compared")
        for name in js:
            jsv, bev = js[name], be.get(name)
            entry = self.entries.get((module, name))
            if entry is None:
                if jsv == bev:
                    v.identical += 1
                else:
                    v.fail.append((name, jsv, bev))
                continue
            want = self.expected(entry)
            # Compare with the RECORDED js value, never only with the one JS
            # just printed: `want == jsv` is also true when the reference has
            # moved to meet us, which is the entry being no longer needed.
            exact = jsv == entry["js"] and bev == want
            if exact and jsv == bev:
                # A lane-specific "identical" override: not a divergence on
                # this lane, by declaration.
                v.identical += 1
            elif exact:
                v.known.append((name, jsv, bev))
            elif jsv == bev and want != entry["js"]:
                v.identical += 1
                v.stale.append((name, jsv))
            else:
                v.mismatch.append(
                    (name, jsv, bev, {"js": entry["js"], "backend": want}))
        for (m, name) in self.entries:
            if m == module and name not in js:
                v.unexercised.append(name)
        missing = sorted(set(js) - set(be))
        extra = sorted(set(be) - set(js))
        if missing:
            v.structure.append(f"tests missing on {self.backend}: {missing}")
        if extra:
            v.structure.append(f"tests only on {self.backend}: {extra}")
        if js_other != be_other:
            v.structure.append(
                f"non-TEST output differs ({len(js_other)} js lines, "
                f"{len(be_other)} {self.backend} lines)")
        return v

    def unexercised(self, modules_judged, within=None):
        """Entries whose module was never judged. (`judge` reports those whose
        module ran without the test.) A filtered run passes the modules it
        selected as `within`, and is answerable for no others."""
        judged = set(modules_judged)
        return sorted((m, t) for (m, t) in self.entries
                      if m not in judged and (within is None or m in within))


def load(lane=None, path=LEDGER):
    data = json.loads(Path(path).read_text())
    return Ledger(data, lane or data["backend"])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compare", help="judge one module's two outputs")
    c.add_argument("--lane", required=True)
    c.add_argument("module")
    c.add_argument("js_out")
    c.add_argument("be_out")
    s = sub.add_parser("stale", help="entries whose module was not judged")
    s.add_argument("--lane", required=True)
    s.add_argument("modules", nargs="*")
    args = ap.parse_args()

    led = load(args.lane)
    if args.cmd == "compare":
        v = led.judge(args.module, decode(Path(args.js_out).read_bytes()),
                      decode(Path(args.be_out).read_bytes()))
        for line in v.lines(args.lane):
            print(line)
        kind = ("identical" if not v.known else
                f"{len(v.known)} ledgered") if v.ok else "FAIL"
        print(f"RESULT {kind} {v.identical}/{v.total}")
        sys.exit(0 if v.ok else 1)
    else:
        gone = led.unexercised(args.modules)
        for m, t in gone:
            print(unexercised_line(m, t, "its module was not judged in this run"))
        sys.exit(1 if gone else 0)


if __name__ == "__main__":
    main()
