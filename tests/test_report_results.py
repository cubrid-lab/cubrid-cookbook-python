"""Offline tests for scripts/report_results.py, unittest_junit.py and the runner (#461)."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import report_results  # noqa: E402
import unittest_junit  # noqa: E402


def load_runner():  # noqa: ANN201
    spec = importlib.util.spec_from_file_location(
        "run_offline_tests", ROOT / "scripts/run_offline_tests.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def junit(cases: str) -> str:
    return f'<testsuites><testsuite name="x">{cases}</testsuite></testsuites>'


class ParseJunitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.dir, ignore_errors=True))

    def parse(self, xml: str) -> dict[str, int] | None:
        path = self.dir / "j.xml"
        path.write_text(xml, encoding="utf-8")
        return report_results.parse_junit(path)

    def test_counts_every_outcome_once(self) -> None:
        counts = self.parse(
            junit(
                '<testcase classname="a" name="ok"/>'
                '<testcase classname="a" name="bad"><failure/></testcase>'
                '<testcase classname="a" name="err"><error/></testcase>'
                '<testcase classname="a" name="skip"><skipped/></testcase>'
                '<testcase classname="a" name="xf"><skipped type="pytest.xfail"/></testcase>'
            )
        )
        self.assertEqual(
            counts,
            {
                "selected": 5,
                "passed": 1,
                "failed": 1,
                "errors": 1,
                "skipped": 1,
                "xfailed": 1,
                "xpassed": 0,
            },
        )

    def test_failed_test_with_erroring_teardown_counts_once_as_error(self) -> None:
        counts = self.parse(
            junit(
                '<testcase classname="a" name="t"><failure/></testcase>'
                '<testcase classname="a" name="t"><error/></testcase>'
            )
        )
        self.assertEqual((counts["selected"], counts["failed"], counts["errors"]), (1, 0, 1))
        self.assertEqual(sum(counts[k] for k in report_results.COUNTS[1:]), counts["selected"])

    def test_missing_and_malformed_files_are_none(self) -> None:
        self.assertIsNone(report_results.parse_junit(self.dir / "absent.xml"))
        self.assertIsNone(self.parse("<testsuite"))

    def parse_bytes(self, data: bytes) -> dict[str, int] | None:
        path = self.dir / "j.xml"
        path.write_bytes(data)
        return report_results.parse_junit(path)

    def test_declarations_nul_and_undecodable_reports_are_none_and_never_pass(self) -> None:
        # Each report holds or injects a passing case; ElementTree accepts the
        # declarations, so without the check they counted one passed test (#600).
        case = '<testcase classname="a" name="ok"/>'
        reports = {
            "internal entity": f"<!DOCTYPE t [<!ENTITY ok '{case}'>]>{junit('&ok;')}".encode(),
            "internal DTD": f"<!DOCTYPE t [<!ELEMENT x ANY>]>{junit(case)}".encode(),
            "external DTD": f'<!DOCTYPE t SYSTEM "junit.dtd">{junit(case)}'.encode(),
            "mixed case": f"<!dOcTyPe t [<!EnTiTy ok 'x'>]>{junit(case)}".encode(),
            "declared latin-1 entity": (
                '<?xml version="1.0" encoding="ISO-8859-1"?>'
                f"<!DOCTYPE t [<!ENTITY ok '{case}'>]>{junit('&ok;')}"
            ).encode("latin-1"),
            "NUL byte": junit(case).encode() + b"\x00",
            "UTF-16": junit(case).encode("utf-16"),
            "malformed bytes": junit(case).encode()[:-5] + b"\xff\xfe",
            "multi-byte declared encoding": (
                f'<?xml version="1.0" encoding="Shift_JIS"?>{junit(case)}'
            ).encode(),
            "unknown encoding": f'<?xml version="1.0" encoding="no-such"?>{junit(case)}'.encode(),
        }
        for name, data in reports.items():
            with self.subTest(name):
                self.assertIsNone(self.parse_bytes(data))
                path = self.dir / "j.xml"
                clean = report_results.suite_entry(name, ["cmd"], 0, path, self.dir)
                self.assertEqual(clean["status"], "INCOMPLETE")
                failing = report_results.suite_entry(name, ["cmd"], 1, path, self.dir)
                self.assertEqual(failing["status"], "FAIL")
                summary = report_results.build_summary("test", [clean, failing])
                self.assertNotIn("<", report_results.console_line(summary))
                self.assertNotIn("<", json.dumps(summary))

    def test_valid_reports_in_declared_encodings_keep_their_counts(self) -> None:
        body = junit(
            '<testcase classname="café" name="ok"/><testcase name="f"><failure/></testcase>'
        )
        reports = {
            "UTF-8": body.encode(),
            "UTF-8 BOM": body.encode("utf-8-sig"),
            "declared UTF-8": f'<?xml version="1.0" encoding="utf-8"?>{body}'.encode(),
            "declared ISO-8859-1": (
                f'<?xml version="1.0" encoding="ISO-8859-1"?>{body}'.encode("latin-1")
            ),
            "declared ASCII": (
                f'<?xml version="1.0" encoding="US-ASCII"?>{body.replace("é", "&#233;")}'
            ).encode("ascii"),
        }
        for name, data in reports.items():
            with self.subTest(name):
                counts = self.parse_bytes(data)
                self.assertIsNotNone(counts)
                self.assertEqual(
                    (counts["selected"], counts["passed"], counts["failed"]), (2, 1, 1)
                )


class DecideAndSummaryTests(unittest.TestCase):
    def counts(self, **kw: int) -> dict[str, int]:
        base = dict.fromkeys(report_results.COUNTS, 0)
        base.update(kw)
        base["selected"] = sum(v for k, v in base.items() if k != "selected")
        return base

    def test_decide(self) -> None:
        d = report_results.decide
        self.assertEqual(d(self.counts(passed=2), 0), "PASS")
        self.assertEqual(d(self.counts(passed=2), 1), "FAIL")
        self.assertEqual(d(self.counts(passed=2, failed=1), 0), "FAIL")
        self.assertEqual(d(self.counts(skipped=2), 0), "INCOMPLETE")
        self.assertEqual(d(self.counts(), 0), "INCOMPLETE")
        self.assertEqual(d(None, 0), "INCOMPLETE")
        self.assertEqual(d(None, 2), "FAIL")

    def test_nonzero_exit_without_passing_tests_is_fail(self) -> None:
        d = report_results.decide
        self.assertEqual(d(self.counts(), 5), "FAIL")
        self.assertEqual(d(self.counts(skipped=2), 1), "FAIL")
        self.assertEqual(d(self.counts(xfailed=1), 1), "FAIL")
        self.assertEqual(d(self.counts(skipped=1, xfailed=1), 2), "FAIL")

    def entry(self, status: str, **kw: int) -> dict:
        return {"name": status, "status": status, "counts": self.counts(**kw)}

    def test_totals_status_and_console_line_agree_with_summary(self) -> None:
        passing = self.entry("PASS", passed=3)
        summary = report_results.build_summary("test", [passing, self.entry("PASS", passed=2)])
        self.assertEqual(summary["status"], "PASS")
        self.assertEqual(summary["counts"]["passed"], 5)
        self.assertEqual(summary["schema_version"], report_results.SCHEMA_VERSION)
        self.assertEqual(summary["coverage"], {"measured": False})
        line = report_results.console_line(summary)
        self.assertIn("test: PASS", line)
        self.assertIn("selected=5 passed=5 failed=0", line)
        self.assertIn("coverage=not-measured", line)

        failing = report_results.build_summary("test", [passing, self.entry("FAIL", failed=1)])
        self.assertEqual(failing["status"], "FAIL")
        self.assertIn("suites_not_passing=1", report_results.console_line(failing))
        self.assertIn("failed=1", report_results.console_line(failing))

    def test_not_run_or_incomplete_suites_are_never_pass(self) -> None:
        passing = self.entry("PASS", passed=1)
        self.assertEqual(
            report_results.build_summary("t", [passing], ["x"])["status"], "INCOMPLETE"
        )
        self.assertEqual(
            report_results.build_summary("t", [self.entry("INCOMPLETE", skipped=1)])["status"],
            "INCOMPLETE",
        )
        self.assertEqual(report_results.build_summary("t", [])["status"], "INCOMPLETE")


class ResetResultsDirTests(unittest.TestCase):
    def test_creates_an_absent_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "test-results" / "test"
            report_results.reset_results_dir(target, ROOT)
            self.assertTrue(target.is_dir())
            self.assertEqual(list(target.iterdir()), [])

    def test_removal_failure_reports_path_and_cause(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "results"
            target.mkdir()
            stale = target / "stale.xml"
            stale.write_text("old")
            failure = PermissionError("stale artifact is locked")

            def remove(path: Path, **kwargs: bool) -> None:
                if not kwargs.get("ignore_errors"):
                    raise failure

            with mock.patch.object(report_results.shutil, "rmtree", side_effect=remove):
                with self.assertRaisesRegex(OSError, "cannot clear results directory") as caught:
                    report_results.reset_results_dir(target, ROOT)
            self.assertIn(str(target.resolve()), str(caught.exception))
            self.assertIn("stale artifact is locked", str(caught.exception))
            self.assertIs(caught.exception.__cause__, failure)
            self.assertEqual(stale.read_text(), "old")

    def test_refuses_dangerous_paths(self) -> None:
        for bad in ("", ".", "..", "/", str(ROOT), str(ROOT.parent), str(Path.home())):
            with self.subTest(path=bad), self.assertRaises(ValueError):
                report_results.reset_results_dir(Path(bad), ROOT)

    def test_empties_a_directory_and_recreates_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "test-results" / "test"
            target.mkdir(parents=True)
            (target / "stale.xml").write_text("old")
            report_results.reset_results_dir(target, ROOT)
            self.assertTrue(target.is_dir())
            self.assertEqual(list(target.iterdir()), [])


class UnittestJunitTests(unittest.TestCase):
    def run_runner(self, source: str) -> tuple[int, dict[str, int] | None, str]:
        with tempfile.TemporaryDirectory() as tmp:
            tests = Path(tmp) / "tests"
            tests.mkdir()
            (tests / "test_sample.py").write_text(textwrap.dedent(source), encoding="utf-8")
            out = Path(tmp) / "out" / "j.xml"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/unittest_junit.py"),
                    str(out),
                    "discover",
                    "-s",
                    str(tests),
                    "-p",
                    "test_sample.py",
                ],
                capture_output=True,
                text=True,
                timeout=60,
                cwd=tmp,
            )
            return (
                proc.returncode,
                report_results.parse_junit(out),
                out.read_text(encoding="utf-8"),
            )

    def test_missing_unittest_arguments_print_usage_without_xml(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "only-junit-path.xml"
            for argv in ([], [str(out)]):
                with self.subTest(argv=argv):
                    stderr = io.StringIO()
                    with contextlib.redirect_stderr(stderr):
                        code = unittest_junit.main(argv)
                    self.assertEqual(code, 2)
                    self.assertIn(
                        "usage: unittest_junit.py JUNIT_XML [unittest arguments...]",
                        stderr.getvalue(),
                    )
                    self.assertFalse(out.exists())

    def test_junit_preserves_failure_and_skip_counts_with_control_characters(self) -> None:
        code, counts, xml = self.run_runner(
            r"""
            import unittest
            class T(unittest.TestCase):
                def test_bad(self): self.fail("café < & > " + chr(1))
                @unittest.skip("理由 " + chr(11))
                def test_skip(self): pass
            """
        )
        self.assertEqual(code, 1)
        self.assertIsNotNone(counts)
        self.assertEqual(counts["failed"], 1)
        self.assertEqual(counts["skipped"], 1)
        self.assertIn("café &lt; &amp; &gt;", xml)
        self.assertIn("理由", xml)

    def test_pass_fail_error_skip_are_counted(self) -> None:
        code, counts, _ = self.run_runner(
            """
            import unittest
            class T(unittest.TestCase):
                def test_ok(self): pass
                def test_bad(self): self.fail("x")
                def test_err(self): raise RuntimeError("y")
                @unittest.skip("s")
                def test_skip(self): pass
                @unittest.expectedFailure
                def test_xf(self): self.fail("expected")
                def test_sub(self):
                    with self.subTest(i=1):
                        self.fail("sub")
            """
        )
        self.assertEqual(code, 1)
        self.assertEqual(
            counts,
            {
                "selected": 6,
                "passed": 1,
                "failed": 2,
                "errors": 1,
                "skipped": 1,
                "xfailed": 1,
                "xpassed": 0,
            },
        )

    def test_all_passing_exits_zero(self) -> None:
        code, counts, _ = self.run_runner(
            """
            import unittest
            class T(unittest.TestCase):
                def test_ok(self): pass
            """
        )
        self.assertEqual((code, counts["passed"], counts["selected"]), (0, 1, 1))

    def test_unexpected_success_is_a_failed_junit_result(self) -> None:
        code, counts, xml = self.run_runner(
            """
            import unittest
            class T(unittest.TestCase):
                @unittest.expectedFailure
                def test_unexpected_success(self): pass
            """
        )
        failure = ET.fromstring(xml).find(".//failure")
        self.assertIsNotNone(failure)
        self.assertEqual(failure.get("message"), "unexpected success")
        self.assertEqual(code, 1)
        self.assertEqual((counts["selected"], counts["failed"]), (1, 1))


class RunnerAggregationTests(unittest.TestCase):
    """run_offline_tests.main with a faked subprocess: aggregation, status, exit code."""

    def run_main(self, fail_at: int | None) -> tuple[int, dict, str]:
        runner = load_runner()
        calls: list[list[str]] = []

        def fake_run(command, cwd):  # noqa: ANN001, ANN202
            calls.append(command)
            code = 3 if len(calls) == fail_at else 0
            for arg in command:
                path = arg.removeprefix("--junitxml=")
                if path.endswith(".xml"):
                    Path(path).parent.mkdir(parents=True, exist_ok=True)
                    bad = '<failure message="m"/>' if code else ""
                    Path(path).write_text(
                        junit(
                            f'<testcase classname="c" name="t">{bad}</testcase>'
                            '<testcase classname="c" name="u"/>'
                        ),
                        encoding="utf-8",
                    )
            return subprocess.CompletedProcess(command, code)

        out = io.StringIO()
        self.stderr = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            results = Path(tmp) / "test-results" / "test"
            with (
                mock.patch.object(runner.subprocess, "run", fake_run),
                contextlib.redirect_stdout(out),
                contextlib.redirect_stderr(self.stderr),
            ):
                code = runner.main(["--results-dir", str(results)])
            summary = json.loads((results / "summary.json").read_text(encoding="utf-8"))
            files = sorted(p.name for p in (results / "junit").iterdir())
        self.assertEqual(
            len(files), len(summary["suites"]) - sum(s["junit"] is None for s in summary["suites"])
        )
        return code, summary, out.getvalue()

    def test_all_suites_pass(self) -> None:
        code, summary, out = self.run_main(None)
        self.assertEqual(code, 0)
        self.assertEqual(summary["status"], "PASS")
        self.assertEqual(summary["not_run"], [])
        self.assertEqual(len(summary["suites"]), len(load_runner().SUITES))
        self.assertEqual(
            summary["counts"]["passed"], sum(s["counts"]["passed"] for s in summary["suites"])
        )
        self.assertEqual(
            out.splitlines()[-1].split(" -> ")[0], report_results.console_line(summary)
        )

    def test_failing_suite_is_fail_exit_one_and_stops_the_run(self) -> None:
        code, summary, out = self.run_main(2)
        self.assertEqual(code, 1)
        self.assertEqual(summary["status"], "FAIL")
        self.assertEqual([s["status"] for s in summary["suites"]], ["PASS", "FAIL"])
        self.assertEqual(len(summary["not_run"]), len(load_runner().SUITES) - 2)
        self.assertIn("FAILED (exit 3)", self.stderr.getvalue())
        self.assertIn("test: FAIL", out.splitlines()[-1])
        self.assertIn(f"not_run={len(summary['not_run'])}", out.splitlines()[-1])

    def test_interrupted_run_writes_an_incomplete_summary(self) -> None:
        runner = load_runner()

        def fake_run(command, cwd):  # noqa: ANN001, ANN202
            raise KeyboardInterrupt

        with tempfile.TemporaryDirectory() as tmp:
            results = Path(tmp) / "r"
            with (
                mock.patch.object(runner.subprocess, "run", fake_run),
                contextlib.redirect_stdout(io.StringIO()),
                self.assertRaises(KeyboardInterrupt),
            ):
                runner.main(["--results-dir", str(results)])
            summary = json.loads((results / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["status"], "INCOMPLETE")
        self.assertEqual(len(summary["not_run"]), len(runner.SUITES))

    def test_suite_names_are_unique_and_list_is_unchanged(self) -> None:
        runner = load_runner()
        names = [runner.suite_name(s) for s in runner.SUITES]
        self.assertEqual(len(names), len(set(names)))
        listed = subprocess.run(
            [sys.executable, str(ROOT / "scripts/run_offline_tests.py"), "--list"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertNotIn("junit", listed.stdout)


class SuiteEntryTests(unittest.TestCase):
    """Direct unit tests for the previously uncovered branches of report_results.suite_entry()."""

    def test_junit_none_exit_zero_is_pass(self):
        results_dir = Path("/tmp")
        entry = report_results.suite_entry("script-suite", ["cmd"], 0, None, results_dir)
        self.assertEqual(entry["status"], "PASS")
        self.assertEqual(entry["counts"]["selected"], 1)
        self.assertEqual(entry["counts"]["passed"], 1)
        self.assertIsNone(entry["junit"])

    def test_junit_none_nonzero_exit_is_fail(self):
        results_dir = Path("/tmp")
        entry = report_results.suite_entry("script-suite", ["cmd"], 1, None, results_dir)
        self.assertEqual(entry["status"], "FAIL")
        self.assertEqual(entry["counts"]["selected"], 1)
        self.assertEqual(entry["counts"]["failed"], 1)
        self.assertIsNone(entry["junit"])

    def test_missing_junit_exit_zero_is_incomplete(self):
        with tempfile.TemporaryDirectory() as tmp:
            results_dir = Path(tmp)
            missing = results_dir / "no-such.xml"
            entry = report_results.suite_entry("missing", ["cmd"], 0, missing, results_dir)
            self.assertEqual(entry["status"], "INCOMPLETE")
            self.assertEqual(sum(entry["counts"].values()), 0)
            self.assertEqual(entry["junit"], "no-such.xml")

    def test_missing_junit_nonzero_exit_is_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            results_dir = Path(tmp)
            missing = results_dir / "no-such.xml"
            entry = report_results.suite_entry("missing", ["cmd"], 1, missing, results_dir)
            self.assertEqual(entry["status"], "FAIL")
            self.assertEqual(sum(entry["counts"].values()), 0)
            self.assertEqual(entry["junit"], "no-such.xml")

    def test_empty_or_skipped_only_junit_with_nonzero_exit_is_fail(self):
        reports = {
            "empty": "",
            "skipped": '<testcase classname="a" name="s"><skipped/></testcase>',
            "xfailed": '<testcase classname="a" name="x"><skipped type="pytest.xfail"/></testcase>',
        }
        with tempfile.TemporaryDirectory() as tmp:
            results_dir = Path(tmp)
            for name, cases in reports.items():
                with self.subTest(name):
                    path = results_dir / f"{name}.xml"
                    path.write_text(junit(cases), encoding="utf-8")
                    failing = report_results.suite_entry(name, ["cmd"], 5, path, results_dir)
                    self.assertEqual(failing["status"], "FAIL")
                    self.assertEqual(failing["counts"]["passed"], 0)
                    summary = report_results.build_summary("test", [failing])
                    self.assertEqual(summary["status"], "FAIL")
                    self.assertIn("test: FAIL", report_results.console_line(summary))
                    clean = report_results.suite_entry(name, ["cmd"], 0, path, results_dir)
                    self.assertEqual(clean["status"], "INCOMPLETE")

    def test_real_junit_counts_from_parse(self):
        with tempfile.TemporaryDirectory() as tmp:
            results_dir = Path(tmp)
            junit_path = results_dir / "real.xml"
            junit_path.write_text(junit('<testcase classname="a" name="ok"/>'), encoding="utf-8")
            entry = report_results.suite_entry("real", ["cmd"], 0, junit_path, results_dir)
            self.assertEqual(entry["counts"]["passed"], 1)
            self.assertEqual(entry["command"], ["cmd"])
            self.assertEqual(entry["junit"], "real.xml")
            self.assertEqual(entry["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
