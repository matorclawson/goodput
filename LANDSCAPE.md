# Landscape

Systems, coordination layers and benchmarks that bear on the Goodput question. The original survey was checked on 27 December 2026; SourceFS was added on 29 December, and the forges and code storage on 30 December. Goodput has recorded a first [Git and Jujutsu adapter comparison](results/MATCHED-b2d0995.md), not a ranking of the systems. Performance figures from vendors are their claims.

## Version control and workspaces

| System | How concurrent work combines | Availability | Executable | Links |
| --- | --- | --- | --- | --- |
| Git worktrees, with a merge queue | Separate working trees share one object store; conflicts appear at merge or rebase. | Open source (GPL-2.0) | `git` | [worktree](https://git-scm.com/docs/git-worktree) · [install](https://git-scm.com/install/mac) |
| Jujutsu | Git-compatible. An operation log merges concurrent operations; conflicts are recorded in commits. Its docs warn that the Git backend is not fully lock-free. | Open source (Apache-2.0) | `jj` | [repo](https://github.com/jj-vcs/jj) · [concurrency](https://docs.jj-vcs.dev/latest/technical/concurrency/) · [install](https://docs.jj-vcs.dev/latest/install-and-setup/) |
| Pijul | Patch-based. Independent changes commute; conflicts are states resolved by later changes. | Open source (GPL-2.0), 1.0 beta | `pijul` | [site](https://pijul.org/) · [theory](https://pijul.org/manual/theory.html) · [install](https://pijul.org/manual/installing.html) |
| GitButler | Parallel and stacked branches on Git. Agents can share one working directory, so files and runtime are not isolated. | Source-available (FSL-1.1-MIT) | `but` | [repo](https://github.com/gitbutlerapp/gitbutler) · [parallel agents](https://docs.gitbutler.com/ai-agents/parallel-agents) · [install](https://docs.gitbutler.com/cli-guides/installation) |
| Sapling | Git-compatible, built around rebasing onto one main branch. Its Mononoke server and EdenFS filesystem are not publicly supported yet. | Open source (mainly GPL-2.0) | `sl` | [repo](https://github.com/facebook/sapling) · [install](https://sapling-scm.com/docs/introduction/installation) |
| Oak | A branch and worktree per task, squashed onto `main`. The server rejects a conflicting or raced merge. | Open source (CLI Apache-2.0, server AGPL-3.0); hosted service | `oak` | [site](https://oak.space/) · [repo](https://github.com/oakdotspace/oak) · [merging](https://oak.space/docs/merging) |

### Reference designs we cannot run

| System | What is public | Availability |
| --- | --- | --- |
| Anthropic Scion | An in-house, server-centric system with lock-free commits and server-side merges, without a global merge-queue lock. Conflicting changes are caught by later testing. Anthropic credits Sapling and Mononoke as prior work; [a press article](https://blog.pragmaticengineer.com/github-alternatives-for-the-ai-era/) says Scion is built on them, which Anthropic's [article](https://www.anthropic.com/research/redesigning-source-control) does not say. The `sapling` backend is therefore not a stand-in for Scion. | Internal, not released |
| OpenAI Pando | An in-house Git storage backend. OpenAI reports median push latency down nearly 80%. [Article](https://openai.com/index/scaling-git-at-openai/) | Internal; we found no release |
| Cursor agent-swarm VCS | An unnamed system built for agent swarms, where a separate agent resolves conflicts. Cursor reports peaks near 1,000 commits per second. [Article](https://cursor.com/blog/agent-swarm-model-economics) | Unreleased |

[Google's Scion](https://github.com/GoogleCloudPlatform/scion) shares the name but is an open-source agent orchestrator, not a version-control system.

### Workspace and checkout layers

| Layer | What is public | Feasibility here |
| --- | --- | --- |
| [SourceFS](https://www.source.dev/journal/beyond-the-git-bottleneck) | Source.dev describes a virtual filesystem and cache for Git checkouts, materializing content on demand; its other [technical overview](https://www.source.dev/journal/sourcefs-virtual-filesystem) also describes build replay. The vendor reports faster checkout and lower network and disk use; these are not Goodput measurements. | Vendor access and an independently runnable setup have not been established. It is a workspace layer over Git, not a new merge or publication protocol. See [availability and protocol](docs/sourcefs/AVAILABILITY.md) and a [conditional experiment](docs/sourcefs/FEASIBILITY.md). |

## Forges and code storage

Where changes are published and reviewed. Of the systems in these tables only Enroute has a Goodput adapter (`--engine enroute`), and nothing here has been measured. Capabilities and figures are the vendors' claims. `local_forge` can be tested on one machine; `remote_forge` includes a network and is [ranked separately](ADAPTER.md#venue-classes). Scion and Pando are [above](#reference-designs-we-cannot-run). Sources and the date each was read are in [SOURCES.md](SOURCES.md).

### Self-hostable (`local_forge`)

| System | What it is | Running it | Caveats |
| --- | --- | --- | --- |
| [Forgejo](https://forgejo.org/) | A self-hosted forge; Codeberg runs it. | Linux binaries and containers. The 17.0.5 release has no macOS binary. | Codeberg.org's terms forbid projects that mostly consist of generative-AI code. That is a rule of Codeberg.org only; we found no such restriction in Forgejo itself, and each other instance sets its own terms. Do not run Goodput workloads on Codeberg.org. |
| [GitLab](https://docs.gitlab.com/install/) | A forge with merge requests; the Duo Agent Platform is a paid tier. | Linux packages and containers; macOS is not a supported host. The documented single-node baseline is 8 vCPU and 16 GB. | The full service is much heavier than the others, so host load would affect results. |
| [Enroute](https://github.com/enroute-sh/enroute) | Git over object storage (Apache-2.0, Rust). | One binary, `enroute dev`, on Linux or Apple silicon; a local directory can stand in for the object store. | Describes itself as early: any 0.x release may change its storage format or API. |
| [Diffinery](https://github.com/codician-team/diffinery) | An agent-first forge and Actions alternative (Apache-2.0) on Cloudflare Workers, with an MCP server and rules that stop agents merging into protected branches without approval. | `pnpm dev` runs it locally under `wrangler`; a real deployment needs a paid Cloudflare plan. Git over HTTPS only. | Young project. The press article also spells it "Diffiniery". A local run does not reproduce Cloudflare's performance. |

A plain `git http-backend` server over loopback (`--engine git-http`) is the control for this class: it has the transport cost without a forge's features. No comparison has been recorded.

### Hosted (`remote_forge`)

| System | What it is | Access | Reliability, privacy and terms |
| --- | --- | --- | --- |
| [GitHub](https://github.com/) | The incumbent baseline: pull requests, Actions, merge queue. | Account | The press article says availability has been below 95%, citing a [third-party status page](https://mrshu.github.io/github-statuses/). We have not measured it. Automated load is subject to GitHub's acceptable-use terms, to be checked before any run. |
| [Entire](https://entire.com/) | A Git forge for agents. "Trails" replace pull requests. Claims up to 418 pushes per second to one repository. | Free plan and CLI | Terms not yet reviewed. Its benchmark tool, ForgeMark, is listed below; the vendor's figures are not ours. |
| [Code Storage](https://code.storage/) (Pierre) | Git storage as an API, with SDKs and ordinary Git push and fetch. Priced by storage and bandwidth. | Sign-up; we have no account | OpenAI [announced](https://openai.com/index/openai-to-acquire-pierre/) on 4 November 2026 that it will acquire Pierre, subject to closing conditions. The product's future is uncertain. |
| [Cursor Origin](https://cursor.com/origin) | A Git forge for agents. We found no documented concurrency model of its own. | Early beta on paid plans | Synthetic data only, see below. The press article reports no audit logs or SSO. |
| [Cloudflare Artifacts](https://developers.cloudflare.com/artifacts/) | Versioned storage that speaks Git, driven from Workers, a REST API or Git. | Cloudflare account | The press article calls it a beta with no clear pricing or limits published. |
| [Sailfork](https://sailfork.com/) | A Git host for agent swarms, with a CLI, REST API and MCP server. | Free during early access; hosted compute needs approval | No self-serve self-hosting. Terms not yet reviewed. |

**Cursor and Grok Build: generated data only.** In August 2026 the same author [reported](https://blog.pragmaticengineer.com/grolk-cli-uploaded-all-your-files-to-the-cloud/) that the Grok Build command-line tool had uploaded files, including secrets and Git history, to xAI's storage. SpaceX is quoted there saying it disabled default retention on 12 July and is deleting what it kept. The report concerns that command-line tool, not Origin's hosting. Cursor's site now says "Cursor is now Grok Build", and the press article calls this a rename of Origin; we could not confirm that. Any adapter for either must be opt-in and meet the [generated-data rules](ADAPTER.md#generated-data-only-for-remote-adapters); it never sees private code or personal credentials.

Before any hosted run: read the service's terms on automated load and publishing results, and record what was unavailable rather than substituting another backend.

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
