import contextlib
import io
import json
import runpy
import subprocess
import unittest
from pathlib import Path
from unittest import mock

import goodput

CASE = Path(__file__).parent / "cases" / "001-timeout-unit-mismatch" / "run.py"


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = goodput.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class CommandLine(unittest.TestCase):
    def test_bench_reports_every_dimension(self):
        code, out, _ = run("bench", "--agents", "2", "--rounds", "1")
        self.assertEqual(code, 0)
        for name in ("Goodput", "Throughput", "Latency to decision", "Contention",
                     "Correctness", "Workspace cost"):
            self.assertIn(name, out)

    def test_json_keeps_the_record_behind_the_summary(self):
        code, out, _ = run("bench", "--agents", "2", "--rounds", "1", "--json")
        self.assertEqual(code, 0)
        summary = json.loads(out)
        record = summary["replay"]
        for key in ("events", "checks", "assemblies", "active_s", "setup_s", "setup_delta_bytes"):
            self.assertIn(key, record)
        self.assertEqual(summary["throughput_attempts_per_s"], len(record["events"]) / record["active_s"])
        self.assertEqual(summary["goodput_tasks_per_s"], record["verified"] / record["active_s"])

    def test_doctor_reports_what_each_git_version_should_run(self):
        for output, usable, expected in (
                ("git version 2.55.0", True, "full suite expected"),
                ("git version 2.40.0", True, "full suite expected"),
                ("git version 2.39.5 (Apple Git-154)", True, "serial queue expected"),
                ("git version 2.27.0", False, "too old"),
                ("unexpected 9.9", False, "not recognised")):
            with self.subTest(output=output):
                ok, note = goodput.git_status(output)
                self.assertEqual(ok, usable)
                self.assertIn(expected, note)

    def test_doctor_fails_when_git_is_not_usable(self):
        for returncode, stdout in ((1, "git version 2.55.0"), (0, "git version 2.27.0"), (0, "")):
            result = subprocess.CompletedProcess([], returncode, stdout, "")
            with self.subTest(returncode=returncode, stdout=stdout), \
                    mock.patch("goodput.shutil.which", return_value="git"), \
                    mock.patch("goodput.subprocess.run", return_value=result):
                self.assertEqual(run("doctor")[0], 1)

    def test_doctor_says_when_the_forge_backends_cannot_run(self):
        for protocols, state in (("file", "blocked"), ("file:http", "allowed")):
            with self.subTest(protocols=protocols), \
                    mock.patch.dict("os.environ", GIT_ALLOW_PROTOCOL=protocols):
                lines = {line.split()[0]: line.split()[1] for line in run("doctor")[1].splitlines()}
                self.assertEqual(lines["git-http"], state)
                self.assertIn(lines["enroute"], ("usable", "unusable"))
                if protocols == "file":
                    self.assertEqual(lines["enroute"], "unusable")

    def test_unsupported_cells_are_not_measured(self):
        for argv in (["--repo-size", "large"], ["--agents", "1000"]):
            with self.subTest(argv=argv):
                code, out, err = run("bench", *argv)
                self.assertEqual((code, out), (2, ""))
                self.assertIn("not measured", err)

    def test_demo_lands_one_of_the_linked_edits(self):
        code, out, _ = run("demo")
        self.assertEqual(code, 0)
        self.assertIn("linked        1 of 2", out)


class Case001(unittest.TestCase):
    def test_edits_pass_alone_and_fail_together(self):
        self.assertEqual(runpy.run_path(str(CASE))["states"](),
                         {"base": True, "A only": True, "B only": True,
                          "A then B": False, "B then A": False})


if __name__ == "__main__":
    unittest.main()
