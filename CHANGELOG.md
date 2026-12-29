# Changelog

All notable changes to Goodput: code, results, method and decisions. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). There are no versioned releases yet, so entries are grouped by date (UTC).

## [Unreleased]

### Results

- macOS, shared host, edits that conflict: the Git backend delivered verified tasks faster than each of the five adapters in every complete pair, and neither side landed every task ([note](results/MATCHED-hot-04deac9.md)).
- macOS, 10 and 20 workers: the Git backend delivered verified tasks faster than the Sapling, GitButler, Pijul and Oak adapters in every complete pair; median ratios excluding setup were 13.0, 7.4, 3.2 and 3.3. Oak ran the serial queue only. This compares adapters, not tools ([note](results/MATCHED-f5e49df.md)).
- macOS, busy host, 10 and 20 workers: the jj adapter delivered verified tasks more slowly than the Git backend in all 31 complete pairs (Git 1.7 to 7.6 times faster excluding setup, 1.8 to 7.0 including it). A 32nd pair is excluded because its Git run failed in `git worktree add`. This compares adapters, not tools ([note](results/MATCHED-b2d0995.md)).

### Added

- `matched.py --kind hot`, for matched runs with conflicting edits.
- A chart of the matched runs: Git relative to each of the five adapters, computed from the committed records.
- `matched.py --against NAME` pairs Git with any registered backend, one backend per file, and names weaker guarantees in the summary.
- An Oak backend (`--engine oak`) against a local `oak serve`. Publication is a cooperative lock, not a compare-and-swap, and only one change lands at a time ([mapping](docs/oak/MAPPING.md)).
- A GitButler backend (`--engine gitbutler`) with one `but` worktree per worker. Canonical `main` is a private Git ref, because a running `but` command can move `refs/heads/main` back ([measured](docs/gitbutler/MAPPING.md)).
- A Sapling backend (`--engine sapling`) in Git-compatible mode, with `sl` workspaces and commits and Git publication.
- A Pijul backend (`--engine pijul`). Its publish step is a cooperative lock, not a compare-and-swap: a writer bypassing it can leave `main` in an unverified state.
- A Jujutsu backend (`--engine jj`) that passes the shared contract, with its own tests. It publishes to a Git ref in jj's store, because jj has no compare-and-swap for a bookmark; CI installs a pinned jj.
- `matched.py`, a driver for paired Git and jj runs. Its first results are listed above.
- This changelog.
- A progress table, a navigation guide and three charts in the README, rebuilt from committed records by `charts.py`.
- A first [Pijul mapping](docs/pijul/MAPPING.md) of the backend contract with a probe script. It found no way to publish only if `main` is unchanged; remotes and hooks are untested, and there is no adapter.

### Changed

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
