# Contributing to Goodput

[First hour](START.md) · [Open tasks](SPRINT.md) · [Evidence template](docs/pilot/EVIDENCE.md) · [Meeting archive](meetings/README.md)

You can contribute in writing, in code or by reproducing a result. No meeting attendance, previous affiliation or assignment is needed. Questions that reveal a gap in the documentation are useful.

## Take one task

1. Choose a row on the [work board](SPRINT.md). Search GitHub Issues for its ID, including recently closed work.
2. If someone is active, offer a second host, review or a smaller subtask in the same thread. Otherwise open a task claim or post in WhatsApp. Include the ID, a concrete deliverable and when you expect to share it. Keep personal scheduling details private.
3. Start with the smallest reproducible step. Post an [update](docs/pilot/EVIDENCE.md) when you have evidence or get stuck. The facilitator keeps the board and issue links in sync. Use team labels unless someone opts into public attribution.

> B2 · I can repeat the matched setup comparison on Linux and post the version, commands and redacted errors by Wednesday. I would welcome a second host.

For a one-off contribution, send a [short incident](INCIDENT.md) or report a broken instruction. There is no need to claim a whole track.

## When you get stuck

Post the task ID, exact command, expected outcome, actual output and one specific question. Include the tool versions and remove private paths. If a prerequisite is missing, mark the task blocked and link what is needed. If you have to stop, leave the last working command, branch or patch, known failures and next step. Someone else can continue.

## Propose a change

Work from a fresh clone of the project or your fork. If you started from a bundle, check `git remote -v`. A bundle path is a local source, not a writable GitHub remote. Use a fork for public contributions if you lack write access.

```sh
git status --short
git switch -c docs/clarify-first-run
```

Choose a descriptive branch for your task. If the status output contains unrelated changes, use a separate working copy. Keep the change small enough for one person to review. Run the commands you changed. For code and evidence changes, also run the following from the repository root.

```sh
python3 -m unittest -v
python3 review.py
git diff --check
```

Stage only the intended files, review `git diff --cached`, commit and push your branch to your fork or authorised remote. Open a pull request against the project's main branch. Link the task and include your command, observed output, uncertainty and the decision this informs. A documentation fix needs a reader check, not a performance study.

## Keep the changelog

Every pull request that changes results, behaviour, method or a decision adds a fragment under [changelog.d](changelog.d/README.md). Write it for someone outside the project, and leave out private details.

## Review a contribution

- **Research.** Can another person reproduce it from a clean checkout? Are the control, changed variable, failures and operator constraint visible? Separate observations from interpretation. Keep negative results.
- **Runner.** Preserve the existing workload and comparison path. For a change in measurement, record the old and proposed definitions, explain why, add a test and version the comparison before collecting new data. Preserve the [landing rule](PROTOCOL.md#shared-landing-rule).
- **Evidence.** Follow the [archive instructions](results/README.md#add-a-result). Check for secrets, private code, user paths and personal information before uploading anything. Keep original raw material private if it cannot be safely shared.
- **Acceptance.** A teammate checks the change. Link accepted evidence from the task, update the board and state what remains unknown. An inconclusive result can close a well-executed investigation.

## Before Sunday

The facilitator posts the agenda and links in the [meeting archive](meetings/README.md) by Saturday at 17:00 GMT. Each task owner posts one link to evidence, one sentence about what changed and the decision or help it needs. Written updates without a decision stay asynchronous.

Read the last recap and the agenda before joining the discussion. If you are catching up, listen in and ask for context in WhatsApp or open a question here. A newcomer who spots a flaw in today's experiment should raise it.

## Sunday, 17:00–17:30 GMT

| GMT | Purpose |
| --- | --- |
| 17:00–17:03 | Chair names the decision and the person taking notes. |
| 17:03–17:18 | Three task owners have five minutes each. Show a result or failure and state the blocker. |
| 17:18–17:26 | Discuss the decision. Give the floor to people who have not spoken. |
| 17:26–17:30 | Read back decisions, unresolved questions, owners and dates. End on time. |

Let the speaker finish. Ask one question at a time. Challenge a claim using an example, counterexample or test. Avoid remarks about another person's preparation, seniority or motives. If a topic repeats, link to the earlier answer. If evidence changes the answer, reopen it.

The chair can say, “Does this change today’s decision? If so, let’s hear it now. Otherwise I’ll add it to the notes and we’ll follow up in the group.” Give every deferred question an owner or mark it open. If people talk over each other, pause and return the floor to the interrupted speaker.

## Publish the work

Within 24 hours the note-taker opens a short recap using the [template](meetings/TEMPLATE.md). A second person checks the decisions and removes private details before merging. Update the archive and README. Share the link in WhatsApp. Corrections go in a follow-up pull request.

Publish decisions and evidence. Keep recordings, raw transcripts, private messages, customer details, meeting links and personal availability out of this repository. Use team labels unless someone opts into public attribution. Anyone may ask the facilitator privately for a correction or raise a concern about conduct.
