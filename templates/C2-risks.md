---
id: C2
title: Risks, defects and technical debt
part: C
owner_side: receiver
working:
status: draft
owner:
reviewed_by:
reviewed_on:
updated:
---

# C2. Risks, defects and technical debt

> **Purpose.** List what could go wrong, what is known to be broken, and the shortcuts taken in the prototype. Include the "rabbit holes": details that look small but can take weeks. The sender seeds this from A1 and A5. The receiving team owns it.

### RSK-001 [Fill in the risk in one sentence]
Kind: [risk, defect, debt or rabbit hole]
Impact: [Fill in what happens if it is not handled]
Owner: [Fill in a role, such as receiver-lead]
Next step: [Fill in.]
Related: [Fill in IDs]

## Fictional example

```
### RSK-001 The model sometimes states inferences the paper does not support
Kind: defect
Impact: 2 of 6 trial drafts failed the quality bar (EVD-002)
Owner: ml-lead (the manifest has "role_ml_lead: <person>")
Next step: Add a check that every row quotes its source passage; repeat the trial
Related: CLM-001, REQ-014
```
