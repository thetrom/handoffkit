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


def front(id_, part, status="draft", side="sender", extra=""):
    return f"---\nid: {id_}\ntitle: T\npart: {part}\nowner_side: {side}\nstatus: {status}\n{extra}---\n\n"


class PackageTest(unittest.TestCase):
    def make(self, files: dict, manifest: str = MANIFEST) -> Path:
        tmp = Path(tempfile.mkdtemp())
        if manifest is not None:
            (tmp / "manifest.yaml").write_text(manifest)
        for name, text in files.items():
            p = tmp / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(textwrap.dedent(text))
        return tmp

    def rules(self, root, severity=None):
        return [f.rule for f in hc.check(root) if severity is None or f.severity == severity]

    def test_templates_pass(self):
        self.assertEqual(hc.check(REPO / "templates", template_mode=True), [])

    def test_missing_manifest(self):
        root = self.make({}, manifest=None)
        self.assertIn("M1", self.rules(root))

    def test_missing_front_matter(self):
        root = self.make({"A1-code.md": "# Code\n"})
        self.assertIn("F1", self.rules(root))

    def test_ready_needs_reviewer(self):
        root = self.make({"A1-code.md": front("A1", "A", "ready") + "Text.\n"})
        self.assertIn("F3", self.rules(root, "error"))
        ok = self.make({"A1-code.md": front("A1", "A", "ready", extra="reviewed_by: Ana\nreviewed_on: 2027-01-02\n") + "Text.\n"})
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
        self.assertIn("F5", self.rules(root, "warning"))

    def test_glossary_avoid_words(self):
        root = self.make({
            "B2-glossary.md": front("B2", "B", side="both") + "### Workspace\nThe top-level resource.\nAvoid: tenant, account\n",
            "B1-scope.md": front("B1", "B", side="both") + "Each tenant gets one workspace.\n",
        })
        self.assertIn("S1", self.rules(root, "warning"))

    def test_gate_signed_too_early(self):
        manifest = MANIFEST + "gate_a_signed_by: Ana\n"
        root = self.make({"A1-code.md": front("A1", "A") + "Text.\n"}, manifest=manifest)
        self.assertIn("G2", self.rules(root, "error"))

    def test_adr_fields(self):
        root = self.make({"B3-decisions/ADR-0001-x.md": front("ADR-0001", "B", side="both", extra="adr_status: maybe\n") + "Text.\n"})
        self.assertIn("D1", self.rules(root, "error"))

    def test_unknown_without_question(self):
        root = self.make({"B1-scope.md": front("B1", "B", side="both") + "Budget is TBD.\nRegion is TBD, see Q-001.\n"})
        p2 = [f for f in hc.check(root) if f.rule == "P2"]
        self.assertEqual(len(p2), 1)


if __name__ == "__main__":
    unittest.main()
