---
name: handoff-trace
description: Build the chain from customer claim to requirement to acceptance test for a handoff package and list every break in it. Use when someone asks for traceability, coverage, or whether every claim is built and tested.
---

# Trace claims to requirements to tests

## Steps

1. Run `python tools/handoff_check.py --json` and note rules T1, I2, R1 and R3.
2. Read `A3-value.md` (CLM), `evidence.md` (EVD), `B4-requirements.md` (REQ, AC) and `B5-quality.md` (QR).
3. Build one table:

| Claim | Status | Evidence | Requirements | Acceptance criteria | Verify methods |
| --- | --- | --- | --- | --- | --- |

   One row per CLM. Then one row per REQ that traces to no claim (mark it "operational" or "orphan").

4. List the breaks:
   - Claims with no requirement (the product would not deliver the value).
   - Requirements with no claim and not marked operational (scope creep).
   - Requirements with no AC, or ACs with no verify method.
   - Rejected claims that still have requirements.
   - ACs whose fixture file does not exist in `B8-fixtures/`.

## Stop and show the person

Show the table and the list of breaks. Offer to save the table as `handoff/trace.md`. Do not change any requirement or claim in this skill. Offer `handoff-write` for the record that needs the fix.
