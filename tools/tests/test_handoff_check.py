"""Tests for tools/handoff_check.py. Run: python -m unittest discover -s tools/tests"""
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import handoff_check as hc  # noqa: E402

REPO = Path(__file__).resolve().parents[2]

MANIFEST = """\
product: Example
template_source: https://github.com/thetrom/handoffkit
template_version: 0.1.0
"""


REVIEWED = "reviewed_by: Ana\nreviewed_on: 2027-01-02\n"


def front(id_, part, status="ready", side="sender", extra=None):
    """Front matter. Records default to 'ready' so content rules report errors."""
    if extra is None:
        extra = REVIEWED if status == "ready" else ""
    return f"---\nid: {id_}\ntitle: T\npart: {part}\nowner_side: {side}\nstatus: {status}\n{extra}---\n\n"


class Base(unittest.TestCase):
    def make(self, files: dict, manifest: str = MANIFEST) -> Path:
        tmp = Path(tempfile.mkdtemp())
        if manifest is not None:
            (tmp / "manifest.yaml").write_text(manifest)
        for name, text in files.items():
            p = tmp / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(textwrap.dedent(text))
        return tmp

    def rules(self, root, severity=None, gate=""):
        return [f.rule for f in hc.check(root, gate=gate) if severity is None or f.severity == severity]



class PackageTest(Base):
    def test_templates_pass(self):
        self.assertEqual(hc.check(REPO / "templates", template_mode=True), [])

    def test_missing_manifest(self):
        root = self.make({}, manifest=None)
        self.assertIn("M1", self.rules(root))

    def test_missing_front_matter(self):
        root = self.make({"A1-code.md": "# Code\n"})
        self.assertIn("F1", self.rules(root))

    def test_ready_needs_reviewer(self):
        root = self.make({"A1-code.md": front("A1", "A", "ready", extra="") + "Text.\n"})
        self.assertIn("F3", self.rules(root, "error"))
        ok = self.make({"A1-code.md": front("A1", "A", "ready") + "Text.\n"})
        self.assertNotIn("F3", self.rules(ok))

    def test_claim_rules(self):
        root = self.make({
            "A3-value.md": front("A3", "A") + "### CLM-001 Faster\nStatus: supported\nEvidence:\n",
        })
        self.assertIn("C2", self.rules(root, "error"))
        root = self.make({
            "A3-value.md": front("A3", "A") + "### CLM-001 Faster\nStatus: maybe\n",
        })
        self.assertIn("C1", self.rules(root, "error"))

    def test_unknown_reference(self):
        root = self.make({
            "A3-value.md": front("A3", "A") + "### CLM-001 Faster\nStatus: supported\nEvidence: EVD-009\n",
        })
        self.assertIn("I2", self.rules(root, "error"))

    def test_evidence_needs_date(self):
        root = self.make({"evidence.md": front("EVD", "A") + "### EVD-001 Fact\nSource: x\nChecked on: soon\n"})
        self.assertIn("E2", self.rules(root, "error"))

    def test_requirement_rules(self):
        root = self.make({"B4-requirements.md": front("B4", "B", side="both") + "### REQ-001 Export\nTraces to:\n\nTHE SYSTEM SHALL export.\n"})
        r = self.rules(root, "error")
        self.assertIn("R1", r)
        self.assertIn("R3", r)
        good = front("B4", "B", side="both") + textwrap.dedent("""\
            ### REQ-001 Export
            Traces to: operational

            THE SYSTEM SHALL export.

            #### AC-001a Works
            Given a table
            When the user exports
            Then a file appears
            Verify: test
            """)
        self.assertEqual(self.rules(self.make({"B4-requirements.md": good}), "error"), [])

    def test_ac_verify_method(self):
        text = front("B4", "B", side="both") + "### REQ-001 X\nTraces to: operational\n\nTHE SYSTEM SHALL x.\n\n#### AC-001a Y\nGiven a\nWhen b\nThen c\nVerify: vibes\n"
        self.assertIn("R2", self.rules(self.make({"B4-requirements.md": text}), "error"))

    def test_question_needs_default(self):
        root = self.make({"C1-open-questions.md": front("C1", "C", side="both") + "### Q-001 Which?\nOwner: Ana\nDue: 2027-01-01\nStatus: open\n"})
        self.assertIn("Q1", self.rules(root, "error"))

    def test_duplicate_ids(self):
        root = self.make({
            "C2-risks.md": front("C2", "C", side="receiver") + "### RSK-001 A\nOwner: a\nImpact: b\nNext step: c\n\n### RSK-001 B\nOwner: a\nImpact: b\nNext step: c\n",
        })
        self.assertIn("I1", self.rules(root, "error"))

    def test_code_blocks_and_examples_are_ignored(self):
        text = front("C2", "C", side="receiver") + "```\n### RSK-001 A\n```\n\n## Fictional example\n\n### RSK-002 B\n"
        root = self.make({"C2-risks.md": text})
        self.assertNotIn("K1", self.rules(root))
        self.assertIn("F5", self.rules(root, "error"))

    def test_glossary_avoid_words(self):
        root = self.make({
            "B2-glossary.md": front("B2", "B", side="both") + "### Workspace\nThe top-level resource.\nAvoid: tenant, account\n",
            "B1-scope.md": front("B1", "B", side="both") + "Each tenant gets one workspace.\n",
        })
        self.assertIn("S1", self.rules(root, "warning"))

    def test_gate_signed_too_early(self):
        manifest = MANIFEST + "gate_a_signed_by: Ana\n"
        root = self.make({"A1-code.md": front("A1", "A", "draft") + "Text.\n"}, manifest=manifest)
        self.assertIn("G2", self.rules(root, "error"))

    def test_adr_fields(self):
        root = self.make({"B3-decisions/ADR-0001-x.md": front("ADR-0001", "B", side="both", extra="adr_status: maybe\n") + "Text.\n"})
        self.assertIn("D1", self.rules(root, "error"))

    def test_unknown_without_question(self):
        root = self.make({"B1-scope.md": front("B1", "B", side="both") + "Budget is TBD.\nRegion is TBD, see Q-001.\n"})
        p2 = [f for f in hc.check(root) if f.rule == "P2"]
        self.assertEqual(len(p2), 1)


class ProgressTest(Base):
    """The check can run at any stage. Gaps in unfinished records never fail it."""

    def test_fresh_copy_of_templates_does_not_fail(self):
        import shutil
        root = Path(tempfile.mkdtemp()) / "handoff"
        shutil.copytree(REPO / "templates", root)
        (root / "manifest.yaml").write_text(MANIFEST)
        found = hc.check(root)
        self.assertEqual([f for f in found if f.severity == "error"], [])
        self.assertTrue(any(f.severity == "todo" for f in found))

    def test_draft_gaps_are_todo(self):
        text = front("B4", "B", "draft", side="both") + "### REQ-001 Export\nTraces to:\n\nTHE SYSTEM SHALL export.\n"
        root = self.make({"B4-requirements.md": text})
        self.assertEqual(self.rules(root, "error"), [])
        self.assertIn("R1", self.rules(root, "todo"))

    def test_gate_mode_holds_parts_to_full_bar(self):
        files = {
            "A3-value.md": front("A3", "A", "draft") + "### CLM-001 Faster\nStatus: supported\nEvidence:\n",
            "C2-risks.md": front("C2", "C", "draft", side="receiver") + "### RSK-001 A\nOwner: a\n",
        }
        root = self.make(files)
        errors = self.rules(root, "error", gate="A")
        self.assertIn("C2", errors)
        self.assertIn("G3", errors)
        # Part C is not in gate A, so its gaps stay "todo".
        self.assertIn("K1", self.rules(root, "todo", gate="A"))

    def test_progress_shows_gate_can_be_signed(self):
        root = self.make({"A1-code.md": front("A1", "A") + "Text.\n", "B1-scope.md": front("B1", "B", "draft", side="both") + "Text.\n"})
        found, records = hc.check_package(root)
        rows = {r["part"]: r for r in hc.progress(found, records, {})}
        self.assertEqual(rows["A"]["gate"], "can be signed")
        self.assertEqual(rows["B"]["gate"], "not yet")
        self.assertEqual(rows["A"]["ready"], 1)


class ResearchTest(Base):
    """Research intake for projects already under way."""

    SRC = "### SRC-001 Thread\nLocation: mailbox\nType: email\nAuthor: Sam\nDate: 2026-09-14\nRead: partial (skipped attachments)\n"

    def fnd(self, n="001", status="current", extra="Confirmed by: Sam, 2026-12-10\n", maps="B1"):
        return (f"### FND-{n} Two instruments\nKind: decision\nSource: SRC-001\nSource date: 2026-10-02\n"
                f"Context: After the budget review.\nStatus: {status}\nWhy it matters: Smaller slice 1.\n"
                f"Maps to: {maps}\n{extra}")

    def pkg(self, findings, conflicts="", records=None):
        files = {
            "research/sources.md": front("SRC", "R") + self.SRC,
            "research/findings.md": front("FND", "R") + findings,
            "B1-scope.md": front("B1", "B", side="both") + "Text.\n",
        }
        if conflicts:
            files["research/conflicts.md"] = front("CON", "R") + conflicts
        files.update(records or {})
        return self.make(files)

    def test_good_research_passes(self):
        root = self.pkg(self.fnd())
        self.assertEqual(self.rules(root, "error"), [])

    def test_source_fields(self):
        root = self.make({"research/sources.md": front("SRC", "R") + "### SRC-001 X\nLocation: here\nType: email\nAuthor:\nDate: last week\nRead: maybe\n"})
        self.assertEqual(self.rules(root, "error").count("H1"), 3)

    def test_finding_needs_why_and_mapping(self):
        text = "### FND-001 X\nKind: fact\nSource: SRC-001\nSource date: unknown\nContext: c\nStatus: unknown\n"
        errs = [f.message for f in hc.check(self.pkg(text)) if f.rule == "H2"]
        self.assertTrue(any("Why it matters" in m for m in errs))
        self.assertTrue(any("Maps to" in m for m in errs))

    def test_none_is_a_valid_mapping_and_bad_record_is_not(self):
        self.assertEqual(self.rules(self.pkg(self.fnd(maps="none")), "error"), [])
        self.assertIn("H2", self.rules(self.pkg(self.fnd(maps="Z9")), "error"))

    def test_replaced_needs_successor(self):
        self.assertIn("H3", self.rules(self.pkg(self.fnd(status="replaced", extra="")), "error"))

    def test_unconfirmed_finding_is_todo_never_error(self):
        self.assertIn("H6", self.rules(self.pkg(self.fnd(extra="")), "todo"))
        self.assertNotIn("H6", self.rules(self.pkg(self.fnd(extra="")), "error", gate="A"))

    def test_records_use_only_confirmed_current_findings(self):
        evd = {"evidence.md": front("EVD", "A") + "### EVD-001 Fact\nSource: SRC-001\nChecked on: 2026-12-10\nFrom: FND-001\n"}
        self.assertIn("H7", self.rules(self.pkg(self.fnd(status="unknown", extra=""), records=evd), "error"))
        self.assertNotIn("H7", self.rules(self.pkg(self.fnd(), records=evd)))

    def test_open_conflict_blocks_only_when_ready(self):
        two = self.fnd("001") + "\n" + self.fnd("002")
        con = "### CON-001 Instruments\nBetween: FND-001, FND-002\nStatus: open\n"
        self.assertIn("H5", self.rules(self.pkg(two, con), "error"))
        root = self.make({
            "research/sources.md": front("SRC", "R", "draft") + self.SRC,
            "research/findings.md": front("FND", "R", "draft") + two,
            "research/conflicts.md": front("CON", "R", "draft") + con,
        })
        self.assertIn("H5", self.rules(root, "todo"))
        self.assertIn("H5", self.rules(root, "error", gate="A"))

    def test_unmapped_records_are_listed(self):
        root = self.pkg(self.fnd(), records={"A2-demo.md": front("A2", "A") + "Text.\n"})
        msgs = [f.message for f in hc.check(root) if f.rule == "H9"]
        self.assertTrue(msgs and "A2" in msgs[0] and "B1" not in msgs[0])

    def test_snapshot_needs_as_of(self):
        root = self.make({"research/snapshot.md": front("SNAP", "R") + "Text.\n"})
        self.assertIn("H8", self.rules(root, "error"))


class FrictionTest(Base):
    """Fixes from the Widget Science dry run."""

    def test_not_yet_records_are_skipped_until_a_gate(self):
        text = front("A1", "A", "not-yet", extra="reason: No prototype yet.\n") + "[Fill in.]\n"
        root = self.make({"A1-code.md": text})
        self.assertEqual([f.rule for f in hc.check(root)], [])
        self.assertIn("G3", self.rules(root, "error", gate="A"))
        found, records = hc.check_package(root)
        self.assertEqual(hc.progress(found, records, {})[0]["not_yet"], 1)

    def test_not_yet_needs_reason(self):
        root = self.make({"A1-code.md": front("A1", "A", "not-yet") + "Text.\n"})
        self.assertIn("F6", self.rules(root, "warning"))

    def test_glossary_ignores_labels_paths_research_and_allowed_words(self):
        gl = front("B2", "B", side="both") + "### Site\nA place.\nAvoid: location, agent (as a name for the Collector)\nAllow: agent\n"
        files = {
            "B2-glossary.md": gl,
            "B1-scope.md": front("B1", "B", side="both") + "Location: see /mnt/project-files/location/x.md and `location`.\nAgents run daily.\n",
            "research/sources.md": front("SRC", "R") + "Location of the plant.\n",
            "B6-design.md": front("B6", "B", side="both") + "Each location has labs.\nAnother location.\n",
        }
        found = [f for f in hc.check(self.make(files)) if f.rule == "S1"]
        self.assertEqual([f.file for f in found], ["B6-design.md"])
        self.assertIn("2 time(s)", found[0].message)

    def test_unconfirmed_finding_in_prose(self):
        src = front("SRC", "R") + "### SRC-001 T\nLocation: x\nType: email\nAuthor: a\nDate: unknown\nRead: yes\n"
        fnd = front("FND", "R") + ("### FND-001 X\nKind: fact\nSource: SRC-001\nSource date: unknown\nContext: c\n"
                                   "Status: unknown\nWhy it matters: w\nMaps to: A3\n")
        files = {"research/sources.md": src, "research/findings.md": fnd,
                 "A3-value.md": front("A3", "A", "draft") + "We know this from FND-001.\n"}
        root = self.make(files)
        self.assertIn("H7", self.rules(root, "todo"))
        self.assertNotIn("H7", self.rules(root, "error"))
        files["A3-value.md"] = front("A3", "A") + "We know this from FND-001.\n"
        self.assertIn("H7", self.rules(self.make(files), "error"))

    def test_maps_to_case_and_many_sources(self):
        src = front("SRC", "R") + "".join(
            f"### SRC-00{i} T\nLocation: x\nType: email\nAuthor: a\nDate: unknown\nRead: yes\n\n" for i in (1, 2))
        fnd = front("FND", "R") + ("### FND-001 X\nKind: observation\nSource: SRC-001 to SRC-002\nSource date: unknown\n"
                                   "Context: c\nStatus: current\nWhy it matters: w\nMaps to: prfaq\nConfirmed by: Ana, 2026-12-13\n")
        root = self.make({"research/sources.md": src, "research/findings.md": fnd,
                          "prfaq.md": front("PRFAQ", "A") + "Text.\n"})
        self.assertEqual(self.rules(root, "error"), [])

    def test_source_changed_since_read(self):
        src = front("SRC", "R") + "### SRC-001 T\nLocation: x\nType: document\nAuthor: a\nDate: 2026-12-20\nRead: yes\nRead on: 2026-12-13\n"
        root = self.make({"research/sources.md": src})
        self.assertIn("H10", self.rules(root, "todo"))
        self.assertEqual(self.rules(root, "error"), [])

    def test_importer_round_trip(self):
        import handoff_import as hi
        tmp = Path(tempfile.mkdtemp())
        (tmp / "GLOSSARY.md").write_text("# G\n\nIntro.\n\n## Group\n\n**Site**:\nA place.\n_Avoid_: Location, facility\n")
        adr = tmp / "adr"
        adr.mkdir()
        (adr / "0001-read-only.md").write_text("# Read only\n\nStatus: accepted (Dec 12, 2026).\n\nWe read only.\n")
        (adr / "0002-stages.md").write_text("# Three stages\n\nWe ship three.\n")
        pkg = tmp / "handoff"
        hi.import_glossary(tmp / "GLOSSARY.md", pkg / "B2-glossary.md", False)
        notes = hi.import_adrs(adr, pkg / "B3-decisions", False)
        (pkg / "manifest.yaml").write_text(MANIFEST)
        self.assertIn("### Site", (pkg / "B2-glossary.md").read_text())
        one = (pkg / "B3-decisions" / "ADR-0001-read-only.md").read_text()
        self.assertIn("decided_on: 2026-12-12", one)
        self.assertIn("adr_status: accepted", one)
        self.assertIn("decided_by:\n", one)  # never invented
        self.assertTrue(any("ADR-0002" in n and "decided_on" in n for n in notes))
        found = hc.check(pkg)
        self.assertEqual([f for f in found if f.severity == "error"], [])
        self.assertIn("D1", [f.rule for f in found if f.severity == "todo"])

    def test_research_summary_counts(self):
        src = front("SRC", "R") + "### SRC-001 T\nLocation: x\nType: email\nAuthor: a\nDate: unknown\nRead: no\n"
        fnd = front("FND", "R") + "### FND-001 X\nStatus: unknown\n\n### FND-002 Y\nStatus: current\nConfirmed by: Ana\n"
        con = front("CON", "R") + "### CON-001 Z\nBetween: FND-001, FND-002\nStatus: open\n"
        root = self.make({"research/sources.md": src, "research/findings.md": fnd, "research/conflicts.md": con})
        r = hc.research_summary(root)
        self.assertEqual((r["findings"], r["confirmed"], r["open_conflicts"], r["sources_unread"]), (2, 1, 1, 1))


class InMotionTest(Base):
    """Handoffs where both teams work before anything is signed."""

    def files(self):
        return {
            "A3-value.md": front("A3", "A", "draft", extra="working: sender\n") + "Text.\n",
            "B1-scope.md": front("B1", "B", "draft", side="both", extra="working: receiver\n") + "Text.\n",
        }

    def test_in_motion_is_quiet(self):
        manifest = MANIFEST + "handoff_state: in-motion\nreceiver_team: Team Foo\nreceiver_started_on: 2026-12-01\n"
        found = hc.check(self.make(self.files(), manifest=manifest))
        self.assertEqual([f for f in found if f.severity in {"error", "warning"}], [])

    def test_receiver_working_while_not_started(self):
        root = self.make(self.files(), manifest=MANIFEST + "handoff_state: not-started\n")
        self.assertIn("W1", self.rules(root, "warning"))

    def test_state_contradicts_gates(self):
        root = self.make(self.files(), manifest=MANIFEST + "handoff_state: receiver-owns\n")
        self.assertIn("W2", self.rules(root, "warning"))

    def test_bad_values(self):
        files = {"A3-value.md": front("A3", "A", "draft", extra="working: everyone\n") + "Text.\n"}
        root = self.make(files, manifest=MANIFEST + "handoff_state: halfway\n")
        r = self.rules(root, "warning")
        self.assertIn("M4", r)
        self.assertIn("F7", r)

    def test_report_names_the_teams(self):
        lines = hc.handoff_lines({"handoff_state": "in-motion", "sender_lead": "Dana", "sender_members": "Dana and their agents",
                                  "receiver_team": "Team Foo", "receiver_started_on": "2026-12-01",
                                  "state_note": "Team Foo started planning B1 before gate A"})
        text = "\n".join(lines)
        self.assertIn("Unsigned gates are expected", text)
        self.assertIn("Dana (Dana and their agents)", text)
        self.assertIn("Team Foo, started 2026-12-01", text)
        self.assertIn("before gate A", text)


if __name__ == "__main__":
    unittest.main()


class RolesAndDryRun2Test(Base):
    """Roles instead of names, and fixes from the second dry run."""

    SRC = "### SRC-001 T\nLocation: x\nType: email\nAuthor: a\nDate: unknown\nRead: yes\n"

    def fnd(self, n, status="unknown", confirmed=""):
        return (f"### FND-{n} X\nKind: fact\nSource: SRC-001\nSource date: unknown\nContext: c\n"
                f"Status: {status}\nWhy it matters: w\nMaps to: none\nConfirmed by: {confirmed}\n\n")

    def test_roles_pass_and_names_warn(self):
        manifest = MANIFEST + "sender_lead: Dana\nrole_ml_lead: Sam\n"
        rec = front("B3", "B", "draft", side="both") + "### Q-001 X\nOwner: {}\nDue: not set\nStatus: open\nDefault: d\nBlocks: nothing\n"
        for value, expected in (("sender-lead", []), ("Receiver lead", []), ("ml-lead", []), ("not set", []),
                                ("Dana", ["N1"]), ("Sam, 2026-12-13", ["N1"]), ("Pat", ["N2"])):
            root = self.make({"C1-open-questions.md": rec.format(value)}, manifest=manifest)
            got = [r for r in self.rules(root) if r in ("N1", "N2")]
            self.assertEqual(got, expected, value)

    def test_front_matter_role(self):
        manifest = MANIFEST + "writer: Dana\n"
        root = self.make({"A1-code.md": front("A1", "A", "draft", extra="owner: Dana\n") + "Text.\n"}, manifest=manifest)
        msgs = [f.message for f in hc.check(root) if f.rule == "N1"]
        self.assertTrue(msgs and "writer" in msgs[0])

    def test_design_stage_gate_a_passes_with_not_yet(self):
        manifest = MANIFEST + "stage: design\n"
        files = {"A1-code.md": front("A1", "A", "not-yet", extra="reason: No prototype yet.\n") + "[Fill in.]\n",
                 "A3-value.md": front("A3", "A") + "Text.\n"}
        root = self.make(files, manifest=manifest)
        self.assertEqual(self.rules(root, "error", gate="A"), [])
        found, records = hc.check_package(root, gate="A")
        row = [p for p in hc.progress(found, records, {"stage": "design"}) if p["part"] == "A"][0]
        self.assertIn("can be signed", str(row))
        # At the prototype stage the same not-yet record still blocks the gate.
        root = self.make(files, manifest=MANIFEST + "stage: prototype\n")
        self.assertIn("G3", self.rules(root, "error", gate="A"))

    def test_template_stub_entries_are_not_items(self):
        text = front("C2", "C", "draft", side="receiver") + "### RSK-001 [Fill in the risk in one sentence]\nOwner: [Fill in]\n"
        root = self.make({"C2-risks.md": text})
        self.assertNotIn("K1", self.rules(root))

    def test_batch_confirm_with_except(self):
        fnd = (front("FND", "R", "draft") + "Confirmed: FND-001 to FND-003 except FND-002 by sender-lead, 2026-12-13\n\n"
               + "".join(self.fnd(f"00{i}") for i in (1, 2, 3)))
        root = self.make({"research/sources.md": front("SRC", "R", "draft") + self.SRC, "research/findings.md": fnd})
        h6 = [f.message for f in hc.check(root) if f.rule == "H6"]
        self.assertEqual(len(h6), 1)
        self.assertIn("FND-002", h6[0])
        self.assertEqual(hc.research_summary(root)["confirmed"], 2)

    def test_drift_reads_the_source_file(self):
        root = self.make({})
        src_file = root / "notes.md"
        src_file.write_text("x")
        import os
        old = 1765000000  # 2025-12-06
        os.utime(src_file, (old, old))
        text = front("SRC", "R", "draft") + f"### SRC-001 T\nLocation: {src_file}\nType: document\nAuthor: a\nDate: 2025-01-01\nRead: yes\nRead on: 2026-01-01\n"
        (root / "research").mkdir()
        (root / "research" / "sources.md").write_text(text)
        self.assertNotIn("H10", self.rules(root))
        new = 1797000000  # 2026-12-11
        os.utime(src_file, (new, new))
        self.assertIn("H10", self.rules(root, "todo"))

    def test_draft_series_is_not_unread(self):
        src = front("SRC", "R", "draft") + self.SRC + "\n### SRC-002 Draft 1\nLocation: x\nType: document\nAuthor: a\nDate: unknown\nRead: no\nVersion of: SRC-001\n"
        root = self.make({"research/sources.md": src})
        self.assertEqual(hc.research_summary(root)["sources_unread"], 0)

    def test_maps_to_file_names(self):
        fnd = front("FND", "R") + self.fnd("001", "current", "sender-lead, 2026-12-13").replace("Maps to: none", "Maps to: evidence, snapshot")
        root = self.make({"research/sources.md": front("SRC", "R") + self.SRC, "research/findings.md": fnd,
                          "evidence.md": front("EVD", "A") + "Text.\n",
                          "research/snapshot.md": front("SNAP", "R", extra=REVIEWED + "as_of: 2026-12-13\n") + "Text.\n"})
        self.assertNotIn("H2", self.rules(root))

    def test_h9_skips_receiver_records_without_receiver(self):
        fnd = front("FND", "R") + self.fnd("001", "current", "sender-lead, 2026-12-13").replace("Maps to: none", "Maps to: A3")
        files = {"research/sources.md": front("SRC", "R") + self.SRC, "research/findings.md": fnd,
                 "A3-value.md": front("A3", "A") + "Text.\n",
                 "C3-working-agreement.md": front("C3", "C", side="receiver") + "Text.\n"}
        msgs = [f.message for f in hc.check(self.make(files)) if f.rule == "H9"]
        self.assertFalse(any("C3" in m for m in msgs))
        msgs = [f.message for f in hc.check(self.make(files, manifest=MANIFEST + "receiver_team: Team Foo\n")) if f.rule == "H9"]
        self.assertTrue(any("C3" in m for m in msgs))

    def test_inherited_check_date(self):
        root = self.make({"evidence.md": front("EVD", "A") + "### EVD-001 F\nSource: s\nChecked on: 2026-12-11 (from FND-004)\n"})
        self.assertNotIn("E2", self.rules(root))

    def test_glossary_masks_multiword_terms_and_skips_options(self):
        gl = front("B2", "B", side="both") + "### Long-running agent\nA thing.\n\n### Collector\nReads data.\nAvoid: agent\n"
        files = {"B2-glossary.md": gl,
                 "B6-design.md": front("B6", "B", side="both") + "The long-running agent works.\n\n## Options considered\n\nAn agent was rejected.\n",
                 "C1-open-questions.md": front("C1", "C", side="both") + "Should we say agent?\n",
                 "B1-scope.md": front("B1", "B", side="both") + "An agent runs.\n"}
        found = [f.file for f in hc.check(self.make(files)) if f.rule == "S1"]
        self.assertEqual(found, ["B1-scope.md"])

    def test_importer_reads_decided_by_and_maps_roles(self):
        import handoff_import as hi
        tmp = Path(tempfile.mkdtemp())
        adr = tmp / "adr"
        adr.mkdir()
        (adr / "0001-a.md").write_text("# A\n\nStatus: accepted.\nDecided by: Dana (confirmed for now, Dec 12, 2026; in review).\n\nBody.\n")
        (adr / "0002-b.md").write_text("# B\n\nStatus: accepted.\nDecided by: Pat, 2026-12-10.\n\nBody.\n")
        notes = hi.import_adrs(adr, tmp / "out", False, "sender", {"writer": "Dana"})
        one = (tmp / "out" / "ADR-0001-a.md").read_text()
        self.assertIn("decided_by: writer", one)
        self.assertIn("decided_on: 2026-12-12", one)
        self.assertIn("working: sender", one)
        self.assertNotIn("Dana", one)
        two = (tmp / "out" / "ADR-0002-b.md").read_text()
        self.assertIn("decided_by:\n", two)
        self.assertIn("decided_on: 2026-12-10", two)
        self.assertNotIn("Pat", two)
        self.assertTrue(any("ADR-0002" in n and "'Pat'" in n for n in notes))
        # A working value set before a forced re-import is kept.
        (tmp / "out" / "ADR-0001-a.md").write_text(one.replace("working: sender", "working: both"))
        hi.import_adrs(adr, tmp / "out", True, "sender", {"writer": "Dana"})
        self.assertIn("working: both", (tmp / "out" / "ADR-0001-a.md").read_text())

    def test_importer_keeps_product_description(self):
        import handoff_import as hi
        tmp = Path(tempfile.mkdtemp())
        (tmp / "G.md").write_text("# G\n\nThe product reads lab data.\n\n## Group\n\n**Site**:\nA place.\n")
        hi.import_glossary(tmp / "G.md", tmp / "B2.md", False)
        text = (tmp / "B2.md").read_text()
        self.assertIn("## About\n\nThe product reads lab data.", text)
        self.assertNotIn("> From the source", text)
