# Implementing a challenger

One registration in vcs.py selects a backend for bench.py, setup_probe.py and queue_run.py. Git, [Jujutsu](adapters/jj.py), [Pijul](adapters/pijul.py), [Sapling](adapters/sapling.py), [GitButler](adapters/gitbutler.py) and [Oak](adapters/oak.py) are registered. Pijul's publication guarantee is weaker than the contract asks ([mapping](#pijul-mapping)), and GitButler publishes to a ref that is not one of its branches ([mapping](docs/gitbutler/MAPPING.md)). Oak's publication is also lock-based and takes one change at a time ([mapping](docs/oak/MAPPING.md)). A backend that cannot combine proposals sets `max_group` and raises NotImplementedError for a larger group. Task C adds a class implementing VCSBackend, registers it in BACKENDS and selects it with --engine. No separate queue or scoring implementation.

## Contract

- The factory receives an empty disposable root and a mode. Return an explicit unsupported outcome for capabilities the backend cannot model. Never silently substitute a different backend.
- A backend that starts a process defines close(). The runners call it through `vcs.opened`, before the root is removed.
- init_repo creates the canonical checkout at main. The fixture writes ordinary files there. snapshot commits them and returns an immutable revision. Expose the backend version, workspace mode, storage implementation and export boundary.
- create_workspace(wid) returns an isolated slot starting at base. refresh(ws, rev) discards prior scratch state and resets that slot to the exact revision. Concurrent slots must not mutate one another.
- commit(ws, message) records the candidate and returns its immutable revision. tree(ws) returns its immutable content identity or raises on a dirty or unresolved state. Verification reads that exact checkout.
- assemble(parent, changes) reconstructs a candidate at the integration checkout, applying each proposal in order. Return false for a text conflict, raise for transport or storage errors. A failed group can be bisected. Always start from the supplied parent, including after a failed batch.
- publish(ws, revision, expected, tree) checks the tested tree and parent. Atomically advance canonical main only if its current value equals expected. Return false for a stale parent and raise on other failures. Never credit a private head or a deferred conflict. Include required export work in the publication cost.
- audit(head, tree) checks the canonical target and makes its exact contents available at main for final verification. The shared runner owns task truth, retry limits and timing.

## Venue classes

Every backend class declares `venue_class`, where its work happens; there is no default. `matched.py summary`, `compare.py --summary` and `report.py` call `one_venue` (in [vcs.py](vcs.py)), which refuses unknown, mislabelled or mixed classes, so network latency never enters a comparison of local tools. Any new comparison or aggregation must call it too.

| `venue_class` | Meaning | Members |
| --- | --- | --- |
| `local_vcs` | A version-control tool on local disk | `git`, `jj`, `pijul`, `sapling`, `gitbutler` |
| `local_forge` | A self-hosted server on the same host, over loopback | [`git-http`](adapters/git_http.py), [`oak`](adapters/oak.py), [`enroute`](adapters/enroute.py) |
| `remote_forge` | A hosted service across a network | none yet |

Access is separate from venue. A closed system, or one whose server or credentials are missing, reports unsupported; it must not fall back to local Git.

A forge adapter also implements `transport_costs()` (`ForgeBackend` in [vcs.py](vcs.py)), returning wall time of the commands that read the ref (`ref_read`), send objects (`push`) and move `main` (`ref_advance`); records carry them as `transport_s`. Each includes starting any client process, the server's work and any retries, so none is a network round-trip time. They are summed over concurrent workers and include setup and audit.

`git-http` is the control for `local_forge`: Git's workspaces, with `main` in a bare repository behind `git http-backend` on 127.0.0.1. It pushes the candidate, then advances `main` with `--force-with-lease`, so the server compares and swaps. It has no `clone` or `reflink` mode, and its server starts one `git http-backend` process per request. It assumes a trusted host: the server is not a security boundary. Where `GIT_ALLOW_PROTOCOL` is set without `http`, it reports unsupported. Set it before starting Python: Git subprocesses take their environment at import.

`enroute` is `git-http` with a local [`enroute dev`](https://github.com/enroute-sh/enroute) node as the server: the same push and leased advance, tested with Enroute 0.4.2 (`ENROUTE_BIN`, if it is not on PATH). It needs an open-file limit of at least 320 (`ulimit -n 1024`; macOS shells often default to 256) and reports unsupported below that. The node listens on 127.0.0.1 and runs without hooks, so any process on the host may push; it too assumes a trusted host.

Oak is in `local_forge` because it publishes through `oak serve`, so it is not ranked against Git or the other local tools. Its clones and pulls also use the server and are not counted in `transport_s`.

### Generated data only, for remote adapters

A remote adapter sends data off the machine. An opt-in flag cannot show that a repository is synthetic, so each adapter must also:

- create the fixture itself, in a new directory it controls, and accept no repository or file path from the caller;
- start from an empty configuration and environment: its own `HOME`, no inherited Git, SSH or credential-helper settings, and no remote other than the one it creates;
- use only a credential issued for a dedicated throwaway account and passed to it explicitly, never a personal or project credential;
- have tests showing that it refuses, before any network access, when one of these conditions fails.

A backend with a weaker guarantee lists it in `limits`. Every result record carries that list and `goodput.py bench` prints it as a warning.

**Ignored files are not covered equally.** The Git backend's `refresh` is `git reset --hard`, which leaves untracked and ignored files, and the jj backend leaves ignored files. Their `tree` checks do not see ignored files either. Pijul (a new clone), Sapling (a purge) and GitButler (a new worktree) remove them. The scripted workloads create no such files, so recorded runs are unaffected; a workload that writes caches or build output needs this fixed first, and until then Git and jj must not be said to discard all scratch state.

## Jujutsu mapping

The adapter needs jj on PATH, or JJ_BIN set to it; CI uses 0.48.0. It uses a Git object store that is not colocated, one `jj workspace` per worker, and the modes `cold`, `pooled`, `worktree` and `serial-setup`. `clone` and `reflink` are unsupported.

- jj has no compare-and-swap for a bookmark, so canonical `main` is `refs/heads/main` in the backing Git store. `publish` moves it with `git update-ref <new> <expected>`, the same guarantee as the Git backend. jj bookmarks are not canonical, but they can be synchronised with the ref. A jj bookmark that was never imported does not move it. A jj user who runs `jj git import`, moves `main` and runs `jj git export` does move it, as any Git writer can; `publish` then returns false for the old parent. An export based on an older value of the ref is refused ([test_jj.py](test_jj.py)).
- Timings are for a hybrid, jj workspaces with Git publication, and every comparison must say so. Publication cost is a Git ref update, not a jj operation. jj supplies the workspaces, commits and reassembly. Git is also required, for publication and for the verified tree identity.
- Nothing is pushed to another repository, so no remote publication cost is measured.
- Each operation is one or more `jj` processes. Timings include the adapter's choice of commands, not only jj.

## Pijul mapping

The adapter needs pijul on PATH, or PIJUL_BIN set to it; CI uses 1.0.0-beta.26. It also needs `ssh-agent`, `ssh-add` and `ssh-keygen`: Pijul signs changes, and the adapter starts a private agent with a throwaway key. Modes are `cold`, `pooled`, `worktree` and `serial-setup`.

- **Publication is not a compare-and-swap.** `publish` takes a file lock, compares the state of the store's `main`, applies the changes and checks the resulting state. It is atomic only among writers that take the lock. A writer running pijul directly between the comparison and the apply is merged in: `publish` raises, but `main` already holds a state nobody verified ([test_pijul.py](test_pijul.py)). Do not present Pijul results as equivalent to Git or Jujutsu.
- A revision is the Pijul state identifier. Each is kept as a channel in a store repository.
- A Pijul state has no parent. The parent check uses the adapter's own record of the state each revision was built on, so it trusts that record; Git and jj read the parent from the commit. `commit` refuses a checkout whose state the adapter did not leave, so it catches a change recorded or pulled with pijul directly **before** the commit starts. One recorded between that check and the adapter's own record is not detected and is published under the wrong parent ([test_pijul.py](test_pijul.py)). Someone writing to the store or the parent records can also defeat the check. The parent check therefore holds only when workspaces have no other writer, and is not equivalent to Git or jj.
- Every workspace is a clone and every refresh is a new clone, because `reset` keeps untracked files and recorded changes. Store access is serialised. Timings reflect these choices as much as Pijul.
- Unresolved conflicts are detected by the conflict report of `pull` and by conflict markers in files.
- Nothing is pushed to a remote and nothing is exported to Git.

## Sapling mapping

The adapter needs Sapling's `sl` on PATH, or SL_BIN set to it; CI uses 0.2.20261103-145137+6282ac56. It runs `sl` on a native Git repository with one `sl worktree` per worker, in the modes `cold`, `pooled`, `worktree` and `serial-setup`. `clone` and `reflink` are unsupported.

- Publication is the Git backend's: parent and tree are read from the commit, and `git update-ref` moves `refs/heads/main` against the expected value. Publication cost is therefore Git's.
- Sapling supplies workspaces, commits and reassembly (`graft`, then `revert`). Results are a hybrid and every comparison must say so.
- This is Git-compatible mode only. No Sapling server, virtual filesystem or remote is tested.
- Each operation is one or more `sl` processes. Timings include the adapter's choice of commands.

## GitButler mapping

See [docs/gitbutler/MAPPING.md](docs/gitbutler/MAPPING.md). Publication is Git's compare-and-swap on `refs/goodput/main`, not on a branch: a running `but` command can move `refs/heads/main` backwards. Do not present GitButler results as publication to a GitButler branch.

## Oak mapping

See [docs/oak/MAPPING.md](docs/oak/MAPPING.md). Publication is a cooperative lock around `oak merge`, which takes no expected parent, and only one change can be assembled at a time.

## Before comparing numbers

Run two disjoint changes, a linked pair, a deliberately stale publication and a wrong-tree candidate. Compare task IDs and final file contents, not backend-specific hashes. Validate the adapter under all policies it claims to support. Preserve failures. A local-only success cannot stand in for a remote publication measurement.

The optimistic policy reconstructs a scripted edit after a stale rejection. This models the cost of checking a revised candidate. It does not run a specific product's rebase command or reproduce hosted branch protection.

Run `python3 -m unittest -v test_contract` after registration. The tests iterate over registered, installed backends in pooled mode. They check isolation, uncommitted changes, stale and competing publications, wrong trees, a moved main at audit, conflict recovery, the shared semantic oracle, and that the same proposals in the same order reach the same tasks and file bytes. The full suite also contains Git-specific and historical evidence checks. Its test count alone cannot qualify a challenger. Use `python3 sweep.py load --engine jj` only after the adapter passes. Run the same delayed independent control with both engines using queue_run.py, --delay .05 and identical settings. `python3 matched.py run OUT.jsonl` does this for Git and jj, with paired cells, a counterbalanced order, every failure kept and time per backend operation.
