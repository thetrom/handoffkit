---
name: handoff-write
description: Draft or improve one record of a handoff package (A1 to C4, prfaq, evidence, an ADR) from its template and the person's sources. Use when someone asks to write, fill in, draft or update a handoff record.
argument-hint: "[record, for example A3 or B4]"
---

# Write one handoff record

Write **one record per run**. The person reads it before the next one starts. In an unattended run (scheduled, or the person said "carry on without me"), you may draft several records: leave each `draft`, and end with one list of every record you changed.

## Before you write

1. Read `AGENTS.md`, the record's template in `templates/`, and its fictional example.
2. Read the record's front matter and `handoff/manifest.yaml`. Know which side you act for (see "Who you are working for" in AGENTS.md). Edit the record only if your side is its `owner_side` or is named in `working`. Otherwise stop and offer to add a Q-### to `C1-open-questions.md`. When `handoff_state` is `in-motion`, the other side may already be working in nearby records. Read their latest changes first, and do not undo them.
3. Read what the record depends on:
   - A3 depends on `evidence.md` and A5.
   - B1 depends on A1 (keep, rewrite or drop table) and A3.
   - B4 depends on B1, B2, B3, A3 and B5.
   - C2 starts from A1 limits and A5 squad response.
4. If `handoff/research/findings.md` has findings, use only those with "Status: current" and a "Confirmed by" entry. Put each fact you use into `evidence.md` with "From: FND-###". Otherwise ask the person for their sources (notes, documents, data, mockups) and put copies in `handoff/research/raw/` where allowed. For many scattered sources, suggest `handoff-research` first.

## While you write

- Fill each section under its heading. Keep the `>` guidance lines; the person deletes them when done.
- When you do not know something, collect it. Ask all the questions for this record in **one short list**, each with a proposed answer from the sources. Do not stop the draft to wait for each answer.
- Anything the person does not answer, or that has no person to answer it, becomes a `Q-###` in C1 with owner, due date, your proposed answer as the default, and what it blocks. Write the default into the record and point to the Q-###.
- If the record cannot be written yet (for example A2 with no prototype), set `status: not-yet` with a one-line `reason`, and say so. Do not fill it with invented content.
- Every fact needs an `EVD-###` in `evidence.md` with a source and a "Checked on" date. Use current sources. Do not rely on memory for facts.
- Use only glossary terms from `B2-glossary.md`. If you need a new term, propose it to the person and add it to B2.
- Follow `.github/skills/handoff-style/style-guide.md`.
- Use the next free ID for each prefix. Never reuse an ID.
- Name roles, not people, in `owner`, `decided_by` and the Owner, Confirmed by and Decided by fields: `sender-lead`, `writer`, `receiver-lead`, or a `role_<name>` from the manifest. Names live only in the manifest. If no role fits, ask once and propose a `role_<name>` line.
- A question with no date yet takes `Due: not set`.
- Update `updated:` in the front matter to today's date. Leave `status` as it is unless the person tells you to change it. Never set `ready`.

## Record-specific rules

- **A3 claims:** status is hypothesis until A5 shows a result. Do not count the same trial twice.
- **B3 decisions:** copy `ADR-0000-template.md` to `ADR-####-short-name.md`. Ask which role decided, when, and whether the receiving team may change it without asking.
- **B4 requirements:** EARS form for each REQ. At least one Given / When / Then AC with a verify method. "Traces to" a CLM, ADR or QR, or "operational".
- **B5 quality:** every target is a number or a pass/fail test.

## Stop and show the person

1. A short summary of what you wrote, section by section.
2. Questions you asked and the Q-### items you added.
3. Claims or facts with no evidence yet.
4. The check result for this file: run `python tools/handoff_check.py` and show only the lines for this record.
5. Ask them to read the record. Do not start the next record until they say so.
