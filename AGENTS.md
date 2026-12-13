# AGENTS.md

Rules for any coding agent (and any person) working in this repository.

## What this repository is

The handoff kit: templates, skills and a check script for handing a validated prototype to the team that builds the production version. The receiving team may be people or a team of agents.

There are two kinds of repository:

- **The kit repository** (`templates/` is filled in, `handoff/` is empty). Change templates, skills and the check here. Never put product content here.
- **A product repository** made from the kit. The package lives in `handoff/`. `handoff/manifest.yaml` records which kit version it came from.

## Who owns what

| Part | Files | Writes it | Signs it |
| --- | --- | --- | --- |
| R. Research | `research/` (sources, findings, timeline, conflicts, snapshot) | Sender | Feeds gate A |
| A. Proof | `A1`..`A5`, `prfaq.md`, `evidence.md` | Sender | Sender lead |
| B. Build spec | `B1`..`B8` | Both sides. The receiver lead holds the pen. | Both leads |
| C. Transfer | `C1`..`C4` | Receiver (C1 is shared) | Receiver lead |

Each file's front matter has `owner_side`. Before you edit a file, ask the person which side they are on. Do not edit a file owned by the other side. Add a question to `C1-open-questions.md` instead.

## Rules for agents

1. **Never set `status: ready`.** Only a person does that, and they add `reviewed_by` and `reviewed_on`. Never fill in a `gate_*` line in the manifest.
2. **Work on one record at a time.** After each record, stop. Show the person what you changed and what is still missing, and wait for them to read it.
3. **Do not guess.** When you do not know something, ask the person. If they do not know either, add a `Q-###` to C1 with an owner, a due date and a default.
4. **Do not invent evidence.** Every fact needs an `EVD-###` entry with a source and the date it was checked. Use current sources, not memory.
5. **Use stable IDs and never reuse one.** Prefixes: CLM, EVD, RUN, REQ, AC (`AC-###a`), QR, ADR (`ADR-####`), Q, RSK, and for research SRC, FND, CON.
6. **Use glossary terms only.** `handoff/B2-glossary.md` lists each term and the words to avoid.
7. **Keep guidance and examples out of finished records.** Lines that start with `>` are template guidance. Delete the "Fictional example" section once a record has real content.
8. **Use only confirmed research.** A record may use a finding (FND-###) only when its status is "current" and a person has filled in "Confirmed by". Never mark a finding current or replaced yourself, and never settle a conflict. Never invent a link between findings or between a finding and a record.

## Writing style

Follow `.github/skills/handoff-style/style-guide.md`. In short: say who does what, use active voice, write one idea per sentence, and put a number or a source behind every claim.

## Commands

```sh
python tools/handoff_check.py              # progress report for handoff/ (any stage)
python tools/handoff_check.py --gate A     # could gate A be signed now? (A, B or C)
python tools/handoff_check.py --templates  # check templates/ (kit repo)
python tools/handoff_check.py --json       # findings as JSON
python -m unittest discover -s tools/tests # tests for the check script
```

Python 3.9 or later. No extra packages.

The check works at every stage. Gaps in records that are still `draft` show as TO DO and do not fail. Gaps in `ready` records, or in any record under `--gate`, are errors.

## Skills

| Skill | Use it to |
| --- | --- |
| `handoff-start` | Create the package in a product repository |
| `handoff-research` | Gather and sort material from many sources for a project already under way |
| `handoff-write` | Draft or improve one record |
| `handoff-check` | Run the check and explain the gaps |
| `handoff-grill` | Ask hard questions about one part and record the answers |
| `handoff-trace` | Show the chain from claim to requirement to test |
| `handoff-style` | Rewrite text to the style guide |
| `handoff-upgrade` | Move a package to a newer kit version |
