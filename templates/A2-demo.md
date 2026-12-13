---
id: A2
title: Demo
part: A
owner_side: sender
working:
status: draft
owner:
reviewed_by:
reviewed_on:
updated:
---

> **No prototype yet?** If there is no demo yet, set `status: not-yet` and add `reason: No prototype yet (design stage).` to the front matter. The check skips the record until someone runs `--gate A`.

# A2. Demo

> **Purpose.** Give a demonstration of one representative task that a reviewer can inspect and repeat. A demo shows observed behavior. It does not show customer value or scientific value.
>
> Keep the steps and the interpretation in this file. An unperformed demo is not a complete record.

**Capability, version and bounded scope:** [Fill in.]

## Task and audience

> State the intended user, the useful end-to-end task, and the behavior this demo will show.

[Fill in.]

## Data and setup

> Name the inputs, where they came from, permission to use and share them, the version, environment, access and prerequisites. Do not expose sensitive data. Put shareable inputs in B8-fixtures.

[Fill in.]

## Repeatable steps

> Give the steps from prepared input to useful output. Show manual preparation, operator decisions and any help from the sender team.

1. [Fill in.]

## Expected and observed outputs

> For each run, state the expected behavior, the actual result and its run ID. Include a small representative result here.

### RUN-001 [Fill in a short name]
Version: [Fill in.]
Expected: [Fill in.]
Observed: [Fill in.]
Recording or output: [Fill in a path in B8-fixtures or B7-ux.]

## Interpretation and limits

> Explain what the result shows and what it does not, any failures or variation, and the checks a reviewer should do.

[Fill in.]

## Completion check

- [ ] A reviewer can inspect or repeat the task with the stated version and permitted inputs.
- [ ] Actual outputs and the help given are visible, not only a planned script.
- [ ] Claims stay within what the demo shows.

## Fictional example

**Illustration only.** C-01 uses a permitted pack of 12 materials-science papers to draft a cited evidence table. After assisted setup, the user selects the pack, requests the table, checks each row against its cited section, and exports the result.

Row structure: `candidate finding | paper and section | supporting or contrary evidence | reviewer note`. RUN-002 produced an editable table. An expert had to correct one unsupported inference. Scanned papers are out of scope. This shows an assisted drafting workflow. It does not show better research quality or speed.
