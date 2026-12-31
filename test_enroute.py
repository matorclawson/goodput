import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit

from adapters import enroute
from queue_run import replay, storage
from vcs import backend, git, opened


class EnrouteFileLimit(unittest.TestCase):
    def test_a_low_open_file_limit_is_unsupported(self):
        with mock.patch("resource.getrlimit", return_value=(enroute.MIN_FILES - 1, 4096)):
            self.assertIsNone(enroute.executable())
            with tempfile.TemporaryDirectory() as tmp:
                with self.assertRaisesRegex(NotImplementedError, "ulimit -n"):
                    backend("enroute", Path(tmp), "pooled")

    def test_a_failed_version_probe_is_unusable(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(enroute, "enough_files", return_value=True), \
                mock.patch.object(enroute.git_http, "allowed", return_value=True):
            exe = Path(tmp) / "enroute"
            exe.touch(0o755)
            with mock.patch.dict(os.environ, ENROUTE_BIN=str(exe)):
                for name, script in (("cannot be launched", "#!/nonexistent\n"),
                                     ("exits with an error", f"#!/bin/sh\necho '{enroute.VERSION}'\nexit 1\n")):
                    with self.subTest(name):
                        exe.write_text(script)
                        self.assertIsNone(enroute.executable())
                with mock.patch("subprocess.run", side_effect=subprocess.TimeoutExpired("enroute", 90)):
                    self.assertIsNone(enroute.executable())


@unittest.skipUnless(enroute.executable(), f"needs {enroute.VERSION}, Git's http transport and `ulimit -n` {enroute.MIN_FILES}+")
class EnrouteForge(unittest.TestCase):
    def test_server_refuses_a_stale_lease(self):
        with tempfile.TemporaryDirectory() as tmp, opened("enroute", Path(tmp), "pooled") as v:
            v.init_repo()
            self.assertEqual(urlsplit(v.url).hostname, "127.0.0.1")
            (v.main / "file").write_text("base\n")
            base = v.snapshot()
            made = []
            for wid in range(2):
                ws = v.create_workspace(wid)
                (ws / "file").write_text(f"{wid}\n")
                made.append((ws, v.commit(ws, "change")))
            first, second = [(ws, rev, base, git(ws, "rev-parse", "HEAD^{tree}").stdout.strip())
                             for ws, rev in made]
            self.assertTrue(v.publish(*first))
            self.assertFalse(v.publish(*second))
            v.audit(first[1], first[3])

    def test_server_and_log_are_counted_as_metadata(self):
        with tempfile.TemporaryDirectory() as tmp, opened("enroute", Path(tmp), "pooled") as v:
            v.init_repo()
            (v.main / "file").write_bytes(b"x" * 4096)
            before = storage(Path(tmp))
            v.snapshot()  # pushes to the server
            self.assertGreater(storage(Path(tmp))["metadata"], before["metadata"])
            self.assertEqual(storage(Path(tmp))["files"], before["files"])

    def test_replay_reports_transport_costs(self):
        record = replay("pooled", 2, 1, 0, engine="enroute")
        self.assertEqual(record["venue_class"], "local_forge")
        self.assertEqual(sorted(record["transport_s"]), ["push", "ref_advance", "ref_read"])
        self.assertTrue(all(seconds > 0 for seconds in record["transport_s"].values()))

    def test_close_stops_the_node(self):
        with tempfile.TemporaryDirectory() as tmp, opened("enroute", Path(tmp), "pooled") as v:
            v.init_repo()
            v.close()
            v.close()
            self.assertTrue(git(v.main, "ls-remote", v.url, check=False).returncode)

    def test_a_node_that_does_not_start_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp, opened("enroute", Path(tmp), "pooled") as v:
            with mock.patch.object(enroute.EnrouteBackend, "_ready", return_value=False):
                with self.assertRaisesRegex(RuntimeError, "did not start"):
                    v.init_repo()


if __name__ == "__main__":
    unittest.main()
