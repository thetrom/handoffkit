---
name: handoff-start
description: Create a new handoff package in handoff/ from the kit templates and fill in the manifest. Use when someone starts a handoff for a product, or asks to set up the handoff folder.
argument-hint: "[product name]"
---

# Start a handoff package

Use this in a product repository made from the kit. Do not use it in the kit repository itself (there, `handoff/` stays empty).

## Steps

1. Check that `handoff/manifest.yaml` does not exist yet. If it does, stop and suggest `handoff-check` instead.
2. Ask the person, one question at a time:
   - The product or capability name.
   - Are they the sender (built the prototype) or the receiver (will build production)?
   - The sender team and lead. The receiver team and lead, if known. Leave blank if not.
   - Is this a new prototype, or a project already under way with material spread across email, chat, drives and tickets?
3. Copy everything in `templates/` into `handoff/`. Keep the folder layout.
4. In each copied record, delete the `## Fictional example` section and everything under it. The examples stay in `templates/` for reference.
5. Fill in `handoff/manifest.yaml`:
   - `product`, team and lead names from step 2.
   - `template_version`: the newest version in `CHANGELOG.md`.
   - `template_copied_on`: today's date (YYYY-MM-DD).
   - Leave every `gate_*` line empty.
6. Fill in `handoff/README.md`: the product name and the one-sentence "What this is". Ask the person for that sentence. Do not write it for them.
7. Run `python tools/handoff_check.py` and show the progress table. Every record starts as `draft`, so gaps show as TO DO and the run passes.

## Stop and show the person

- The list of files created.
- The record table from the check.
- The next step: for a project already under way, start with `handoff-research` (inventory the sources first). For a new prototype, write `A3-value.md` and `evidence.md` first (use `handoff-write`). Research files that stay unused can be deleted. For a receiver joining late, read Part A, then use `handoff-grill` on Part A.
