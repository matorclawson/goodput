"""Goodput command line: doctor, demo and bench."""
import argparse
import json
import platform
import re
import shutil
import subprocess
import sys

from adapters import CHALLENGERS, enroute, git_http, gitbutler, jj, oak, pijul, sapling
from queue_run import POLICIES, replay
from vcs import BACKENDS
from workload import quantile

MAX_AGENTS = 100
OVERLAP = {"even": "independent", "hot": "hot"}


class Unsupported(Exception):
    """The requested cell cannot be measured. It is unknown, not passed."""


def git_status(version_output):
    """Return (usable, note) from `git --version` output. Nothing is probed."""
    match = re.search(r"git version (\d+)\.(\d+)", version_output)
    if not match:
        return False, "version not recognised"
    version = int(match[1]), int(match[2])
    if version >= (2, 40):
        expected = "full suite expected to run"
    elif version >= (2, 28):
        expected = "demo and serial queue expected to run; packing tests need 2.40+"
    else:
        return False, f"{version[0]}.{version[1]} too old: need 2.40+"
    return True, f"{version[0]}.{version[1]} by version number: {expected}"


def doctor():
    print(f"Python {platform.python_version()} ({'ok' if sys.version_info >= (3, 10) else 'need 3.10+'})")
    git = shutil.which("git")
    usable = False
    if git:
        result = subprocess.run([git, "--version"], capture_output=True, text=True)
        if result.returncode:
            note = f"`git --version` failed with exit code {result.returncode}"
        else:
            usable, note = git_status(result.stdout)
        print(f"git        {note}")
    else:
        print("git        MISSING")
    for name, module in CHALLENGERS.items():
        found = "found" if shutil.which(module.EXECUTABLE) else "missing"
        print(f"{name:<10} {found:<8} adapter not implemented ({module.CAPABILITIES['task']}); "
              f"`{module.EXECUTABLE}`: {module.INSTALL_URL}")
    for module, variable in ((jj, "JJ_BIN"), (pijul, "PIJUL_BIN"), (sapling, "SL_BIN"),
                             (gitbutler, "BUT_BIN"),
                             (oak, "OAK_BIN")):
        found = "found" if module.executable() else "missing"
        print(f"{module.NAME:<10} {found:<8} adapter available; `{module.EXECUTABLE}` or {variable}: "
              f"{module.INSTALL_URL}")
    state = "allowed" if git_http.allowed() else "blocked"
    print(f"{git_http.NAME:<10} {state:<8} adapter available; needs Git's http transport (GIT_ALLOW_PROTOCOL)")
    try:
        state = "usable" if enroute.executable() else "unusable"
    except (OSError, subprocess.SubprocessError):
        state = "unusable"
    print(f"{enroute.NAME:<10} {state:<8} adapter available; needs {enroute.VERSION} (`{enroute.EXECUTABLE}` "
          f"or ENROUTE_BIN), Git's http transport and an open-file limit of {enroute.MIN_FILES}: "
          f"{enroute.INSTALL_URL}")
    print("A found program is matched by name only. Check that it is the tool you expect.")
    return 0 if usable else 1


def demo():
    print(f"{'two edits':<14}{'landed':<8}outcomes")
    for label, kind in (("independent", "independent"), ("linked", "linked")):
        run = replay("pooled", workers=2, rounds=1, delay=0, kind=kind)
        outcomes = ", ".join(sorted(e["status"] for e in run["events"]))
        print(f"{label:<14}{run['verified']} of 2  {outcomes}")
    print("\nThe linked edits each pass alone. One expects seconds, the other switches to "
          "milliseconds, so only one can land.")
    return 0


def bench(engine, agents, overlap, repo_size, rounds, policy, delay, retries, seed):
    if engine not in BACKENDS:
        raise Unsupported(f"{engine}: adapter not implemented ({CHALLENGERS[engine].CAPABILITIES['task']})")
    if repo_size != "tiny":
        raise Unsupported(f"repository size '{repo_size}': only tiny generated repositories exist")
    if not 1 <= agents <= MAX_AGENTS:
        raise Unsupported(f"{agents} agents: the runner supports 1 to {MAX_AGENTS}")
    run = replay("pooled", workers=agents, rounds=rounds, delay=delay, kind=OVERLAP[overlap],
                 retries=retries, policy=policy, seed=seed, engine=engine)
    events = run["events"]
    decisions = [e["end_s"] - e["submit_s"] for e in events]
    landings = [e["end_s"] - e["arrival_s"] for e in events if e["status"] == "ok"]

    def percentiles(values):
        return {"p50": quantile(values, .5), "p99": quantile(values, .99), "samples": len(values)} if values else None

    return {
        "engine": engine, "version": run["version"], "host": run["host"], "limits": run["limits"], "venue_class": run["venue_class"],
        "agents": agents, "overlap": overlap, "repo_size": repo_size, "rounds": rounds,
        "policy": policy, "check_delay_s": delay, "retries": retries, "seed": seed,
        "goodput_tasks_per_s": run["active_tasks_s"],
        "throughput_attempts_per_s": len(events) / run["active_s"],
        "latency_to_decision_s": percentiles(decisions),
        "latency_to_land_s": percentiles(landings),
        "contention": {"text_rejects": run["text_rejects"], "stale_rejections": run["stale_rejections"],
                       "attempts_per_task": run["attempts_per_task"]},
        "correctness": {"valid": run["valid"], "offered": agents * rounds, "verified": run["verified"]},
        "workspace_cost": {"setup_s": run["setup_s"],
                           "disk_bytes_per_agent": sum(run["setup_delta_bytes"].values()) / agents,
                           "ram_bytes_per_agent": None},
        # The full ledger and timings, so every summary figure above can be checked.
        "replay": run,
    }


def table(r):
    def latency(x):
        return "no samples" if x is None else f"p50 {x['p50']:.3f} s, p99 {x['p99']:.3f} s (n={x['samples']})"
    c, k, w = r["contention"], r["correctness"], r["workspace_cost"]
    rows = [
        ("Goodput", f"{r['goodput_tasks_per_s']:.2f} verified tasks/s (setup excluded)"),
        ("Throughput", f"{r['throughput_attempts_per_s']:.2f} attempts/s"),
        ("Latency to decision", latency(r["latency_to_decision_s"])),
        ("Latency to land", latency(r["latency_to_land_s"])),
        ("Contention", f"{c['text_rejects']} text rejects, {c['stale_rejections']} stale, "
                       f"{c['attempts_per_task']:.2f} attempts per task"),
        ("Correctness", f"{k['verified']} of {k['offered']} verified on final main"),
        ("Workspace cost", f"{w['setup_s']:.2f} s setup, {w['disk_bytes_per_agent'] / 1024:.0f} KiB disk "
                           "per agent, RAM not measured"),
    ]
    print(f"{r['engine']}, {r['agents']} agents x {r['rounds']} rounds, {r['overlap']} overlap, "
          f"{r['policy']}, {r['check_delay_s']} s check delay, seed {r['seed']}")
    for name, value in rows:
        print(f"  {name:<20}{value}")
    for limit in r["limits"]:
        print(f"  WARNING, weaker guarantee than Git: {limit}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="goodput.py", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="check which tools are installed")
    commands.add_parser("demo", help="show a conflict Git does not catch")
    b = commands.add_parser("bench", help="run one cell of the matrix with scripted agents")
    b.add_argument("--engine", choices=[*BACKENDS, *CHALLENGERS], default="git")
    b.add_argument("--agents", type=int, default=10)
    b.add_argument("--overlap", choices=OVERLAP, default="even")
    b.add_argument("--repo-size", choices=["tiny", "small", "large"], default="tiny")
    b.add_argument("--rounds", type=int, default=2)
    b.add_argument("--policy", choices=POLICIES, default="serial_queue")
    b.add_argument("--delay", type=float, default=.05)
    b.add_argument("--retries", type=int, default=6)
    b.add_argument("--seed", type=int, default=1)
    b.add_argument("--json", action="store_true", help="print the summary with the full replay record")
    args = vars(parser.parse_args(argv))
    command = args.pop("command")
    if command == "doctor":
        return doctor()
    if command == "demo":
        return demo()
    as_json = args.pop("json")
    try:
        result = bench(**args)
    except (Unsupported, ValueError, NotImplementedError) as exc:
        print(f"not measured: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result)) if as_json else table(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
