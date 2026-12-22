#!/usr/bin/env python3
"""
The judge, judged: one negative control for each hole found in it so far.

A hole in the judge does not turn the suite red, so the suite cannot find one.
Each case below hands the real
`run_tests.main` (or the real `ledger.py compare`, which the optimizer lane
runs) two programs' output and a ledger, and checks the exit status and the
word it failed with. Only the compilers and the two runtimes are replaced.

Going through the front door means the same file runs against an older judge:
copy it beside an old `ledger.py` and `run_tests.py` to see which holes that
one had.

    python3 test_ledger.py        # -v names each case
"""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import ledger
import run_tests


def entry(test, js, backend, module="Test.A", **more):
    return {"module": module, "test": test, "cause": "C",
            "js": js, "backend": backend, **more}


def make_ledger(entries, lane="purejl"):
    return ledger.Ledger({"schema": 1, "backend": "julia", "causes": {"C": "."},
                          "entries": entries}, lane)


def capture(call):
    """-> (exit status, everything printed). sys.exit("text") is status 1."""
    out = io.StringIO()
    status = 0
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            call()
        except SystemExit as e:
            status = e.code or 0
            if isinstance(status, str):
                print(status)
                status = 1
    return status, out.getvalue()


class Judge(unittest.TestCase):
    maxDiff = None

    def run_suite(self, outputs, entries=(), filter=None):
        """`outputs` is {module: (js stdout, julia stdout)}."""
        argv = ["run_tests.py", "--skip-build"] + ([filter] if filter else [])
        with mock.patch.multiple(
                run_tests,
                TEST_MODULES=sorted(outputs),
                LEDGER=make_ledger(entries),
                run_js=lambda m: (outputs[m][0], None),
                run_julia=lambda m: (outputs[m][1], None)), \
                mock.patch.object(sys, "argv", argv):
            return capture(run_tests.main)

    def compare(self, js, be, entries=(), lane="backend-jl"):
        """The optimizer lane's way in: two files of bytes."""
        with tempfile.TemporaryDirectory() as d:
            for name, data in (("js", js), ("be", be)):
                (Path(d) / name).write_bytes(data)
            argv = ["ledger.py", "compare", "--lane", lane, "Test.A",
                    str(Path(d) / "js"), str(Path(d) / "be")]
            with mock.patch.object(ledger, "load",
                                   lambda lane: make_ledger(entries, lane)), \
                    mock.patch.object(sys, "argv", argv):
                return capture(ledger.main)

    def passes(self, result):
        status, out = result
        self.assertEqual(status, 0, out)
        return out

    def fails(self, result, word):
        status, out = result
        self.assertNotEqual(status, 0, f"passed:\n{out}")
        self.assertIn(word, out)
        return out

    # What must pass

    def test_ok_identical(self):
        self.passes(self.run_suite({"Test.A": ("TEST x: 1\n", "TEST x: 1\n")}))

    def test_ok_ledgered_divergence_exactly_as_recorded(self):
        out = self.passes(self.run_suite(
            {"Test.A": ("TEST x: 1\n", "TEST x: 2\n")}, [entry("x", "1", "2")]))
        self.assertIn("1 known divergences", out)

    def test_ok_filtered_run_ignores_entries_outside_the_filter(self):
        outputs = {"Test.A": ("TEST x: 1\n", "TEST x: 1\n"),
                   "Test.B": ("TEST y: 1\n", "TEST y: 2\n")}
        self.passes(self.run_suite(
            outputs, [entry("y", "1", "2", module="Test.B"),
                      entry("z", "1", "2", module="Test.Gone")], filter="Test.A"))

    def test_ok_lane_declared_identical(self):
        self.passes(self.compare(
            b"TEST x: 1\n", b"TEST x: 1\n",
            [entry("x", "1", "2", lanes={"backend-jl": "1"})]))

    # Either side of a ledgered divergence moves

    def test_reference_moved_to_meet_ours_is_stale(self):
        self.fails(self.run_suite(
            {"Test.A": ("TEST x: 2\n", "TEST x: 2\n")}, [entry("x", "1", "2")]),
            "STALE")

    def test_ours_moved_to_meet_the_reference_is_stale(self):
        self.fails(self.run_suite(
            {"Test.A": ("TEST x: 1\n", "TEST x: 1\n")}, [entry("x", "1", "2")]),
            "STALE")

    def test_reference_moved_elsewhere_is_mismatch(self):
        self.fails(self.run_suite(
            {"Test.A": ("TEST x: 9\n", "TEST x: 2\n")}, [entry("x", "1", "2")]),
            "MISMATCH")

    def test_ours_moved_elsewhere_is_mismatch(self):
        self.fails(self.run_suite(
            {"Test.A": ("TEST x: 1\n", "TEST x: 9\n")}, [entry("x", "1", "2")]),
            "MISMATCH")

    def test_declared_identical_lane_at_an_unrecorded_value_is_mismatch(self):
        self.fails(self.compare(
            b"TEST x: 9\n", b"TEST x: 9\n",
            [entry("x", "1", "2", lanes={"backend-jl": "1"})]), "MISMATCH")

    def test_entry_that_records_no_divergence_is_refused(self):
        self.fails(capture(lambda: self.run_suite(
            {"Test.A": ("TEST x: 1\n", "TEST x: 1\n")}, [entry("x", "1", "1")])),
            "records no divergence")

    # An entry nothing exercised

    def test_entry_whose_test_never_ran(self):
        self.fails(self.run_suite(
            {"Test.A": ("TEST x: 1\n", "TEST x: 1\n")}, [entry("gone", "1", "2")]),
            "UNEXERCISED")

    def test_entry_whose_module_never_ran(self):
        self.fails(self.run_suite(
            {"Test.A": ("TEST x: 1\n", "TEST x: 1\n")},
            [entry("x", "1", "2", module="Test.Gone")]), "UNEXERCISED")

    def test_filtered_run_still_answers_for_its_own_entries(self):
        self.fails(self.run_suite(
            {"Test.A": ("TEST x: 1\n", "TEST x: 1\n")}, [entry("gone", "1", "2")],
            filter="Test.A"), "UNEXERCISED")

    # Unledgered divergence, and output that cannot be judged by name

    def test_unledgered_divergence(self):
        self.fails(self.run_suite({"Test.A": ("TEST x: 1\n", "TEST x: 2\n")}), "FAIL")

    def test_test_missing_on_ours(self):
        self.fails(self.run_suite(
            {"Test.A": ("TEST x: 1\nTEST y: 1\n", "TEST x: 1\n")}), "STRUCTURE")

    def test_duplicate_name_wrong_then_right(self):
        self.fails(self.run_suite(
            {"Test.A": ("TEST x: 1\nTEST x: 1\n", "TEST x: 9\nTEST x: 1\n")}),
            "more than once")

    def test_duplicate_name_on_ours_only(self):
        self.fails(self.run_suite(
            {"Test.A": ("TEST x: 1\n", "TEST x: 9\nTEST x: 1\n")}), "more than once")

    def test_module_that_prints_nothing(self):
        self.fails(self.run_suite({"Test.A": ("", "")}), "nothing was compared")

    def test_module_that_prints_no_test_line(self):
        self.fails(self.run_suite({"Test.A": ("=== A ===\n", "=== A ===\n")}),
                   "nothing was compared")

    def test_filter_that_selects_no_module(self):
        self.fails(self.run_suite(
            {"Test.A": ("TEST x: 1\n", "TEST x: 1\n")}, filter="Typo"),
            "nothing was run")

    # A line ends at "\n" and nowhere else

    def test_unicode_separator_is_not_a_newline(self):
        for sep in "\u2028\u2029\x85\x0b\x0c\x1c\x1d\x1e\r":
            with self.subTest(sep=repr(sep)):
                self.fails(self.run_suite(
                    {"Test.A": (f"TEST x: a{sep}b\n", "TEST x: a\nb\n")}), "FAIL")

    def test_ledgered_value_holding_u2028_is_compared_whole(self):
        out = self.passes(self.run_suite(
            {"Test.A": ("TEST x: a\u2028b\n", "TEST x: a\u2028c\n")},
            [entry("x", "a\u2028b", "a\u2028c")]))
        self.assertIn("1 known divergences", out)

    def test_carriage_return_survives_the_optimizer_lane(self):
        self.fails(self.compare(b"TEST x: a\r\n", b"TEST x: a\n"), "FAIL")

    def test_carriage_return_survives_the_oracle_lane(self):
        r = run_tests.sh([sys.executable, "-c",
                          "import sys; sys.stdout.buffer.write(b'a\\r\\nb\\rc')"])
        self.assertEqual(r.stdout, "a\r\nb\rc")

    def test_invalid_utf8_is_not_the_replacement_character(self):
        self.fails(self.compare(b"TEST x: \xef\xbf\xbd\n", b"TEST x: \xff\n"), "FAIL")


if __name__ == "__main__":
    unittest.main()
