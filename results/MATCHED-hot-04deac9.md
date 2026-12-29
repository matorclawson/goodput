# C6: adapters against Git when edits conflict (04deac9, macOS)

**With edits that conflict, the Git backend still delivered verified tasks faster than each adapter in every complete pair, and neither side landed every task.** These are results for each adapter's workflow on tiny repositories, not a ranking of the version-control systems.

Verified tasks per second, Git ÷ adapter, over complete pairs:

| Adapter | Complete pairs | Excluding setup: median (range) | Including setup: median (range) | Tasks landed, Git / adapter | Publication |
| --- | ---: | ---: | ---: | ---: | --- |
| [jj](../adapters/jj.py), rerun last | 31 of 32 | 5.1 (4.1 to 6.8) | 5.1 (4.2 to 6.9) | 862 / 868 of 940 | Git compare-and-swap |
| [Pijul](../adapters/pijul.py) | 31 of 32 | 3.2 (2.0 to 6.1) | 3.2 (1.8 to 5.9) | 848 / 849 of 920 | Cooperative lock, **weaker** |
| [Oak](../adapters/oak.py) | 16 of 32 (serial queue only) | 3.8 (2.8 to 5.5) | 3.8 (2.8 to 5.4) | 438 / 438 of 480 | Cooperative lock, **weaker** |
| [GitButler](../adapters/gitbutler.py) | 31 of 32 | 11.1 (4.3 to 20.1) | 10.8 (4.3 to 20.0) | 847 / 851 of 920 | Git compare-and-swap on a private ref |
| [Sapling](../adapters/sapling.py) | 28 of 32 | 19.2 (6.0 to 28.0) | 18.7 (5.7 to 27.0) | 736 / 729 of 800 | Git compare-and-swap |

"Tasks landed" counts only complete pairs. A task that used up its six retries on conflicts did not land, and tasks per second counts landed tasks only, so read the two together. Each adapter is compared only with the Git runs in its own batch. Do not compare adapters with each other by these ratios.

## What ran

`python3 matched.py run OUT --against NAME --kind hot` for each adapter, at commit `04deac9`, 29 December 2026, from a clean clone, one batch at a time. 64 runs per batch: 10 and 20 workers, pooled and cold, serial and batched queue, four seeds, two rounds, 0.05 s check delay, 4 verifier slots. `--kind hot` skews edits towards a few files. macOS arm64, 12 CPUs, Python 3.12, one shared host.

The 1-minute load before a run, which includes what earlier runs left behind, was:

| Batch | Range (median) |
| --- | --- |
| jj (rerun, last) | 2.6 to 9.0 (4.1) |
| Pijul | 4.7 to 30.9 (9.6) |
| Oak | 6.2 to 23.2 (12.4) |
| GitButler | 2.9 to 21.6 (6.2) |
| Sapling | 2.8 to 18.0 (5.2) |

This is a busier host than in [the independent-edit batches](MATCHED-f5e49df.md), so differences between the two sets of ratios are not evidence about conflicts alone.

The Pijul, Oak and GitButler adapters are as of this commit. Pijul and Oak have since had fixes to their check of a clean checkout; the fixes add refusals and were not re-timed.

## Runs that are not in the medians

- **Oak, 16 batched-queue runs: unsupported.** Oak cannot combine unmerged proposals.
- **Git, 5 runs: invalid**, one in the Pijul batch, one in the GitButler batch and three in the Sapling batch. Each failed while adding worktrees, unable to read a worktree's `commondir`, as in [B2](SETUP-dcfd.md).
- **Git, 1 run in the jj batch: invalid.** A cherry-pick could not create a temporary object file ("Invalid argument"). Cause not established.
- **Sapling, 1 run: invalid.** A Git command that `sl` ran exited with status 128.

A pair with either side missing is left out of both medians.

A first jj batch was discarded before its ratios were computed, and rerun at the end, because a test run on the same host overlapped its last two runs.

## Limits

- One host, one session per batch, shared with other work. Nobody has reproduced it.
- Conflicts are textual edits to shared files in tiny generated repositories, with scripted workers that retry without resolving anything. No remote, no RAM measurement.
- Pijul and Oak results are not equivalent to Git's: their publication does not protect against a writer that bypasses the adapter's lock.

Records: [jj](matched-hot-jj-04deac9.jsonl.xz) · [Sapling](matched-hot-sapling-04deac9.jsonl.xz) · [GitButler](matched-hot-gitbutler-04deac9.jsonl.xz) · [Pijul](matched-hot-pijul-04deac9.jsonl.xz) · [Oak](matched-hot-oak-04deac9.jsonl.xz)
