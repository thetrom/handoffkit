# Changelog

Product repositories record the kit version they started from in `handoff/manifest.yaml` (`template_version`). The `handoff-upgrade` skill reads this file to move a package to a newer version.

Version numbers: a major change (1.0 to 2.0) changes file names, IDs or required fields, so existing packages need edits. A minor change (1.0 to 1.1) adds optional sections, rules that only warn, or new skills. A patch (1.0.0 to 1.0.1) fixes wording.

## 0.1.0 (2026-12-12)

First version.

- Research intake (part R) for projects already under way: source inventory, findings, decision timeline, conflicts and an "as of" snapshot, with the `handoff-research` skill. Records use only findings a person confirmed as current.
- Part A (Proof): A1 Code, A2 Demo, A3 Value proposition, A4 Instructions, A5 Customer validation, based on the CDVIC format. Adds `prfaq.md`, `evidence.md` and `research/`.
- Part B (Build spec): B1 Scope, B2 Glossary, B3 Decisions (ADRs), B4 Requirements (EARS plus Given / When / Then), B5 Quality requirements, B6 Design notes, B7 UX, B8 Test fixtures.
- Part C (Transfer): C1 Open questions, C2 Risks, C3 Working agreement, C4 Transfer acceptance.
- `tools/handoff_check.py` with the rules in QUALITY-BAR.md. It runs at any stage: gaps in `draft` records are reported as "to do" and do not fail; gaps in `ready` records are errors. A progress table shows each part's ready count and gate state. `--gate A|B|C` checks whether a gate can be signed.
- Skills for GitHub Copilot: handoff-start, handoff-research, handoff-write, handoff-check, handoff-grill, handoff-trace, handoff-style, handoff-upgrade.
- Custom agent: handoff-reviewer (read-only).
