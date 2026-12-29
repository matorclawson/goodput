# Evidence index

Start at the claim you want to check. Run commands from the repository root. A **recalculation** reads saved observations. A **replication** collects new data on a recorded host. Recalculation alone cannot establish that a result will transfer.

| Question | Explanation and limits | Original evidence |
| --- | --- | --- |
| What did the first local bursts measure? | [Pilot](../docs/pilot/SMOKE.md) | [Burst runs](bursts.jsonl) · [Control](control.jsonl) · [Plot](bursts.png) |
| Did worktree creation fail without edits? | [Provisioning and drain](../docs/pilot/FINDINGS.md) | [One file](setup-bced.jsonl) · [Matched](matched-bced.jsonl) · [Immediate edit](overlap-bced.jsonl) · [Queue](queue-bced.jsonl) · [Drain](drain-bced.jsonl) |
| Does the setup failure occur on macOS? | [B2 on macOS](SETUP-02fe.md) | [Setup](setup-02fe.jsonl) |
| How do the Git and jj adapters compare? (busy host) | [C6 on macOS](MATCHED-b2d0995.md) | [Runs](matched-b2d0995.jsonl.xz) |
| Do more verifier slots change what lands? (inconclusive) | [B1 on macOS](CAPACITY-dcfd.md) | [Runs](capacity-dcfd.jsonl.xz) · [Commit probe](probe-dcfd.jsonl) |
| At what worker count does setup fail on macOS? | [B2 by worker count](SETUP-dcfd.md) | [25 and 50](setup-dcfd.jsonl) · [5 to 15](setup-narrow-dcfd.jsonl) |
| How did four more adapters compare with Git? | [C6 matched batches](MATCHED-f5e49df.md) | [Sapling](matched-sapling-f5e49df.jsonl.xz) · [GitButler](matched-gitbutler-f5e49df.jsonl.xz) · [Pijul](matched-pijul-f5e49df.jsonl.xz) · [Oak](matched-oak-f5e49df.jsonl.xz) |
| What happens when edits conflict? | [C6 conflicting-edit batches](MATCHED-hot-04deac9.md) | [jj](matched-hot-jj-04deac9.jsonl.xz) · [Sapling](matched-hot-sapling-04deac9.jsonl.xz) · [GitButler](matched-hot-gitbutler-04deac9.jsonl.xz) · [Pijul](matched-hot-pijul-04deac9.jsonl.xz) · [Oak](matched-hot-oak-04deac9.jsonl.xz) |
| How did policies respond to extra verification time? | [Policy comparison](../docs/pilot/POLICIES.md) | [50 ms](policies-7430.jsonl) · [0 ms](zero-7430.jsonl) |
| When did larger batches slow down? | [Load and conflicts](../docs/pilot/SWEEPS.md) | [Load](load-1812.jsonl) · [Conflicts](conflicts-1812.jsonl) |
| Did early checks or a different pool size help? | [Packing](../docs/pilot/PACKING.md) | [Strategies](strategies-1014.jsonl) · [Pools](pools-1014.jsonl) · [Order](fanout-1014.jsonl) |
| When were checks already stale? | [Trace analysis and code](../docs/pilot/REVIEW.md) | Reuses [1014 pools](pools-1014.jsonl) |

## Charts

The PNG files in [charts/](charts/) are built by [charts.py](../charts.py) from the records above. It is the only script that needs matplotlib:

```sh
uv run --no-project --with matplotlib==3.10.7 python charts.py
```

## Recalculate without running Git experiments

```sh
python3 review.py
python3 audit.py load results/load-1812.jsonl
python3 audit.py conflicts results/conflicts-1812.jsonl
python3 compare.py --summary results/policies-7430.jsonl
python3 compare.py --summary results/zero-7430.jsonl
```

Each JSONL file holds one JSON object per line. The schemas differ. Use [report.py](../report.py) only with [bench.py](../bench.py) output. The [audit](../audit.py) checks specified matrices and recorded consistency. It cannot recreate the deleted temporary repositories. Do not mix historical rates across different fixtures, clocks or versions.

## Where to change the code

| Area | Start with | Protect |
| --- | --- | --- |
| Workload and correctness | [workload.py](../workload.py) | Requirements and final audit stay independent of the policy. |
| Provisioning | [setup_probe.py](../setup_probe.py) | Preserve serial and concurrent controls. |
| Queue and timing | [queue_run.py](../queue_run.py) · [packing.py](../packing.py) | Retain the FIFO baseline and current-main probe. |
| Backend | [vcs.py](../vcs.py) · [contract tests](../test_contract.py) | Identical publication and failure semantics. |
| Experiment designs | [pools.py](../pools.py) · [strategies.py](../strategies.py) · [fanout.py](../fanout.py) · [sweep.py](../sweep.py) | Keep the archived matrices readable. Give new designs their own version and tests. |
| Reporting | [review.py](../review.py) · [test_bench.py](../test_bench.py) | Recalculate existing claims before changing summaries. |

## Add a result

Start with the [evidence template](../docs/pilot/EVIDENCE.md). Keep scratch output outside this directory. For reviewed evidence, use a new batch suffix of four lowercase hexadecimal characters, shared by related files and unused elsewhere in the history. Record the source commit and command. Never overwrite an archived run. JSONL is ignored by default. Inspect and redact each file, then stage only the intended evidence file explicitly with `git add -f -- path/to/reviewed-file.jsonl`. Check the staged diff before committing.
