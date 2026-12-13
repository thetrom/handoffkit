---
id: FND
title: Findings
part: R
owner_side: sender
working:
status: draft
owner:
reviewed_by:
reviewed_on:
updated:
---

# Findings

> **Steps 2 and 5.** One finding per heading: a single fact, decision, promise, requirement, risk, question or status, taken from one source. Write it in your own words. Keep exact numbers, names and dates.
>
> Fields:
> - **Kind:** fact, decision, promise, requirement, risk, question, status or observation (a pattern seen across several sources).
> - **Source:** the SRC-### it came from. An observation can list several, or a range such as "SRC-002 to SRC-013". **Source date:** the date of the passage, which can differ from the source's date.
> - **Context:** what comes before and after, so a reader can judge it without opening the source.
> - **Status:** current, replaced or unknown. A replaced finding names what replaced it in "Replaced by". Never delete a replaced finding.
> - **Why it matters:** one or two plain sentences for the receiving team.
> - **Maps to:** the handoff records it supports (for example A3, B4, C1), or "none" when it fits no record. "none" is a valid answer.
> - **Confirmed by:** the role of the person who confirmed the status (such as sender-lead), and the date. Records use a finding only after this is filled in.
>
> To confirm many findings at once, a person adds one line under this heading, for example
> "Confirmed: FND-001 to FND-024 except FND-007, FND-013 by sender-lead, 2026-12-13".
> The check then reads those findings as confirmed and, where Status is unknown, as current.
> Findings named after "except" stay as they are, for the person to settle one by one.

### FND-001 [Fill in the finding in one sentence]
Kind: [Fill in]
Source: SRC-001
Source date: YYYY-MM-DD
Context: [Fill in]
Status: unknown
Replaced by:
Why it matters: [Fill in]
Maps to: [Fill in record IDs, or none]
Confirmed by:

## Fictional example

```
### FND-012 The pilot will run on two HPLC instruments, not five
Kind: decision
Source: SRC-009
Source date: 2026-10-02
Context: After the September budget review, the lab manager wrote that only the two newest instruments are on the network. The earlier plan (FND-007) assumed five.
Status: current
Replaced by:
Why it matters: Slice 1 needs connectors for one instrument model only. Test fixtures should come from those two instruments.
Maps to: B1, B8
Confirmed by: sender-lead, 2026-12-10
```
