import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import matched
from adapters import jj


class Matched(unittest.TestCase):
    def test_runs_are_paired_and_the_order_is_counterbalanced(self):
        runs = list(matched.cells())
        pairs = [runs[i:i + 2] for i in range(0, len(runs), 2)]
        first = {}
        for a, b in pairs:
            self.assertEqual({a["engine"], b["engine"]}, {"git", "jj"})
            self.assertEqual({**a, "engine": None}, {**b, "engine": None})
            key = a["seed"], a["engine"]
            first[key] = first.get(key, 0) + 1
        self.assertEqual(sorted(first), [(1, "git"), (2, "jj"), (3, "git"), (4, "jj")])

    def test_a_file_holds_one_kind_of_edit(self):
        hot = list(matched.cells("jj", "hot"))
        self.assertEqual({r["kind"] for r in hot}, {"hot"})
        row = dict(hot[0], valid=True, verified=20, active_tasks_s=1, inclusive_tasks_s=1, setup_s=1)
        self.assertIn("seed=1: jj missing", matched.summary([row]))
        with self.assertRaisesRegex(ValueError, "one known kind"):
            matched.summary([row, dict(row, engine="jj", kind="independent")])

    def test_records_keep_operations_and_failures(self):
        small = dict(next(matched.cells()), workers=2, delay=0)
        engines = ["git", "jj"] if jj.executable() else ["git"]
        trials = [dict(small, engine=e) for e in engines] + [dict(small, mode="nonsense")]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.jsonl"
            # No repository needed: a source archive can run the tests.
            with contextlib.redirect_stdout(io.StringIO()), \
                    mock.patch("matched.provenance", return_value={"source": "test"}):
                matched.run(path, trials)
            rows = [json.loads(line) for line in path.read_text().splitlines()]
        for row in rows[:-1]:
            self.assertTrue(row["valid"], row.get("error"))
            self.assertEqual(row["operations"]["create_workspace"]["calls"], 2)
            self.assertEqual(row["operations"]["audit"]["calls"], 1)
            # audit refreshes internally; only the runner's own refreshes count.
            self.assertEqual(row["operations"]["refresh"]["calls"], len(row["events"]))
        self.assertFalse(rows[-1]["valid"])
        self.assertIn("error", rows[-1])

    def test_each_file_pairs_git_with_one_other_backend(self):
        runs = list(matched.cells("oak"))
        self.assertEqual({r["engine"] for r in runs}, {"git", "oak"})
        self.assertEqual(len(runs), len(list(matched.cells())))
        oak = [dict(r, against="oak", valid=r["policy"] == "serial_queue", unsupported=r["policy"] != "serial_queue",
                    verified=20, active_tasks_s=1, inclusive_tasks_s=1, setup_s=1,
                    limits=["lock only"] if r["engine"] == "oak" else []) for r in runs]
        for r in oak:
            if r["engine"] == "git":
                r.update(valid=True, unsupported=False)
        text = matched.summary(oak)
        self.assertIn("10 pooled serial_queue oak 4/4", text)
        self.assertIn("10 pooled batched_queue git 0/4 -", text)
        self.assertIn("oak unsupported", text)
        self.assertIn("oak: lock only", text)
        self.assertIn("oak publish: oak merge under a lock", text)
        self.assertNotIn("jj publish", text)
        with self.assertRaisesRegex(ValueError, "one backend"):
            matched.summary([oak[0], dict(oak[1], against="jj")])
        with self.assertRaisesRegex(ValueError, "not in the plan"):
            matched.summary([{k: v for k, v in row.items() if k != "against"} for row in oak[:2]])
        both = [r for r in oak if r["engine"] == "oak"][:2]
        with self.assertRaisesRegex(ValueError, "different oak versions"):
            matched.summary([dict(both[0], version="1"), dict(both[1], version="2")])

    def test_an_interrupted_file_keeps_its_comparison(self):
        first = next(matched.cells("oak"))
        self.assertEqual(first["engine"], "git")
        row = dict(first, against="oak", valid=True, verified=20, active_tasks_s=1,
                   inclusive_tasks_s=1, setup_s=1)
        text = matched.summary([row])
        self.assertIn("seed=1: oak missing", text)
        self.assertNotIn(" jj 0/4", text)
        self.assertNotIn("jj publish", text)
        with self.assertRaises(ValueError):
            matched.summary([])

    def test_only_a_missing_field_means_the_old_jj_format(self):
        old = self.rows(git1=2, jj1=1)
        self.assertIn("jj publish", matched.summary(old, self.plan()))
        self.assertIn("jj publish", matched.summary(old[:1]))
        for value in ("", None, "git", "unknown"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "unknown comparison"):
                matched.summary([dict(old[0], against=value)])
        with self.assertRaisesRegex(ValueError, "only some name it"):
            matched.summary([old[0], dict(old[1], against="jj")])

    def test_every_backend_has_a_stated_mapping(self):
        self.assertEqual(set(matched.MAPPING), set(matched.vcs.BACKENDS))

    def test_a_backend_without_batches_is_unsupported_before_any_work(self):
        # One worker could only ever form single-change groups.
        options = dict(next(matched.cells("oak")), engine="oak", policy="batched_queue", workers=1)
        record = matched.trial(options)
        self.assertEqual((record["valid"], record["unsupported"], record["operations"]),
                         (False, True, {}))

    def plan(self):
        """One cell, three seeds."""
        return [c for c in matched.cells()
                if (c["workers"], c["mode"], c["policy"]) == (10, "pooled", "serial_queue")
                and c["seed"] <= 3]

    def rows(self, **rates):
        """Planned rows with a result; rates are keyed like git1 or jj2."""
        out = []
        for c in self.plan():
            rate = rates.get(f"{c['engine']}{c['seed']}")
            if rate is not None:
                out.append(dict(c, valid=rate > 0, verified=20, active_tasks_s=rate,
                                inclusive_tasks_s=rate, setup_s=1, source="x"))
        return out

    def test_a_failed_or_absent_partner_removes_the_pair_from_both_engines(self):
        text = matched.summary(self.rows(git1=2, jj1=1, git2=100, jj2=0, git3=100), self.plan())
        self.assertIn("10 pooled serial_queue git 1/3 20.000 2.000", text)
        self.assertIn("10 pooled serial_queue jj 1/3 20.000 1.000", text)
        self.assertIn("seed=2: jj invalid", text)
        self.assertIn("seed=3: jj missing", text)

    def test_absent_seeds_and_cells_are_counted_against_the_full_plan(self):
        text = matched.summary(self.rows(git1=2, jj1=1))
        self.assertIn("10 pooled serial_queue git 1/4", text)
        self.assertIn("20 cold batched_queue jj 0/4 -", text)
        self.assertIn("20 cold batched_queue seed=4: git missing, jj missing", text)

    def test_rows_that_are_not_comparable_are_refused(self):
        good = self.rows(git1=2, jj1=1)
        for change in (dict(delay=5), dict(rounds=3), dict(kind="hot"), dict(batch=8),
                       dict(retries=0), dict(verify_slots=1), dict(seed=9), dict(source="y"),
                       dict(jj_version="other"), dict(cpus=1)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                matched.summary([good[0], dict(good[1], **change)], self.plan())
        with self.assertRaises(ValueError):
            matched.summary([good[0], good[0]], self.plan())

    def test_uncommitted_code_is_refused(self):
        with mock.patch("matched.output", return_value="?? stray.py"):
            with self.assertRaises(SystemExit):
                matched.provenance()


if __name__ == "__main__":
    unittest.main()
