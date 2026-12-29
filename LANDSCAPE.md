# Landscape

Systems, coordination layers and benchmarks that bear on the Goodput question. The original survey was checked on 27 December 2026; SourceFS was added on 29 December. Goodput has recorded a first [Git and Jujutsu adapter comparison](results/MATCHED-b2d0995.md), not a ranking of the systems. Performance figures from vendors are their claims.

## Version control and workspaces

| System | How concurrent work combines | Availability | Executable | Links |
| --- | --- | --- | --- | --- |
| Git worktrees, with a merge queue | Separate working trees share one object store; conflicts appear at merge or rebase. | Open source (GPL-2.0) | `git` | [worktree](https://git-scm.com/docs/git-worktree) · [install](https://git-scm.com/install/mac) |
| Jujutsu | Git-compatible. An operation log merges concurrent operations; conflicts are recorded in commits. Its docs warn that the Git backend is not fully lock-free. | Open source (Apache-2.0) | `jj` | [repo](https://github.com/jj-vcs/jj) · [concurrency](https://docs.jj-vcs.dev/latest/technical/concurrency/) · [install](https://docs.jj-vcs.dev/latest/install-and-setup/) |
| Pijul | Patch-based. Independent changes commute; conflicts are states resolved by later changes. | Open source (GPL-2.0), 1.0 beta | `pijul` | [site](https://pijul.org/) · [theory](https://pijul.org/manual/theory.html) · [install](https://pijul.org/manual/installing.html) |
| GitButler | Parallel and stacked branches on Git. Agents can share one working directory, so files and runtime are not isolated. | Source-available (FSL-1.1-MIT) | `but` | [repo](https://github.com/gitbutlerapp/gitbutler) · [parallel agents](https://docs.gitbutler.com/ai-agents/parallel-agents) · [install](https://docs.gitbutler.com/cli-guides/installation) |
| Sapling | Git-compatible, built around rebasing onto one main branch. Its Mononoke server and EdenFS filesystem are not publicly supported yet. | Open source (mainly GPL-2.0) | `sl` | [repo](https://github.com/facebook/sapling) · [install](https://sapling-scm.com/docs/introduction/installation) |
| Oak | A branch and worktree per task, squashed onto `main`. The server rejects a conflicting or raced merge. | Open source (CLI Apache-2.0, server AGPL-3.0); hosted service | `oak` | [site](https://oak.space/) · [repo](https://github.com/oakdotspace/oak) · [merging](https://oak.space/docs/merging) |

### Reference designs we cannot run locally

| System | What is public | Availability |
| --- | --- | --- |
| Anthropic Scion | A server-centric system with lock-free commits and server-side merges, without a global merge-queue lock. Conflicting changes are caught by later testing. [Article](https://www.anthropic.com/research/redesigning-source-control) | Internal, not released |
| Cursor Origin | A hosted Git forge for agents with pull requests and CI. We found no documented concurrency model of its own. [Product page](https://cursor.com/origin) | Hosted, early beta |
| Cursor agent-swarm VCS | An unnamed system built for agent swarms, where a separate agent resolves conflicts. Cursor reports peaks near 1,000 commits per second. [Article](https://cursor.com/blog/agent-swarm-model-economics) | Unreleased |

[Google's Scion](https://github.com/GoogleCloudPlatform/scion) shares the name but is an open-source agent orchestrator, not a version-control system.

### Workspace and checkout layers

| Layer | What is public | Feasibility here |
| --- | --- | --- |
| [SourceFS](https://www.source.dev/journal/beyond-the-git-bottleneck) | Source.dev describes a virtual filesystem and cache for Git checkouts, materializing content on demand; its other [technical overview](https://www.source.dev/journal/sourcefs-virtual-filesystem) also describes build replay. The vendor reports faster checkout and lower network and disk use; these are not Goodput measurements. | Vendor access and an independently runnable setup have not been established. It is a workspace layer over Git, not a new merge or publication protocol. A [conditional experiment](docs/sourcefs-feasibility.md) describes the controls and missing information. |

## Coordination and integration layers

These sit beside or above version control. Keep their effect separate from the backend's when measuring.

| Layer | What it does | Availability |
| --- | --- | --- |
| [GitHub merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue) | Tests each pull request against the base plus those ahead of it, and removes failures. | Hosted |
| [Zuul](https://zuul-ci.org/docs/zuul/latest/gating.html) | Tests queued changes in parallel, assuming those ahead will merge; retests when one fails. | Open source (Apache-2.0), self-hosted |
| [GitLab next-generation source control](https://about.gitlab.com/blog/gitlab-next-gen-scm/) | Keeps the Git protocol and lets agent sessions read only the paths they need. GitLab reports large speed and traffic gains from early internal tests. | Private beta |
| [AgentSCM](https://github.com/agentscm/agentscm) | Agents announce the files they intend to change; overlaps warn rather than lock. | Public beta; proprietary binaries |
| [agent-semaphore](https://github.com/alwh1te/agent-semaphore) | Leased claims on files, conflict prediction and a test-gated landing queue. Its hooks are cooperative, not a security boundary. | Open source (MIT) |

## Existing benchmarks

| Benchmark | Measures | Does not measure | Availability |
| --- | --- | --- | --- |
| [ForgeMark](https://github.com/entireio/forgemark) | Push and clone throughput and latency against a Git server | Whether combined changes still work | Open source (MIT) |
| [VC Bench](https://vcbench.dev/) ([code](https://github.com/gitbutlerapp/version-control-bench)) | Coding agents using Git, Jujutsu and GitButler on version-control tasks. Run by GitButler, one of the tools compared. | Concurrent agents | Open source (MIT) |
| [NP-Bench](https://arxiv.org/abs/2610.07261) ([code](https://github.com/sumanyumuku98/Nerveplane)) | Coordination strategies, including planning disjoint scopes, in deterministic simulation and in experiments with live agents. A single-author preprint. | Version-control backends | Source-available (FSL-1.1-MIT) |
| [STALE](https://arxiv.org/abs/2609.25396) ([code](https://github.com/illinoisdata/STALE-bench)) | Patches that pass alone and fail together. The authors report 1 interference in 834 runs on mined pull-request pairs and 105 in 108 on constructed tasks, which do not estimate real-world frequency. | Throughput | Research artifact; no code licence found |

## What is missing

In the sources above we found no comparison of several version-control backends under rising numbers of concurrent agents that also scores verified delivery. That is a statement about what we checked, not a survey of the field. Corrections are welcome.

Start a backend track in [teams/C.md](teams/C.md).
