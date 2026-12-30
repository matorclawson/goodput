# GitButler mapping

[Adapter](../../adapters/gitbutler.py) · [Tests](../../test_gitbutler.py) · [Backend contract](../../ADAPTER.md)

The adapter needs GitButler's `but` on PATH, or BUT_BIN set to a file named `but`; CI uses 0.23.7. Modes are `cold`, `pooled`, `worktree` and `serial-setup`. `clone` and `reflink` are unsupported.

| Contract step | What runs |
| --- | --- |
| Isolated slot | `but worktree new`, one linked worktree and branch per worker and one for integration |
| Refresh | `but worktree remove --force`, `but branch delete`, `but worktree new` at the exact revision |
| Commit | `but commit` |
| Assemble | `but pick` for each change, then `but uncommit` to leave the result on the parent |
| Base commit, tree check, publish | Git |

## A branch cannot be the publication target

With the repository checkout on `main`, a `but commit` or worktree replacement running in another worktree can move `refs/heads/main` back after `git update-ref <new> <expected>` has advanced it. The adapter's first version published there, and the shared oracle test failed: two candidates built on the same base were both reported published, and the reflog showed `main` returning to the older commit between them.

[ref_race.py](ref_race.py) reproduces it: one thread repeats a `but` operation while another advances a ref and reads it back 0.3 s later. The table counts publications where the swap succeeded and the ref then read as an ancestor of the new commit. In the printed first example of each, it was the previous commit exactly. No swap was refused and no other kind of change was seen. Recorded on one busy macOS host, 29 December 2026, 100 publications per cell. These are counts from a race, so they vary between runs. [The raw output](ref_race-output.txt) records every cell, its command errors and the host load.

| Ref advanced | HEAD of the repository checkout | `but` operation | Reverted, 0.23.7 | Reverted, 0.23.8 |
| --- | --- | --- | --- | --- |
| `refs/heads/main` | `main` | commit | 40 | 41 |
| `refs/heads/main` | `main` | refresh | 8 | 7 |
| `refs/heads/main` | another branch | commit | 0 | 0 |
| `refs/heads/main` | another branch | refresh | 0 | 0 |
| `refs/goodput/main` | `main` | commit | 0 | 0 |
| `refs/goodput/main` | `main` | refresh | 0 | 0 |

Another branch as HEAD is not a fix: earlier runs, whose output was not kept, saw occasional reversions there too. So canonical `main` is `refs/goodput/main`, and `refs/heads/main` stays at the base commit as GitButler's target. Zero in a bounded sample is not a proof that `but` never writes that ref. Every result record carries this limit.

This was observed only with a plain Git writer advancing a branch while `but` ran. Why `but` rewrites it, and whether a publication through `but merge` avoids it, have not been examined. It has not been reported upstream.

## Other limits

- Parallel branches in one directory, GitButler's usual mode, are not used: they do not isolate workers. Results say nothing about that mode.
- Results are a hybrid of `but` workspaces and commits with Git publication, and every comparison must say so.
- A conflicting `but pick` exits 0 and records the conflict inside the new commit. The adapter reads the commit to detect it.
- With a detached HEAD in the repository checkout, `but commit` refused a linked worktree as "not managed by GitButler".
- `but` keeps worktrees and settings under HOME, which the adapter places inside the run's root. Storage figures therefore include its settings files.
- Metrics are turned off before the first command. No remote, forge or AI feature is used, and network traffic was not monitored.
- The licence is source-available, not open source.

## Benchmark timeout observation

On 29 December 2026, three sequential runs at commit `6eea12e92e3309d60ac03014ffdb9d7dfa504ae8` used `python3 goodput.py bench --engine gitbutler --agents 10 --overlap hot` with `but` 0.23.7. Two completed with 20 of 20 tasks verified; the third timed out after 90 seconds on `but branch delete integration --json` during integration refresh. The [captured output](bench-timeout-output.txt) includes the environment, timestamps, load, exit codes and traceback. The one-minute host load rose from 5.56 at the first run's start to 13.44 at the third on a 12-CPU shared macOS host. This is a busy-host observation, not an idle-host failure rate or evidence of a root cause. Further diagnosis should isolate the blocked `but` operation and concurrent repository activity.

A second three-run sequence on the same host and commit, using Python 3.14.3, timed out in the first run on `but worktree new integration`; its other two runs each verified 20 of 20 tasks. The [second sequence output](bench-timeout-output-2.txt) records the traceback and load. These observations do not isolate the cause or establish a failure rate across hosts.

A later run was sampled while `but worktree new integration` was stuck: the process had used 0.05 s of CPU and its three checkout threads stayed in the kernel's `open()` for the whole 3 s sample ([excerpt](bench-timeout-sample.txt)). In the maintainer's separate 4-minute control with no version control (three threads creating small files), `open()` stalled up to 3.1 s, 4 times over 1 s. The control's raw output was not kept. This is consistent with host file-open stalls, but the cause of the 90 s timeout remains unconfirmed: no 90 s stall was reproduced without GitButler, and an interaction with the adapter or GitButler is not ruled out.
