---
name: handoff-start
description: Create a new handoff package in handoff/ from the kit templates and fill in the manifest. Use when someone starts a handoff for a product, or asks to set up the handoff folder.
argument-hint: "[product name]"
---

# Start a handoff package

Use this in a product repository made from the kit. Do not use it in the kit repository itself (there, `handoff/` stays empty).

## Steps

1. Check that `handoff/manifest.yaml` does not exist yet. If it does, stop and suggest `handoff-check` instead.
2. Ask the person these questions in **one short list**, with a proposed answer for each where the repository or sources suggest one. If no person is present, use the proposed answers, add a Q-### for each one to C1 after step 3, and continue:
   - The product or capability name.
   - Are they the sender (built the prototype) or the receiver (will build production)?
   - The sender team and lead, and who works for them (for example "Hector and his agents"). The receiver team and lead, if known, and who works for them. Leave blank if not known.
   - Has the receiver already started? If so, when, and on which records (for example "Team Foo started planning B1")? This sets `handoff_state: in-motion` and `working` on those records.
   - Which side do you act for in this session: sender or receiver?
   - The stage: design (no code yet), prototype, validated, or production.
   - Is this new work, or a project already under way with material spread across email, chat, drives and tickets?
   - Is there an existing glossary or folder of decision records to bring in?
3. Copy everything in `templates/` into `handoff/`. Keep the folder layout.
4. In each copied record, delete the `## Fictional example` section and everything under it. The examples stay in `templates/` for reference.
5. Fill in `handoff/manifest.yaml`:
   - `product`, `stage`, team, lead and members from step 2.
   - `handoff_state`: `not-started` if only the sender works, `in-motion` if the receiver has already started. `receiver_started_on` and a one-line `state_note` when it is in motion.
   - `template_version`: the newest version in `CHANGELOG.md`.
   - `template_copied_on`: today's date (YYYY-MM-DD).
   - Leave every `gate_*` line empty.
6. Set `working` on each record: the sender for the records the sender is writing, the receiver for the records the receiver has started, both where both are working. Leave it empty for records nobody has started.
7. At the design stage, set A1, A2, A4 and A5 to `status: not-yet` with `reason: No prototype yet (design stage).` The check skips them, and the progress table shows them as "not yet".
8. Fill in `handoff/README.md`: the product name and the one-sentence "What this is". Take it from the sources if one says it plainly. Otherwise ask the person, and leave the placeholder until they answer.
9. If there is an existing glossary or folder of decisions, run `handoff-import` now.
10. Run `python tools/handoff_check.py` and show the progress table. Every record starts as `draft`, so gaps show as TO DO and the run passes.

## Stop and show the person

- The list of files created.
- The record table from the check.
- The next step: for a project already under way or at the design stage with scattered notes, start with `handoff-research` (inventory the sources first). For a new prototype, write `A3-value.md` and `evidence.md` first (use `handoff-write`). Research files that stay unused can be deleted. For a receiver joining late, read Part A, then use `handoff-grill` on Part A.
