---
id: B5
title: Quality requirements
part: B
owner_side: both
working:
status: draft
owner:
reviewed_by:
reviewed_on:
updated:
---

# B5. Quality requirements

> **Purpose.** State the targets where production differs most from a prototype: security, privacy, data location, availability, speed, scale, audit, accessibility and running cost. Each target is a number or a pass/fail test.
>
> One heading per target: `### QR-### Short name`, with "Target:", "Verify:" and "Why:".

## Security and privacy

### QR-001 [Fill in a short name]
Target: [Fill in.]
Verify: [Fill in test, demo, inspection or analysis, and how.]
Why: [Fill in. Point to a CLM, ADR or EVD.]

## Data location and retention

[Fill in.]

## Availability and speed

[Fill in.]

## Scale

[Fill in.]

## Audit and compliance

[Fill in.]

## Running cost

[Fill in.]

## Fictional example

```
### QR-003 Customer papers stay in the customer's region
Target: No paper content is stored or processed outside the region the customer picks at setup.
Verify: inspection of the deployment and a test that rejects a cross-region write
Why: ADR-0003; customers in the trial named this as a buying condition (EVD-004)
```
