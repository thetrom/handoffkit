---
id: B4
title: Requirements
part: B
owner_side: both
working:
status: draft
owner:
reviewed_by:
reviewed_on:
updated:
---

# B4. Requirements

> **Purpose.** Say exactly what the system must do, in a form a person or an agent can build and test without guessing.
>
> Rules:
> - One heading per requirement: `### REQ-### Short name`.
> - "Traces to:" lists the CLM, ADR or QR it serves, or says "operational".
> - Write the requirement in EARS form: `WHEN <event> THE SYSTEM SHALL <response>`, `WHILE <state> ...`, `IF <unwanted event> THEN ...`, `WHERE <feature is included> ...`, or plain `THE SYSTEM SHALL ...`.
> - Under it, one or more acceptance criteria `#### AC-###a` in Given / When / Then form.
> - Each AC has "Verify:" with one of test, demo, inspection or analysis, plus the fixture or file it uses.
> - Unknowns point to a Q-### in C1. Agents use the question's default until a person answers.

## [Fill in a feature area]

### REQ-001 [Fill in a short name]
Traces to:
Priority: [must, should or could]
Slice: [Fill in the release slice from B1]

THE SYSTEM SHALL [Fill in.]

#### AC-001a [Fill in a short name]
Given [Fill in.]
When [Fill in.]
Then [Fill in.]
Verify: test

## Fictional example

```
### REQ-014 Export only reviewed rows
Traces to: CLM-001, ADR-0002
Priority: must
Slice: 1

WHEN a user exports an evidence table
THE SYSTEM SHALL include only rows that a named reviewer has marked as checked.

#### AC-014a Unchecked rows are left out
Given a table with 10 rows, of which 7 are marked as checked by a reviewer
When the user exports the table as CSV
Then the file has 7 data rows and a footer that says "3 rows not reviewed"
Verify: test (B8-fixtures/table-10-rows.json)
```
