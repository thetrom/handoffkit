---
id: A3
title: Value proposition
part: A
owner_side: sender
working:
status: draft
owner:
reviewed_by:
reviewed_on:
updated:
---

# A3. Value proposition

> **Purpose.** Explain the value being tested and the evidence behind each claim. Before the customer trial, write the claims as hypotheses with an evaluation plan. After the trial, update each claim to supported, narrowed or rejected. Do not count the same trial twice.
>
> The customer story lives in `prfaq.md`. This file holds the claims, one per heading, so requirements and tests can point to them.

**Capability, version and bounded scope:** [Fill in.]

## User and problem

> Who needs this, what is their task, what is hard today. Add a short user story.

[Fill in.]

## Alternatives and benefit

> Describe the current method or baseline, and the proposed advantage. Say where the value may carry over to other users and where it depends on context.

[Fill in.]

## Claims

> One heading per claim. Status is one of: hypothesis, supported, narrowed, rejected. A supported, narrowed or rejected claim must cite EVD-### items from evidence.md. Copy this block for each claim.

### CLM-001 [Fill in the claim in one sentence]
Status: hypothesis
Evidence:
Measure: [Fill in. The number or observation that would support or reject it.]
Notes: [Fill in. Limits and what is still unknown.]

## Validation plan

> Name participants, representative tasks, version, baseline, measures, success criteria, domain reviewer, help given, and what result would reject each claim. Include quality, time, cost and trust measures where they matter.

[Fill in.]

## After validation

> Summarize the findings from A5. Update each CLM status above. State what this means for the product.

[Fill in after the trial.]

## Completion check

- [ ] Before validation: each claim is testable, and known evidence is separate from unknowns.
- [ ] After validation: claim status matches observed results, including bad results.
- [ ] The recommendation follows the evidence. A favorable conclusion is not required.

## Fictional example

**Illustration only.**

```
### CLM-001 Researchers prepare evidence tables faster with no loss of citation accuracy
Status: narrowed
Evidence: EVD-001, EVD-002
Measure: Median minutes per table including review; unsupported claims in accepted tables
Notes: Median 30 min manual vs 24 min with C-01. Only 4 of 6 drafts met the quality bar.
Narrowed to "assisted drafting". The speed claim is not supported at equal quality.
```
