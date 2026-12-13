---
id: A1
title: Code
part: A
owner_side: sender
working:
status: draft
owner:
reviewed_by:
reviewed_on:
updated:
---

> **No prototype yet?** If there is no code yet, set `status: not-yet` and add `reason: No prototype yet (design stage).` to the front matter. The check skips the record until someone runs `--gate A`.

# A1. Code

> **Purpose.** Show that one identified build of the prototype works for its bounded scope. "Code" means the working software or system, and more than a repository link. This record does not claim the product is ready for general use.
>
> Put the information a reviewer needs to judge completion in this file. Name code and evidence by revision and ID. Do not paste the codebase. Every unknown points to a Q-### in C1 with an owner and a default.

**Capability, version and bounded scope:** [Fill in.]

## Implementation

> Name the code or system and its exact revision or build. Say what it does, its supported tasks and interfaces, and what it excludes.

[Fill in.]

## Access and operation

> Give the access route, permissions, prerequisites, dependencies, and the key build, run or deploy steps. Say what help a user needs from the sender team.

[Fill in.]

## Technical evidence

> List the tests and evaluations, with version, conditions and run IDs (RUN-###). Explain failures, and say what the checks do not show.

[Fill in.]

## Limits and controls

> State known defects, unsupported uses, data, security and safety limits, and the human oversight required. Explain why the bounded use is fine despite the gaps. Copy serious defects to C2 as RSK-###.

[Fill in.]

## What to keep and what to rebuild

> For each main part of the prototype, say whether the production team should keep it, rewrite it or drop it, and why. B1-scope.md uses this table.

| Part of the prototype | Keep, rewrite or drop | Why |
| --- | --- | --- |
| [Fill in.] | | |

## Support and remaining work

> Name the technical owner, how people reach them, and open work with an owner and a next step.

[Fill in.]

## Completion check

- [ ] A reviewer can reach the named build and understands its scope.
- [ ] Technical evidence supports the offered use.
- [ ] Limits, help needed, controls and support owner are explicit.
- [ ] The keep, rewrite or drop table covers every main part.

## Fictional example

**Illustration only.** Build C-01 drafts a cited evidence table from a fixed pack of 12 permitted materials-science papers. The build is `evidence-table`, revision `example-c01`. A supported research workspace, access to the paper pack, and assisted setup are required.

RUN-001 passed document ingestion, citation attachment and table export. Scanned documents and autonomous scientific conclusions are excluded. An expert must check citations and inferences. The technical checks do not show research value. The squad owns support and logged the unsupported-inference issue as RSK-001 before the user trial.

| Part of the prototype | Keep, rewrite or drop | Why |
| --- | --- | --- |
| PDF ingestion | Keep | Passed RUN-001 on all 12 papers |
| Citation matcher | Rewrite | Hard-coded for one paper layout |
| Local file store | Drop | Production uses the customer's storage (ADR-0003) |
