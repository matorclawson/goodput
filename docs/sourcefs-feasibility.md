# SourceFS: feasibility of a workspace comparison

Source.dev describes [SourceFS](https://www.source.dev/journal/beyond-the-git-bottleneck) as a Git-compatible virtual checkout and caching layer. Its [technical overview](https://www.source.dev/journal/sourcefs-virtual-filesystem) also describes build replay. These are vendor descriptions; Goodput has not installed or measured SourceFS. We found a vendor demo route, but no public installation and configuration procedure sufficient to run the experiment below. Availability, supported hosts, isolation, mount lifecycle, cache accounting and offline behaviour need confirmation before implementing an integration.

## What it could answer

The B2 observation concerns errors during concurrent local `git worktree add`. SourceFS's virtual checkout may change workspace provisioning and disk or network costs, but that does not establish the cause of the Git error or show that SourceFS fixes it. SourceFS is a workspace treatment over Git, not a substitute for a publication protocol; keep the same verified Git compare-and-swap and workload oracle if a compatible setup is available. Do not conflate checkout caching with build replay.

Before a benchmark, check in disposable repositories that separate workers can edit, commit, refresh, assemble, detect conflicts and publish with the same parent and tree checks. Test stale publication, dirty and ignored files, symlinks and executable bits, cleanup and interrupted mounts. Report unsupported operations and preserve errors. Until a documented, authorized setup and those checks exist, no SourceFS adapter or score is claimed.

## Proposed matched controls

- Use the same repository revision, host, concurrency, edit trace and verified tasks for ordinary Git worktrees or clones and for the SourceFS workspace treatment. Include serial and concurrent provisioning; pair and reverse treatment order. Run a setup-only control and an immediate-edit control separately.
- Specify source location, network and server, whether the source and build caches are cold, prewarmed or shared, and whether build replay is enabled. Distinguish first checkout from subsequent checkouts and preserve failures and per-trial logs. Keep the B2 local-worktree test as a control rather than comparing a local worktree only against a network checkout.
- Record provisioning and first-read latency, completed verified tasks and end-to-end time, bytes transferred, client and server CPU and peak RAM, and physical disk usage including cache and remote storage where observable. State what cannot be measured. Metadata traversal and verification may themselves materialize files; record measurement order and avoid assuming `st_blocks` under a virtual mount represents total storage.
- Use a realistically sized repository and controlled read sets as well as the existing tiny fixture. Separate source checkout from build-cache effects, record the host filesystem and resource limits, and repeat on another host before generalizing. Preserve the existing publication and final-tree oracle.

This plan does not assert that access is available, that the vendor's reported gains apply, or that a successful run identifies a cause of the existing `commondir` failures.
