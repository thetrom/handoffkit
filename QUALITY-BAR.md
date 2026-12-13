# Quality bar

This page says what "good enough to hand off" means. The check script (`tools/handoff_check.py`) tests the parts a program can test. A person reads for the rest.

## Use it at any stage

Run the check as often as you like, from the first empty copy to the final sign-off. It never needs the whole package to be in place.

- **Records you are still writing** (`draft` or `needs-revision`) get every check. A gap shows as **TO DO** and does not fail the run, so the pull request stays green while work goes on.
- **Records marked `ready`** are held to the full bar. A gap is an **ERROR** and fails the run.
- **Before you sign a gate**, run `python tools/handoff_check.py --gate A` (or B, or C). Every record in that gate's parts is then held to the full bar, and any record that is not `ready` is an error.

The report starts with a progress table: for each part, how many records are ready, how many items are still to do, and whether its gate is signed, can be signed, or not yet.

## What the check script tests

"Error or to do" means: an error in a `ready` record or under `--gate`, a to-do item in a record still being written.

| Rule | Severity | What it checks |
| --- | --- | --- |
| M1, M2 | error | `manifest.yaml` exists and names the product and the kit version |
| F1, F2 | error | Every record has front matter with id, title, part, owner_side and a valid status |
| F3 | error | A `ready` record has `reviewed_by` and `reviewed_on` |
| F5 | error or to do | The fictional example section is still in the file |
| P1 | error or to do | Template placeholders not filled in |
| P2 | warning | "TBD", "TODO" or "pending" with no Q-### on the same line |
| I1 | error | The same ID is used twice |
| I2 | error or to do | A reference points to an ID that does not exist |
| C1 | error or to do | A claim's status is not hypothesis, supported, narrowed or rejected |
| C2 | error or to do | A supported, narrowed or rejected claim cites no evidence |
| C3 | warning | A hypothesis has no evidence yet |
| E1, E2 | error or to do | Evidence has no source, or no "Checked on" date |
| R1 | error or to do | A requirement has no acceptance criteria |
| R2 | error or to do | An acceptance criterion has no valid verify method (test, demo, inspection, analysis) |
| R3 | error or to do | A requirement does not trace to a claim, decision or quality requirement, or say "operational" |
| R4, R5 | warning | A requirement has no SHALL statement, or a criterion is not in Given / When / Then form |
| Q1 | error or to do | A question has no owner, due date, default or valid status |
| Q2 | error or to do | A quality requirement has no target or verify method |
| K1 | error or to do | A risk has no owner, impact or next step |
| D1 | error or to do | A decision record has no status, decider, date, or "receiver may change" value |
| T1 | warning | A claim has no requirement that delivers it |
| S1 | warning | A file uses a word the glossary says to avoid |
| H1 | error or to do | A source has no location, type, author, valid date, or "Read" value |
| H2 | error or to do | A finding has no valid kind, single source, source date, status, context, "why it matters" or "maps to", or maps to a record that does not exist |
| H3 | error or to do | A replaced finding does not name what replaced it |
| H4 | error or to do | A conflict names fewer than two findings, or is resolved with no decision and decider |
| H5 | error or to do | A conflict is still open |
| H6 | warning | A current finding has no "Confirmed by" yet |
| H7 | error or to do | A record uses a finding that is not confirmed as current |
| H8 | error or to do | The snapshot has no `as_of` date |
| H9 | warning | Records that no finding supports (add a Q-### for each one research should fill) |
| G1, G2 | error | A gate is partly signed, or signed while its records are not `ready` |
| G3 | error | Under `--gate`, a record in the gate's parts is not `ready` |

A gate can be signed only when `--gate` reports zero errors. Warnings are allowed, but the signer should read each one.

## What a person checks

Before signing a gate, the signer reads every record in the parts the gate covers and answers yes to each question below.

**Gate A (Proof, signed by the sender lead).** When the package has a `research/` part, gate A also covers it.
- Is every source on the list, including the ones nobody could open?
- Did a person confirm the status of every finding the records use?
- Could a reviewer who was not in the room repeat the demo?
- Does each claim's status match the evidence, including bad results?
- Would you say these claims to a customer?

**Gate B (Build spec, signed by both leads)**
- Could a new developer, or a fresh agent session, build slice 1 from this package alone?
- Is every non-goal one that someone might reasonably have wanted?
- Is every "needs sign-off" decision one that both leads agree with?
- Is the budget realistic for slice 1?

**Gate C (Transfer, signed by the receiver lead)**
- Did every check in C4 pass, or does each failure have an owner and a date?
- Does the receiving team know who to ask and how fast they will hear back?
