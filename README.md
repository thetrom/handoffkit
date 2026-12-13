# Handoff kit

A template for handing a product to the team that will build the production version. It works at any stage: design notes with no code yet, a prototype, a validated prototype, or a project already under way. The receiving team can be developers anywhere, or a team of coding agents. The kit works with GitHub Copilot in VS Code, the Copilot CLI and the Copilot cloud agent.

The kit gives you:

- **Templates** for a three-part package (`templates/`).
- **Skills** that help a person write each record, check it and fill the gaps (`.github/skills/`).
- **A check script** that tests the package against a quality bar on every pull request (`tools/handoff_check.py`, `QUALITY-BAR.md`).
- **Rules for agents** (`AGENTS.md`). The main rule: agents draft, people read and sign.

## The package

| Part | Question | Records | Written by |
| --- | --- | --- | --- |
| R. Research (optional) | What do the existing sources say? | Source inventory, findings, decision timeline, conflicts, "as of" snapshot | Sender |
| A. Proof | Is it worth building? | A1 Code, A2 Demo, A3 Value proposition, A4 Instructions, A5 Customer validation, PRFAQ, evidence bank | Sender (the prototype builder) |
| B. Build spec | What exactly do we build? | B1 Scope, B2 Glossary, B3 Decisions, B4 Requirements, B5 Quality, B6 Design, B7 UX, B8 Test fixtures | Both sides. The receiver lead holds the pen. |
| C. Transfer | Can the new team run with it? | C1 Open questions, C2 Risks, C3 Working agreement, C4 Transfer acceptance | Receiver |

Part A follows the CDVIC format (Code, Demo, Value proposition, Instructions, Customer validation). Parts B and C add what a build team needs: testable requirements, a glossary, decision records, quality targets, open questions with defaults, and a test of the handoff itself.

Every item has a stable ID (CLM, EVD, REQ, AC, QR, ADR, Q, RSK, RUN), so a customer claim can be traced to a requirement and then to a test.

## How to use it with the GitHub Copilot app

You need the [GitHub Copilot app](https://docs.github.com/en/copilot/get-started/quickstart-copilot-app), a Copilot plan, and Git.

1. **Make a repository for your product.** On GitHub, open this repository and click **Use this template**, then **Create a new repository**. Make it private if the handoff holds private material. (A fork of a public repository must stay public. A template copy can be private.) You can also clone the kit with `git clone` and push it to a new repository of your own.
2. **Add it to the Copilot app.** In the sidebar, click the add icon next to **Sessions**. Choose **Add GitHub repository** and pick your new repository. (**Clone repository** and **Open local folder** also work.)
3. **Start a session.** Click the add icon next to **Sessions**, pick your repository under "Start session in", and choose **Interactive** mode.
4. **Check that the skills loaded.** The app loads skills from `.github/skills/` in the repository. Click **Customize**, then **Skills**, and look for the `handoff-` skills. Type `/skills reload` if they are missing.
5. **Set up the package.** Ask: "Use the handoff-start skill to set up the handoff for <product>." Say which side you act for, for example "I am the sender." Answer the short list of questions it asks. Anything you skip becomes an open question with a default.
6. **Bring in what you have.** For an existing glossary or decision records, ask: "Use the handoff-import skill on <path>." For a project already under way, ask: "Use the handoff-research skill. Here are my sources: ..."
7. **See where you stand.** Ask: "Use the handoff-check skill." It runs `python tools/handoff_check.py` and explains the progress table. You can also run that command yourself in a terminal in the repository folder.
8. **Keep the changes.** Click **Changes** to see what the session wrote, then **Create PR**. Read each record before you merge it.

To use a custom agent, such as the read-only reviewer, type `/agent` in the prompt box and pick `handoff-reviewer`.

**In VS Code or the Copilot CLI** the same files work. Open the repository folder, open Copilot Chat in agent mode (or run `copilot` in the folder), and type `/handoff-start`. Skills show up as slash commands there.

## The steps in short

1. On GitHub, click **Use this template** to make a new repository for your product. (Forks of a public repository must stay public. A template copy can be private.)
2. Open the new repository in the Copilot app, in VS Code with GitHub Copilot, or in the Copilot CLI.
3. Run the `/handoff-start` skill. It copies the templates into `handoff/`, records the stage and the kit version in `handoff/manifest.yaml`, and imports an existing glossary and decision records if you have them (`/handoff-import`).
4. For a project already under way, run `/handoff-research` first. It lists every source, pulls out findings with their dates and context, marks what was replaced, lists conflicts for a person to settle, and maps findings to records. Records only use findings a person has confirmed.
5. Write the records with `/handoff-write`, one at a time. Read each one before you go on.
6. Run `/handoff-check` (or `python tools/handoff_check.py`) at any time to see progress and what is missing. Gaps in records you are still writing show as "to do" and do not fail the check.
7. Use `/handoff-grill` in the handoff meeting to find what a receiving team would have to guess.
8. Before signing a gate, run `python tools/handoff_check.py --gate A` (or B, or C). It holds that gate's records to the full bar. A person then signs the gate in `handoff/manifest.yaml`.

Start with what you have. Records you cannot write yet stay `not-yet` or `draft`, and the check lists what is left as "to do" without failing. Agents ask their questions in one short list with proposed answers. Anything nobody answers becomes an open question with a default, and the work goes on.

You can do all of this without an AI tool. The templates, the quality bar and the check script work on their own.

## No prototype yet?

Set `stage: design` in the manifest. A1 Code, A2 Demo, A4 Instructions and A5 Customer validation start as `not-yet`, with a reason. Write A3 (the value claims, as hypotheses), the PRFAQ, the glossary, the decisions and the open questions. Fill in Part A as the prototype and the trial happen.

## Handoffs already in motion

Often the receiver starts before anything is signed. You might start a prototype yourself, run out of time, and bring in Team Foo, who start planning while you finish Part A. Tell the kit this up front, in `/handoff-start` or directly in `handoff/manifest.yaml`:

```yaml
sender_lead: Dana
sender_members: Dana and their agents
receiver_team: Team Foo
receiver_started_on: 2026-12-01
handoff_state: in-motion
state_note: Team Foo started planning B1 before gate A
```

Each record also says who is working on it now (`working: sender`, `receiver` or `both`). Agents then treat unsigned gates as expected. They edit only records their side owns or works on, and they report where things stand without asking why nothing is signed. Tell each agent session which side it works for, for example "You work for Team Foo, the receiver."

## Roles, not names

Records never name people. They say `decided_by: sender-lead`, `Owner: receiver-lead` or `Confirmed by: writer, 2026-12-13`. The manifest says once who fills each role (`sender_lead: Dana`, `writer: Dana's agents`). When someone new takes a role, you change one manifest line and every record stays correct. Add a role with a line such as `role_ml_lead: Sam`, then write `Owner: ml-lead`. The check warns when a record names a person instead of a role. Gate sign-offs are the one place a person signs by name.

## Run it daily

`python tools/handoff_check.py` changes nothing and can run as often as you like. Run it daily (an agent, or the scheduled run in `.github/workflows/handoff-check.yml`) to see progress and drift: records that moved, new to-do items, and sources that changed after they were read. `/handoff-research` then reads only what is new.

## Gates

| Gate | Signed by | Means |
| --- | --- | --- |
| A | Sender lead | The proof is ready for the receiving team to read |
| B | Both leads | The build spec is agreed |
| C | Receiver lead | The transfer worked (C4 checks passed) |

## Keeping up to date

The kit has numbered releases (see `CHANGELOG.md`). Each product package records the version it started from. Run `/handoff-upgrade` to move to a newer version. It opens a pull request and never rewrites content a person wrote.

## Repository layout

```
AGENTS.md                    rules for agents and people
QUALITY-BAR.md               what "ready" means, rule by rule
CHANGELOG.md                 kit versions
templates/                   the package templates, each with a fictional example
handoff/                     empty in the kit; your package goes here
tools/handoff_check.py       the check (Python 3.9+, no extra packages)
tools/handoff_import.py      one-pass import of an existing glossary and decision records
tools/tests/                 tests for the check
.github/skills/              Copilot skills: start, research, import, write, check, grill, trace, style, upgrade
.github/agents/              handoff-reviewer (read-only)
.github/workflows/           runs the check on every pull request
.github/copilot-instructions.md   points Copilot Chat on github.com to AGENTS.md
.github/CODEOWNERS           who reviews each part
```
