"""Loopback smart-HTTP control for the local_forge class: `git http-backend` and no forge.

Workspaces, commits and reassembly are the Git backend's. Canonical `main` lives in a bare
repository behind HTTP on 127.0.0.1. `publish` pushes the candidate, then advances `main`
with a lease, so the server changes it only if it still holds the expected commit. What this
adds to `git` is the cost of transport, which a forge's own features would come on top of.
"""
import os
import secrets
import shutil
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from time import perf_counter as clock

from adapters.gitbase import ENV, GitBackend, git

NAME = "git-http"
# Far above anything the generated fixtures send.
MAX_BODY = 64 * 2 ** 20


def allowed():
    """A caller that restricts Git transports without http keeps that restriction."""
    protocols = os.environ.get("GIT_ALLOW_PROTOCOL")
    return protocols is None or "http" in protocols.split(":")


def executable():
    return shutil.which("git") if allowed() else None


def serve(projects):
    """Serve the repositories under `projects` on loopback, for a trusted host.

    The random path keeps out accidental requests. It is not a security boundary: it shows
    in Git's command line, so other processes on this host can learn it and push.
    """
    token = secrets.token_hex(16)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def body(self):
            """None if the request is larger than MAX_BODY."""
            if self.headers.get("Transfer-Encoding", "").lower() != "chunked":
                size = int(self.headers.get("Content-Length") or 0)
                return self.rfile.read(size) if 0 <= size <= MAX_BODY else None
            data = b""
            while size := int(self.rfile.readline().split(b";")[0], 16):
                if size < 0 or len(data) + size > MAX_BODY:
                    return None
                data += self.rfile.read(size)
                self.rfile.readline()
            self.rfile.readline()
            return data

        def do_GET(self):
            path, _, query = self.path.partition("?")
            if not path.startswith(f"/{token}/") or ".." in path:
                return self.send_error(404)
            body = self.body()
            if body is None:
                return self.send_error(413)
            env = dict(ENV, GIT_PROJECT_ROOT=str(projects), GIT_HTTP_EXPORT_ALL="1",
                       PATH_INFO=path[len(token) + 1:], QUERY_STRING=query,
                       REQUEST_METHOD=self.command, CONTENT_LENGTH=str(len(body)),
                       CONTENT_TYPE=self.headers.get("Content-Type", ""),
                       HTTP_CONTENT_ENCODING=self.headers.get("Content-Encoding", ""),
                       GIT_PROTOCOL=self.headers.get("Git-Protocol", ""),
                       REMOTE_ADDR="127.0.0.1")
            done = subprocess.run(["git", "http-backend"], input=body, env=env,
                                  capture_output=True, timeout=90)
            head, found, payload = done.stdout.partition(b"\r\n\r\n")
            if done.returncode or not found:
                return self.send_error(500)
            fields = dict(line.split(": ", 1) for line in head.decode().split("\r\n"))
            self.send_response(int(fields.pop("Status", "200").split()[0]))
            for name, value in fields.items():
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        do_POST = do_GET

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, args=(.05,), daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/{token}"


class GitHttpBackend(GitBackend):
    name = NAME
    venue_class = "local_forge"

    def __init__(self, root, mode):
        if not allowed():
            raise NotImplementedError("git-http needs http, which GIT_ALLOW_PROTOCOL does not allow")
        if mode in ("clone", "reflink"):
            raise NotImplementedError(f"git-http adapter has no {mode} mode; workspaces are local worktrees")
        super().__init__(root, mode)
        self.version += " (git http-backend over loopback)"
        self.server = None
        self.costs = dict(ref_read=0., push=0., ref_advance=0.)
        self.lock = threading.Lock()

    def init_repo(self):
        super().init_repo()
        self.url = self.start_server()

    def start_server(self):
        """Start the server for an empty repository and return its URL."""
        # queue_run.storage counts what is under store/ as metadata.
        projects = self.root / "store" / "server"
        git(self.root, "init", "-q", "--bare", "-b", "main", str(projects / "repo.git"))
        git(projects / "repo.git", "config", "http.receivepack", "true")
        self.server, base = serve(projects)
        return base + "/repo.git"

    def close(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None

    def transport_costs(self):
        with self.lock:
            return dict(self.costs)

    def remote(self, cost, *args, check=True):
        """One Git command against the server, its time added to `cost`."""
        start = clock()
        try:
            # A proxy configured for the user must not sit between us and loopback.
            return git(self.main, "-c", "http.proxy=", *args, check=check)
        finally:
            with self.lock:
                self.costs[cost] += clock() - start

    def server_main(self):
        return self.remote("ref_read", "ls-remote", self.url, "refs/heads/main").stdout.split()[0]

    def snapshot(self):
        base = super().snapshot()
        self.remote("push", "push", "-q", self.url, f"{base}:refs/heads/main")
        return base

    def publish(self, ws, revision, expected, tree):
        facts = git(self.main, "show", "-s", "--format=%P %T", revision).stdout.split()
        if facts != [expected, tree]:
            raise RuntimeError("wrong parent or unverified tree")
        self.remote("push", "push", "-q", "-f", self.url, f"{revision}:refs/goodput/{revision}")
        for _ in range(50):
            p = self.remote("ref_advance", "push", "--porcelain",
                            f"--force-with-lease=refs/heads/main:{expected}",
                            self.url, f"{revision}:refs/heads/main", check=False)
            if not p.returncode:
                # "=" means main already held this revision: somebody else published it.
                return not any(line.startswith("=") for line in p.stdout.splitlines())
            if self.server_main() != expected:
                return False
            # A rival holds the ref lock but has not moved main yet.
            if "lock" not in p.stdout + p.stderr:
                break
        raise RuntimeError(f"push: {p.stderr} {p.stdout}")

    def audit(self, head, tree):
        remote = self.server_main()
        self.refresh(self.main, head)
        if remote != head or self.tree(self.main) != tree:
            raise RuntimeError("unverified canonical main")
