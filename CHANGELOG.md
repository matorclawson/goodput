# Changelog

All notable changes to Goodput: code, results, method and decisions. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Releases are numbered from 0.1.0; entries from before the first release are also grouped by date (UTC).

## [Unreleased]

### Results

- Recorded GitButler benchmark timeouts and a sampled checkout stall on a busy macOS host; the cause remains unconfirmed ([evidence](docs/gitbutler/MAPPING.md#benchmark-timeout-observation)).

### Added

- A `git-http` backend (`--engine git-http`), the loopback control for self-hosted forges. No comparison has been recorded.
- Forges and code storage in the [landscape](LANDSCAPE.md#forges-and-code-storage), with [sources](SOURCES.md). None of them has been measured.
- An Enroute backend (`--engine enroute`) against a local `enroute dev` node, in the `local_forge` class. No comparison has been recorded.
- A `venue_class` on every backend and result record, and a check that stops the summaries mixing classes ([contract](ADAPTER.md#venue-classes)).
- An Oak backend (`--engine oak`) against a local `oak serve`. Publication is a cooperative lock, not a compare-and-swap, and only one change lands at a time ([mapping](docs/oak/MAPPING.md)). No comparison has been recorded. Because it publishes through a server it is in the `local_forge` class, records `transport_s`, and is not ranked against the local tools.

### Fixed

- `doctor` now lists the `git-http` and `enroute` backends and says when they cannot run.
- `git-http` counts its server repository as metadata, not as files, and refuses a negative request length.
- A Sapling, GitButler or Oak binary that cannot be launched, hangs or exits with an error is reported as unusable instead of crashing the benchmark and test discovery.
- A relative `JJ_BIN`, `PIJUL_BIN`, `SL_BIN` or `BUT_BIN` no longer crashes the benchmark: the path is made absolute before the client runs from the temporary repository.

## [0.1.0] - 2026-12-29

First release: the runner, five backends (Git, Jujutsu, Pijul, Sapling, GitButler) and the recorded results. Only Jujutsu has been compared with Git. It includes the dated entries below.

### Results

- macOS, busy host, 10 and 20 workers: the jj adapter delivered verified tasks more slowly than the Git backend in all 31 complete pairs (Git 1.7 to 7.6 times faster excluding setup, 1.8 to 7.0 including it). A 32nd pair is excluded because its Git run failed in `git worktree add`. This compares adapters, not tools ([note](results/MATCHED-b2d0995.md)).

### Added

- A GitButler backend (`--engine gitbutler`) with one `but` worktree per worker. Canonical `main` is a private Git ref, because a running `but` command can move `refs/heads/main` back ([measured](docs/gitbutler/MAPPING.md)). No comparison has been recorded.
- A Sapling backend (`--engine sapling`) in Git-compatible mode, with `sl` workspaces and commits and Git publication. No comparison has been recorded.
- A Pijul backend (`--engine pijul`). Its publish step is a cooperative lock, not a compare-and-swap: a writer bypassing it can leave `main` in an unverified state. No comparison has been recorded.
- SourceFS in the landscape, with a [note on its availability and protocol](docs/sourcefs/AVAILABILITY.md). We found no public way to install it, so it is untested.
- A Jujutsu backend (`--engine jj`) that passes the shared contract, with its own tests. It publishes to a Git ref in jj's store, because jj has no compare-and-swap for a bookmark; CI installs a pinned jj.
- `matched.py`, a driver for paired Git and jj runs. Its first results are listed above.
- This changelog.
- A progress table, a navigation guide and three charts in the README, rebuilt from committed records by `charts.py`.
- A first [Pijul mapping](docs/pijul/MAPPING.md) of the backend contract with a probe script. It found no way to publish only if `main` is unchanged; remotes and hooks are untested, and there is no adapter.

### Changed

- The README lists the runnable backends and how to run each, and no longer says that only Git is registered.
- The work board shows where B1 and B2 stand.

## 2026-12-28

### Added

- `goodput.py` with `doctor`, `demo` and `bench`; starter files for Jujutsu, Pijul, GitButler, Sapling and Oak, none implemented; and a synthetic failure case, [001](cases/001-timeout-unit-mismatch/README.md). `doctor` reports what the installed Git version is expected to run. ([#2](https://github.com/cdtmai/goodput/pull/2))
- Continuous integration that runs the tests and the archive review. ([#3](https://github.com/cdtmai/goodput/pull/3))
- A [landscape](LANDSCAPE.md) of version-control systems, coordination layers and benchmarks, and a scoring team guide. ([#1](https://github.com/cdtmai/goodput/pull/1))

### Changed

- Rewrote the front page around two questions: where each version-control system breaks as agents increase, and how much verified work reaches `main`. Moved the early reports to `docs/pilot/`. The test suite now states that it needs Git 2.40 or newer. ([#1](https://github.com/cdtmai/goodput/pull/1))

### Results

- macOS, 50 workers: concurrent worktree setup failed in 18 of 30 trials, one at a time in none. ([#4](https://github.com/cdtmai/goodput/pull/4), [note](results/SETUP-02fe.md))
- macOS, 5 to 50 workers: one at a time never failed (0 of 300 trials); concurrent setup failed at every tested level, up to 17 of 30 trials at 50. The cause is not established. ([#5](https://github.com/cdtmai/goodput/pull/5), [note](results/SETUP-dcfd.md))
- Verifier capacity, 64 runs: **inconclusive**. Two runs stopped with a Git commit error and are marked invalid. ([#5](https://github.com/cdtmai/goodput/pull/5), [note](results/CAPACITY-dcfd.md))

### Decisions

- The current focus is B1 (verification capacity) and B2 (worktree setup). Other backends stay open for contributors.

## 2026-12-27

### Added

- The repository and its MIT licence.
- The pilot: a local Git replay runner, tests, a measurement protocol, a backend contract, team guides and raw records.

### Results

Early local runs on Linux with scripted edits. Treat them as leads to reproduce.

- First bursts at 10, 50 and 100 writers: intermittent errors during concurrent workspace setup, which a small follow-up did not repeat. ([report](docs/pilot/SMOKE.md))
- Creating 50 worktrees at once failed in 6 of 30 trials; one at a time in none. With verification deliberately serial, throughput stayed near 14 tasks per second as waits grew. ([report](docs/pilot/FINDINGS.md))
- With 50 ms added per check, batching verified about twice as many independent edits per second as serial integration (26.73 against 13.52). ([report](docs/pilot/POLICIES.md))
- Load and conflict sweeps separated textual conflicts from clean merges that fail a check. ([report](docs/pilot/SWEEPS.md))
- On a synthetic unit mismatch, checking related edits early cut median full checks from 45 to 8. ([report](docs/pilot/PACKING.md))
- At 250 requests per second with four verifier slots, the optimistic policy landed 135 of 200 tasks with 10 workers and 73 with 50. ([analysis](docs/pilot/REVIEW.md))

### Decisions

From the [27 December session](meetings/2026-12-27.md):

- Benchmark before building. Combine the version-control comparison with the measure of verified delivery.
- Measure version-control mechanics separately from verification and review policy. This is the aim; the runner does not isolate them yet.
- A system that runs fewer checks cannot claim a speed advantage.
- No product was selected, no one was assigned and no scoring weights were approved.

## 2026-12-20

### Decisions

From the [lab kickoff](meetings/2026-12-20.md): gather prior work, compare existing approaches and narrow the first experiment. No commitment to replace Git, and other lab projects were not ruled out.
