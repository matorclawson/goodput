"""Adapter boundary. Work only in disposable repositories owned by the runner."""
from contextlib import contextmanager
from pathlib import Path
from typing import Protocol

from adapters import CHALLENGERS
from adapters.enroute import EnrouteBackend
from adapters.git_http import GitHttpBackend
from adapters.gitbase import ENV, GitBackend, git, provision
from adapters.gitbutler import GitButlerBackend
from adapters.jj import JujutsuBackend
from adapters.oak import OakBackend
from adapters.pijul import PijulBackend
from adapters.sapling import SaplingBackend


class VCSBackend(Protocol):
    name: str
    main: Path
    version: str
    base: str

    def init_repo(self) -> None: ...
    def snapshot(self) -> str: ...
    def create_workspace(self, wid: int) -> Path: ...
    def refresh(self, ws: Path, rev: str) -> None: ...
    def commit(self, ws: Path, message: str) -> str: ...
    def assemble(self, parent: str, changes: list) -> bool: ...
    def tree(self, ws: Path) -> str: ...
    def publish(self, ws: Path, revision: str, expected: str, tree: str) -> bool: ...
    def audit(self, head: str, tree: str) -> None: ...


# Where a backend's work happens. Results from different classes are never ranked together.
VENUE_CLASSES = ("local_vcs",     # a version-control tool on local disk
                 "local_forge",   # a self-hosted server on the same host, over loopback
                 "remote_forge")  # a hosted service across a network
# Missing access or credentials is not a venue: such a backend reports unsupported.


class ForgeBackend(VCSBackend, Protocol):
    """A backend that publishes through a server, so transport is part of the cost."""
    venue_class: str

    def transport_costs(self) -> dict:
        """Wall seconds spent so far in commands to the server: ref_read, push, ref_advance."""
        ...


BACKENDS = {"git": GitBackend, "git-http": GitHttpBackend, "jj": JujutsuBackend, "pijul": PijulBackend,
            "sapling": SaplingBackend, "gitbutler": GitButlerBackend, "oak": OakBackend,
            "enroute": EnrouteBackend}


def limits(name):
    """A backend's weaker guarantees, available even when it could not be started."""
    return list(getattr(BACKENDS.get(name), "limits", ()))


@contextmanager
def opened(name, root, mode, make=None):
    """A backend that is closed before its root is removed, on success or failure.

    A backend that starts processes defines close(); the others need nothing.
    """
    v = (make or backend)(name, root, mode)
    try:
        yield v
    finally:
        getattr(v, "close", lambda: None)()


def venue_class(name):
    """None for a name that is not registered. Backends declare it; there is no default."""
    return BACKENDS[name].venue_class if name in BACKENDS else None


def one_venue(rows):
    """Call before comparing or aggregating records. Refuse unknown or mixed venue classes.

    A row without venue_class was recorded before the field existed and takes its backend's
    class. A row naming neither was recorded when Git was the only backend.
    """
    found = set()
    for r in rows:
        stated = r.get("venue_class")
        name = r.get("engine") or r.get("backend") or ("git" if stated is None else None)
        registered = venue_class(name)
        if registered not in VENUE_CLASSES or stated not in (None, registered):
            raise ValueError(f"unknown venue class for backend {name!r}: {stated!r}")
        found.add(registered)
    if len(found) > 1:
        raise ValueError(f"rows from different venue classes: {sorted(found)}")


def backend(name, root, mode) -> VCSBackend:
    if name in CHALLENGERS:
        module = CHALLENGERS[name]
        raise NotImplementedError(f"{name} adapter is not implemented yet (task {module.CAPABILITIES['task']})")
    return BACKENDS[name](root,mode)
