"""List CI adapter scripts as a GitHub Actions matrix."""
import json
from pathlib import Path
import re

scripts = sorted(Path(__file__).with_name("adapters").glob("*.sh"))
names = [script.stem for script in scripts]
if not names or any(not re.fullmatch(r"[a-z][a-z0-9_-]*", name) for name in names):
    raise SystemExit("adapter scripts must have safe, nonempty names")
print("names=" + json.dumps(names, separators=(",", ":")))
