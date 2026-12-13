# [Product name] handoff package

> This is the front page of the package. Keep it to one screen. Copy it into `handoff/README.md` and fill it in.

**What this is:** [Fill in. One sentence: what was built, for whom, and what the receiving team is asked to build.]

**Status:** see `manifest.yaml` for the gates, and run `python tools/handoff_check.py` for the current scorecard.

## Who owns what

| Part | Question it answers | Written by | Signed by |
| --- | --- | --- | --- |
| R. Research | What do the existing sources say? (projects already under way) | Sender | Feeds gate A |
| A. Proof | Is it worth building? | Sender (the prototype builder) | Sender lead (gate A) |
| B. Build spec | What exactly do we build? | Both sides. The receiver lead holds the pen. | Both leads (gate B) |
| C. Transfer | Can the new team run with it? | Receiver | Receiver lead (gate C) |

## Reading order

1. `A3-value.md` and `prfaq.md`: the customer, the problem and the claims.
2. `A2-demo.md`: what the prototype does today.
3. `B1-scope.md`, `B2-glossary.md`, `B3-decisions/`: what we build, the words we use, and why.
4. `B4-requirements.md` and `B5-quality.md`: what "done" means.
5. `C1-open-questions.md`: what is still open, and the default to use meanwhile.

## IDs used in this package

| Prefix | Meaning | Lives in |
| --- | --- | --- |
| CLM-### | Value claim | A3-value.md |
| EVD-### | Evidence (fact, source, date checked) | evidence.md |
| RUN-### | Demo or test run | A1-code.md, A2-demo.md, A5-validation.md |
| REQ-### | Requirement | B4-requirements.md |
| AC-###a | Acceptance criterion of REQ-### | B4-requirements.md |
| QR-### | Quality requirement (security, scale, cost) | B5-quality.md |
| ADR-#### | Decision record | B3-decisions/ |
| Q-### | Open question | C1-open-questions.md |
| RSK-### | Risk, known defect or technical debt | C2-risks.md |
| SRC-### | Source (email, chat, document, ticket, meeting) | research/sources.md |
| FND-### | Research finding, with date, context and status | research/findings.md |
| CON-### | Conflict between findings, for a person to settle | research/conflicts.md |
