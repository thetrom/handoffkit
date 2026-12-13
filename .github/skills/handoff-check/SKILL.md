---
name: handoff-check
description: Run the handoff quality check and explain what is missing, most serious first. Use when someone asks whether the package is ready, what is missing, or for a status or scorecard.
---

# Check a handoff package

## Steps

1. Run `python tools/handoff_check.py --json`. In the kit repository, add `--templates`.
2. Also run `python tools/handoff_check.py` to get the record table.
3. Read `QUALITY-BAR.md` for what each rule means.

## Report to the person

1. **The record table:** each record, its part, its status, error and warning counts.
2. **Gate readiness:** for each gate (A, B, C), say whether it could be signed. A gate needs zero errors and every record in its parts set to `ready` by a person.
3. **Errors first**, grouped by record. For each: what is wrong in plain words, and the fix. Example: "REQ-004 has no acceptance criteria. Add an AC-004a in Given / When / Then form."
4. **Warnings**, grouped by rule, with a count. List the few that matter most.
5. **What the script cannot check:** remind the person of the questions under "What a person checks" in `QUALITY-BAR.md` for the next gate.

Do not fix anything in this skill. Offer to run `handoff-write` on the record with the most errors.
