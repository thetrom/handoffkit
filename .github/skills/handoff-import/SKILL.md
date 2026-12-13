---
name: handoff-import
description: Bring an existing glossary and folder of decision records (ADRs) into the handoff package in one pass, then collect the missing fields from the person in one batch. Use when a project already has a glossary, ADRs or decision notes in another format.
argument-hint: "[path to glossary] [path to ADR folder]"
---

# Import an existing glossary and decisions

The import script copies what exists and invents nothing. Fields the source does not give stay empty and show as "to do" in the check, so the package is usable at once.

## Steps

1. Ask for the glossary file and the decisions folder, if the person has not named them.
2. Run:
   ```sh
   python tools/handoff_import.py glossary <glossary file>
   python tools/handoff_import.py adr <decisions folder>
   ```
   The script reads `**Term**:` or `### Term` glossaries with `Avoid:` lines, and decision files named `NNNN-*.md` or `ADR-NNNN-*.md` with optional `Status:` and `Decided by:` lines. If a file has another format, convert that file by hand with `handoff-write`.

   Fill in the manifest's role lines first (`sender_lead`, `writer` and so on). A `Decided by: Dana (Dec 12, 2026)` line then becomes `decided_by: sender-lead` and `decided_on: 2026-12-12` when the manifest says `sender_lead: Dana`. The record never holds the name. Text before the first heading of the glossary (often the one-line product description) goes under `## About` in B2.

   New records get `working: sender`. Pass `--working receiver` (or both, none) when the other side runs the import. A `working` value already in a replaced file is kept.
3. The script prints a table of fields it could not fill: a decider the manifest does not map to a role, sometimes the date, and whether the receiving team may change the decision without asking (set to "needs sign-off" until a person says otherwise). If the decider is unmapped, propose the role, have the person add the manifest line, and run the import again with `--force`.
4. Show the person that table **once**, with your proposed answer in each cell where the sources support one. Ask them to correct or confirm the table in one reply.
5. Write their answers into the front matter. Leave anything they skip empty. If several decisions share the same gap, add one Q-### to C1 that covers all of them, with a default.
6. Imported glossaries and decisions are records, not research sources. Do not add them to `research/sources.md` and do not extract findings from them.
7. Run `python tools/handoff_check.py`. Glossary warnings (S1) often show words that are fine outside their own term, such as "agent". Propose an `Allow:` line in B2 for those, and let the person accept it.

## Stop and show the person

- How many terms and decisions were imported.
- The fields still empty.
- The `Allow:` words you propose.
