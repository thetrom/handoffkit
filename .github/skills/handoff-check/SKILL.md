---
name: handoff-check
description: Run the handoff quality check at any stage and report progress and what is missing, most serious first. Use when someone asks for status, progress, what is missing, or whether a gate can be signed.
argument-hint: "[optional gate: A, B or C]"
---

# Check a handoff package

## Steps

The package does not need to be complete. Records in `draft` show their gaps as TO DO. Only `ready` records, or a gate the person names, are held to the full bar.

1. Run `python tools/handoff_check.py --json`. If the person asks about a gate, add `--gate A` (or B, or C). In the kit repository, use `--templates` instead.
2. Also run the same command without `--json` to get the progress table and the record table.
3. Read `QUALITY-BAR.md` for what each rule means.

## Report to the person

1. **Progress:** for each part, records ready out of total, items to do, and the gate state (signed, can be signed, not yet).
2. **Next steps for the records in progress:** the three records closest to `ready` and what each still needs.
3. **Errors first**, grouped by record. Errors only come from `ready` records, signed gates, or `--gate`. For each: what is wrong in plain words, and the fix. Example: "REQ-004 has no acceptance criteria. Add an AC-004a in Given / When / Then form."
4. **To do items**, grouped by record, with a count. Name the few that block the most other work (for example a missing glossary term or an open question that blocks requirements).
5. **Warnings**, grouped by rule, with a count. List the few that matter most.
6. **What the script cannot check:** remind the person of the questions under "What a person checks" in `QUALITY-BAR.md` for the next gate.

Do not fix anything in this skill. Offer to run `handoff-write` on the record with the most errors.
