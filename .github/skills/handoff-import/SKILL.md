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
   The script reads `**Term**:` or `### Term` glossaries with `Avoid:` lines, and decision files named `NNNN-*.md` or `ADR-NNNN-*.md`. If a file has another format, convert that file by hand with `handoff-write`.
3. The script prints a table of fields it could not fill: usually who decided, sometimes the date, and whether the receiving team may change the decision without asking (set to "needs sign-off" until a person says otherwise).
4. Show the person that table **once**, with your proposed answer in each cell where the sources support one. Ask them to correct or confirm the table in one reply.
5. Write their answers into the front matter. Leave anything they skip empty. If several decisions share the same gap, add one Q-### to C1 that covers all of them, with a default.
6. Run `python tools/handoff_check.py`. Glossary warnings (S1) often show words that are fine outside their own term, such as "agent". Propose an `Allow:` line in B2 for those, and let the person accept it.

## Stop and show the person

- How many terms and decisions were imported.
- The fields still empty.
- The `Allow:` words you propose.
