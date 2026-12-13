# AGENTS.md

Rules for any coding agent (and any person) working in this repository.

## What this repository is

The handoff kit: templates, skills and a check script for handing a product to the team that builds the production version. The product can be at any stage, from design notes to a validated prototype. The receiving team may be people or a team of agents.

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

Each file's front matter has `owner_side` (who owns it in the end) and `working` (who is working on it now: sender, receiver, both or none). They can differ. For example, the receiver may start planning B1 before gate A is signed.

## Who you are working for

At the start of a session, find out which side you act for: the sender or the receiver. The person tells you, or the prompt says so (for example "I am the sender lead" or "You work for Team Foo, the receiver"). Ask once if neither says. Never work it out from file contents.

- Edit a record only when your side is its `owner_side` or is named in `working`.
- For any other record, add a question to `C1-open-questions.md`, or propose the change to the person.
- When you start work on a record, you may propose adding your side to `working`. A person confirms.

## Roles, not names

Records name roles, never people: `sender-lead`, `sender-team`, `writer`, `receiver-lead`, `receiver-team`, or a custom role the manifest adds with `role_<name>: person`. This covers `owner`, `reviewed_by`, `decided_by`, and the Owner, Confirmed by and Decided by fields in items. The manifest says once which person fills each role. When a person changes, edit one manifest line; no record changes.

The gate lines in the manifest are the one place a person signs by name. The check warns (N1) when a record names a person the manifest maps, and (N2) when a value is not a known role.

When a source names a person ("Decided by: Dana"), write the role the manifest maps to that person. If the manifest maps no role to them, leave the field empty and ask once, in your batch of questions.

## Where the handoff stands

`handoff/manifest.yaml` declares the teams and the state. A person sets these. Agents read them and do not change them.

| `handoff_state` | Means | What agents do |
| --- | --- | --- |
| `not-started` | Only the sender is working | Normal sender work |
| `in-motion` | Both teams are working before every gate is signed | Treat unsigned gates as expected. Do not ask why a gate is not signed, and do not stop work because of it. |
| `receiver-owns` | Gate B is signed. The receiver leads. | The sender answers questions and edits only Part A |
| `done` | Gate C is signed | Report only |

A gate matters only when a person asks to sign it, or someone runs `--gate`. Until then, report where things stand and do not treat missing sign-offs as a problem. Report a contradiction only once, as a fact: for example, the receiver is working on a record while the manifest says `not-started`.

## Rules for agents

1. **Never set `status: ready`.** Only a person does that, and they add `reviewed_by` and `reviewed_on`. Never fill in a `gate_*` line in the manifest.
2. **Write one record at a time.** After each record, stop. Show the person what you changed and what is still missing, and wait for them to read it. Imports and research steps may cover many items in one pass. In an unattended run (a scheduled run, or a person who said "carry on without me"), you may draft several records. Leave each one `draft` and end with one list of every record you changed, so the person reads them together.
3. **Start from what exists. Do not guess and do not invent.** Leave a field empty, or set a record to `not-yet` with a reason, rather than fill it with something no source supports.
4. **Ask few questions, in one batch.** Put your questions in one short list, each with a proposed answer from the sources. Anything the person does not answer becomes a `Q-###` in C1 with your proposed answer as its default, and you keep going. With no person present, write the Q-### items and continue.
5. **Do not invent evidence.** Every fact needs an `EVD-###` entry with a source and the date it was checked. Use current sources, not memory.
6. **Use stable IDs and never reuse one.** Prefixes: CLM, EVD, RUN, REQ, AC (`AC-###a`), QR, ADR (`ADR-####`), Q, RSK, and for research SRC, FND, CON.
7. **Use glossary terms only.** `handoff/B2-glossary.md` lists each term and the words to avoid.
8. **Keep guidance and examples out of finished records.** Lines that start with `>` are template guidance. Delete the "Fictional example" section once a record has real content.
9. **Use only confirmed research.** A record may use a finding (FND-###) only when its status is "current" and a person has filled in "Confirmed by". Never mark a finding current or replaced yourself, and never settle a conflict. Never invent a link between findings or between a finding and a record.

## Writing style

If the product repository has its own style guide, it wins. Otherwise follow `.github/skills/handoff-style/style-guide.md`. In short: say who does what, use active voice, write one idea per sentence, and put a number or a source behind every claim.

## Commands

```sh
python tools/handoff_check.py              # progress report for handoff/ (any stage)
python tools/handoff_check.py --gate A     # could gate A be signed now? (A, B or C)
python tools/handoff_check.py --templates  # check templates/ (kit repo)
python tools/handoff_import.py glossary FILE   # import an existing glossary into B2
python tools/handoff_import.py adr FOLDER      # import existing decision records into B3
python tools/handoff_check.py --json       # findings as JSON
python -m unittest discover -s tools/tests # tests for the check script
```

Python 3.9 or later. No extra packages.

Imported glossaries and decision records become records (B2, B3), not research sources. Do not list them in `research/sources.md` or extract findings from them again. Their content is checked like any other record.

The check works at every stage, and an agent can run it daily to catch drift. Records set to `not-yet` (with a reason) are skipped. Gaps in records that are still `draft` show as TO DO and do not fail. Gaps in `ready` records, or in any record under `--gate`, are errors.

## Stages

`handoff/manifest.yaml` has a `stage`: design, prototype, validated or production. At the design stage there is no code, demo or trial, so A1, A2, A4 and A5 start as `not-yet`. That is expected. At the design stage, a `not-yet` record with a reason also counts as done for gate A, so gate A can be signed for a design-stage package.

## Skills

| Skill | Use it to |
| --- | --- |
| `handoff-start` | Create the package in a product repository |
| `handoff-research` | Gather and sort material from many sources for a project already under way, and refresh it to catch drift |
| `handoff-import` | Bring an existing glossary and decision records in, in one pass |
| `handoff-write` | Draft or improve one record |
| `handoff-check` | Run the check and explain the gaps |
| `handoff-grill` | Ask hard questions about one part and record the answers |
| `handoff-trace` | Show the chain from claim to requirement to test |
| `handoff-style` | Rewrite text to the style guide |
| `handoff-upgrade` | Move a package to a newer kit version |
