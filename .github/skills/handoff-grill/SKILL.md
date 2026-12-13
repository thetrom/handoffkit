---
name: handoff-grill
description: Ask hard questions about one part of a handoff package, one at a time, and record the answers as decisions or open questions. Use in a handoff meeting, before signing a gate, or when someone says grill, stress-test or challenge the package.
argument-hint: "[part or record, for example A3 or B]"
---

# Grill one part of the package

The goal is to find what a receiving team or an agent would have to guess. Each answer becomes a decision (ADR), an update to a record, or an open question (Q-###).

## Steps

1. Ask which part or record to grill, and who is in the room (sender, receiver, or both).
2. Read that part, plus `B2-glossary.md`, `B3-decisions/` and `C1-open-questions.md`.
3. Make a private list of the weakest points. Look for:
   - Claims with thin evidence, or evidence older than six months.
   - Terms used two ways, or not in the glossary.
   - Requirements a developer could build two different ways.
   - Missing failure cases: what happens when input is bad, a system is down, a user is not allowed.
   - Non-goals that nobody wrote down.
   - Decisions with no "considered options".
   - Quality targets with no number.
4. Ask **one question at a time**, hardest first. Give your own recommended answer when you have one, so the person can just agree or correct.
5. After each answer, say where it goes and write it there:
   - A decision: new or updated ADR (ask who decided and whether the receiver may change it).
   - A fact or clarification: the record it belongs to.
   - Not answerable now: a Q-### in C1 with owner, due date and default.
6. Stop after 10 questions or when the person says stop.

## Stop and show the person

- The decisions recorded, with their ADR IDs.
- The records changed.
- The open questions added.
- The weak points you did not get to.
