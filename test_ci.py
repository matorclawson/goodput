"""Check that optional adapter tests are represented in hosted CI."""
from pathlib import Path
import unittest

ROOT = Path(__file__).parent


class AdapterScripts(unittest.TestCase):
    def test_every_optional_backend_has_a_ci_script(self):
        backends = {path.stem for path in (ROOT / "adapters").glob("*.py")}
        tested = {path.stem[len("test_"):] for path in ROOT.glob("test_*.py")} & backends
        scripts = {path.stem for path in (ROOT / "ci" / "adapters").glob("*.sh")}
        # The main test job installs jj and runs the entire suite, including test_jj.
        self.assertEqual(tested - scripts - {"jj"}, set())


if __name__ == "__main__":
    unittest.main()
