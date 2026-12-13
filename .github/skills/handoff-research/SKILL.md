---
name: handoff-research
description: Gather and sort material from many sources (email, chat, shared drives, tickets, meeting notes, documents) for a handoff of a project already under way. Use when someone wants to research, collect, inventory or make sense of existing project material before or while writing the handoff records.
argument-hint: "[step: inventory, extract, timeline, conflicts, map, snapshot]"
---

# Research intake for a handoff

Research produces **findings**, not prose. Findings stay in `handoff/research/`, apart from the handoff records. A record uses a finding only after a person confirms it is current.

The files fix the **shape of the output**: fields, statuses and IDs. They do not fix how you think. Read widely, follow what looks important, and use judgment about what a receiving team needs to know. Do not shorten a finding to fit a field, and do not force a link to fit a record.

## How to read

- **Read broadly.** Read each source in full when you can. When it is too long, say which parts you read in the source's "Read" field.
- **Write what you found, in your own words, with its context.** A good finding lets someone who never saw the source understand it and judge it. Keep exact numbers, names and dates.
- **Patterns across sources are findings too.** When the same thing is true of many sources (for example "none of the decision records names a decider"), write one finding with "Kind: observation" and list the sources.
- **Size findings by meaning, not by length.** One finding is one fact, decision, promise, requirement, risk, question or status. There is no minimum or maximum count. A short email may give one finding, and a planning document may give forty.
- **"Why it matters" is your judgment in one or two plain sentences.** Say what the receiving team should do or know differently because of it. If you cannot say why it matters, it may not be a finding.
- **"none" is a good answer for "Maps to".** Many true and useful findings fit no record. Keep them. They often become questions later.
- **Do not invent links.** Map a finding to a record, or connect two findings, only when the sources support it. When you suspect a link but the sources do not show it, write "possible link to FND-### (guess: reason)" in Context, and let a person decide.
- **Do not settle disagreements.** When two findings disagree, record both and open a conflict.
- **Do not treat old as wrong or new as right.** A later date usually wins, but only a person marks a finding "replaced" when the sources do not say so plainly.
- **Respect privacy.** Leave personal data, customer contacts and confidential terms out of findings unless the receiving team needs them and the person agrees. Do not copy restricted sources into `raw/`.

## Steps

Do one step per run, then stop and show the person. They read the output before the next step.

**1. Inventory** (`sources.md`). Ask the person for the list of sources and where each lives. Add any source you find referenced inside another source. For each, fill in location, type, author, date and "Read: no". Do not list an imported glossary or decision folder here: those are records already. For a series of drafts, add each draft and point older ones to the newest with "Version of". When you read a source later, set "Read on" to today. Draw no conclusions. Show the list, sorted by date, and point out duplicates, very old items, and sources you cannot open.

**2. Extract** (`findings.md`). Work through the sources a few at a time, oldest first, in the order the person agrees. For each source, write its findings and update "Read". Set "Status: unknown" unless the source itself says a finding is current or replaced. Leave "Confirmed by" empty. After each batch, show the findings and ask the person to confirm or correct their status. The person can confirm a whole batch in one line under the findings heading: "Confirmed: FND-001 to FND-024 except FND-007 by sender-lead, 2026-12-13". Propose that line with the exceptions you think need a closer look. Never add the line yourself.

**3. Timeline** (`timeline.md`). Put decisions, promises and status changes in date order. Where a later finding clearly overrides an earlier one, propose "replaced" for the earlier one and show the pair. Change the status only after the person agrees.

**4. Conflicts** (`conflicts.md`). List every disagreement the dates do not settle, as CON-### with the findings involved. Ask the person to decide each one. Record the decision, who decided and the date. Then mark the losing findings "replaced".

**5. Map** (`findings.md`, "Maps to"). Confirm the mapping of each current finding with the person. Run `python tools/handoff_check.py` and read rule H9: it lists records no finding supports. For each such record that the project should already have answers for, add a Q-### to `C1-open-questions.md` with an owner and a default.

**Refresh** (any time, or daily, to catch drift). Run `python tools/handoff_check.py` and read rule H10: sources changed after they were last read. When a Location is a file or folder in reach, H10 compares the file's own last change with "Read on", so an edited file shows up even if nobody updated its "Date". Ask the person for any new sources. Read only what is new or changed, add findings with "Status: unknown", and propose "replaced" for older findings the new material overrides. Do not rewrite findings a person already confirmed. Report what changed since the last run in a short list.

**Snapshot** (`snapshot.md`, for a project already under way). Write what has already been handed over and to whom, what is in flight, and what was promised, each with its findings. Set `as_of` to the date the snapshot describes.

## Using findings in records

When `handoff-write` drafts a record, it uses only findings with "Status: current" and a "Confirmed by" entry. A fact from a finding goes into `evidence.md` as an EVD-### with "From: FND-###". The check (rule H7) fails a ready record that uses an unconfirmed finding.

## Stop and show the person

After each step:
1. What you added or changed, by ID.
2. What you could not read or did not understand.
3. Findings that need the person's decision (status, conflicts, mapping).
4. Anything surprising: a promise nobody mentioned, a decision that was reversed, a source that contradicts the current plan.
