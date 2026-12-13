# Changelog

Product repositories record the kit version they started from in `handoff/manifest.yaml` (`template_version`). The `handoff-upgrade` skill reads this file to move a package to a newer version.

Version numbers: a major change (1.0 to 2.0) changes file names, IDs or required fields, so existing packages need edits. A minor change (1.0 to 1.1) adds optional sections, rules that only warn, or new skills. A patch (1.0.0 to 1.0.1) fixes wording.

## 0.2.0 (2026-12-13)

Roles instead of names, and fixes from the second dry run. Minor version: new rules only warn, and existing packages work unchanged.

- **Roles, not names.** Records name a role (sender-lead, sender-team, writer, receiver-lead, receiver-team, or a custom `role_<name>` from the manifest) in `owner`, `reviewed_by`, `decided_by`, and the Owner, Confirmed by and Decided by fields. The manifest maps each role to a person once, so a change of person is a one-line edit. New warnings N1 (a record names a mapped person) and N2 (a value is not a role). Gate sign-offs stay by name. New manifest line `writer:`.
- **Gate A at the design stage.** With `stage: design`, records set to `not-yet` with a reason count as done, so gate A can be signed for a design.
- **Import reads "Decided by".** `tools/handoff_import.py adr` fills `decided_by` with the role the manifest maps to the named person, and `decided_on` from a date in that line. Unmapped names are listed, never written into the record. Imports set `working` (`--working`, default sender) and keep a value already in a replaced file. The glossary's opening description goes under `## About` instead of guidance lines.
- **Batch confirm.** One line in findings.md, "Confirmed: FND-001 to FND-024 except FND-007 by sender-lead, 2026-12-13", confirms many findings at once.
- **Drift reads the files.** H10 compares a source file's (or folder's) last change with "Read on", which may include a time. It falls back to the source's Date.
- **Quieter glossary check (S1).** Skips a word inside a longer glossary term, lines under "considered" or "rejected" options headings, B2 and C1.
- **Smaller fixes.** Template entries still headed "[Fill in" are not counted. Older drafts marked "Version of" don't count as unread. "Due: not set" is allowed. H9 skips receiver records while no receiver is named. "Maps to" accepts file names such as evidence or snapshot. "Checked on" may carry a note after the date.
- **Agent rules.** An unattended run may draft several records, left as draft and reported in one list. The product's own style guide wins over the kit's. Imported glossaries and decision records are records, not research sources. handoff-start runs the import before it sets `working`.

## 0.1.0 (2026-12-12)

First version.

- Handoffs already in motion: `handoff_state` (not-started, in-motion, receiver-owns, done), team members and `receiver_started_on` in the manifest, and `working` on each record. Agents learn which side they act for at the start, treat unsigned gates as expected while in motion, and report contradictions once (W1, W2).
- Works at any stage. `stage` in the manifest (design, prototype, validated, production). Record status `not-yet` with a reason, skipped by the check until a gate. Agents ask in one batch with proposed answers and turn unanswered items into open questions with defaults.
- `tools/handoff_import.py` and the `handoff-import` skill: one-pass import of an existing glossary and decision records. Missing fields stay empty and are listed in one table.
- Research intake (part R) for projects already under way: source inventory, findings, decision timeline, conflicts and an "as of" snapshot, with the `handoff-research` skill. Records use only findings a person confirmed as current.
- Part A (Proof): A1 Code, A2 Demo, A3 Value proposition, A4 Instructions, A5 Customer validation, based on the CDVIC format. Adds `prfaq.md`, `evidence.md` and `research/`.
- Part B (Build spec): B1 Scope, B2 Glossary, B3 Decisions (ADRs), B4 Requirements (EARS plus Given / When / Then), B5 Quality requirements, B6 Design notes, B7 UX, B8 Test fixtures.
- Part C (Transfer): C1 Open questions, C2 Risks, C3 Working agreement, C4 Transfer acceptance.
- `tools/handoff_check.py` with the rules in QUALITY-BAR.md. It runs at any stage: gaps in `draft` records are reported as "to do" and do not fail; gaps in `ready` records are errors. A progress table shows each part's ready count and gate state. `--gate A|B|C` checks whether a gate can be signed.
- Skills for GitHub Copilot: handoff-start, handoff-research, handoff-import, handoff-write, handoff-check, handoff-grill, handoff-trace, handoff-style, handoff-upgrade.
- Custom agent: handoff-reviewer (read-only).
