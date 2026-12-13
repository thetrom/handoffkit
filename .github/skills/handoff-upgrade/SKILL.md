---
name: handoff-upgrade
description: Move a product's handoff package to a newer version of the handoff kit. Use when someone asks to update, upgrade or sync the kit, templates, skills or check script.
argument-hint: "[target version, default latest]"
---

# Upgrade to a newer kit version

## Steps

1. Read `template_source` and `template_version` from `handoff/manifest.yaml`.
2. Get the newer kit version: fetch the kit repository at `template_source` (the latest release tag, or the version the person names). Read its `CHANGELOG.md`.
3. List every change between the two versions. Mark each one:
   - **Kit file:** `templates/`, `.github/skills/`, `.github/agents/`, `tools/`, `QUALITY-BAR.md`, `AGENTS.md`, `CHANGELOG.md`. These can be replaced.
   - **Package change needed:** a major version can rename files, add required fields or change IDs. These need edits in `handoff/`.
4. Show the person the list and ask before you change anything.
5. On a new branch:
   - Replace the kit files with the new version. If the product repository changed a kit file on purpose (for example AGENTS.md), show the difference and ask.
   - Make the package changes the changelog requires. Never rewrite the content a person wrote. Only rename, move, or add empty fields and sections.
   - Update `template_version` and add a line to `handoff/README.md` that says what changed and when.
6. Run `python tools/handoff_check.py` and the tests.
7. Open a pull request with the change list, so the owners of each part review it.

## Stop and show the person

- The versions (from and to).
- The changes made, and any that need a person to write content.
- New check findings caused by new rules.
