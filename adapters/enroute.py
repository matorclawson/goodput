"""Enroute backend (local_forge): Git's workspaces, with `main` on a local `enroute dev` node.

Publication is `git-http`'s: push the candidate, then advance `main` with a lease, which the
server refuses if `main` moved. Only the server differs. It runs without hooks, so every
process on this host may push: a trusted host, as for `git-http`.

Set ENROUTE_BIN to use a binary that is not on PATH.
"""
import os
import resource
import shutil
import socket
import subprocess
import weakref

from adapters import git_http

NAME = "enroute"
EXECUTABLE = "enroute"
INSTALL_URL = "https://github.com/enroute-sh/enroute/releases"
VERSION = "enroute 0.4.2"
# `enroute dev` reserves 256 descriptors and needs 64 more. macOS shells often allow only 256.
MIN_FILES = 320


def environment(home):
    """Nothing from the caller but PATH: no ENROUTE_* settings, proxies or cloud credentials."""
    return dict(HOME=str(home), PATH=os.environ.get("PATH", os.defpath), LC_ALL="C")


def enough_files():
    soft = resource.getrlimit(resource.RLIMIT_NOFILE)[0]
    return soft == resource.RLIM_INFINITY or soft >= MIN_FILES


def executable():
    found = shutil.which(os.environ.get("ENROUTE_BIN") or EXECUTABLE)
    if not found or not git_http.allowed() or not enough_files():
        return None
    # The node later runs with another working directory. Join without normalising: collapsing
    # `..` as text would change where a path through a symlink leads.
    found = os.path.join(os.getcwd(), found)
    try:
        probe = subprocess.run([found, "--version"], env=environment(os.devnull),
                               capture_output=True, text=True, timeout=90)
    except (OSError, subprocess.TimeoutExpired):  # it cannot be launched, or it hangs
        return None
    return found if not probe.returncode and probe.stdout.strip() == VERSION else None


def free_ports():
    """The first of three consecutive free loopback ports: Git, API and internal."""
    for _ in range(50):
        with socket.socket() as first, socket.socket() as second, socket.socket() as third:
            first.bind(("127.0.0.1", 0))
            port = first.getsockname()[1]
            try:
                second.bind(("127.0.0.1", port + 1))
                third.bind(("127.0.0.1", port + 2))
            except (OSError, OverflowError):
                continue
            return port
    raise RuntimeError("no three consecutive free ports")


def _stop(process):
    process.kill()
    process.wait()


class EnrouteBackend(git_http.GitHttpBackend):
    name = NAME
    venue_class = "local_forge"

    def __init__(self, root, mode):
        if not enough_files():
            raise NotImplementedError(f"enroute needs an open-file limit of at least {MIN_FILES}: "
                                      "run `ulimit -n 1024` first")
        self.exe = executable()
        if not self.exe:
            raise NotImplementedError(f"needs the tested {VERSION} and Git's http transport: {INSTALL_URL}")
        if mode in ("clone", "reflink"):
            raise NotImplementedError(f"enroute adapter has no {mode} mode; workspaces are local worktrees")
        super().__init__(root, mode)
        self.version = f"{self.version.split(' (')[0]}, {VERSION} (`enroute dev` over loopback)"
        self._stop_server = None

    def start_server(self):
        # queue_run.storage counts what is under store/ as metadata.
        store = self.root / "store"
        store.mkdir(exist_ok=True)
        log = store / "enroute.log"
        for _ in range(3):  # another process can take a port between the probe and the bind
            port = free_ports()
            with log.open("w") as out:
                process = subprocess.Popen(
                    [self.exe, "dev", "--port-base", str(port), "--dir", str(store / "server")],
                    cwd=self.root, env=environment(self.root), stdout=out, stderr=out)
            self._stop_server = weakref.finalize(self, _stop, process)  # backstop for close()
            if self._ready(process, log):
                return f"http://127.0.0.1:{port}/repo.git"  # the first push creates it
            self.close()
        raise RuntimeError("enroute dev did not start: " + log.read_text())

    @staticmethod
    def _ready(process, log):
        """Our node says it is running. A port that answers could be somebody else's."""
        for _ in range(200):
            if "enroute dev is running" in log.read_text():
                return True
            try:
                process.wait(.05)
                return False
            except subprocess.TimeoutExpired:
                pass
        return False

    def close(self):
        """Stop the node. Safe to call more than once."""
        if self._stop_server:
            self._stop_server()
