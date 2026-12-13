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


if __name__ == "__main__":
    unittest.main()
