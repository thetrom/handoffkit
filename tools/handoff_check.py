#!/usr/bin/env python3
"""Check a handoff package against the quality bar in QUALITY-BAR.md.

Uses only the Python standard library (3.9+).

Run it at any time, from the first empty copy to the final sign-off.

- Records with status "ready" are held to the full bar: a gap is an ERROR.
- Records still in "draft" or "needs-revision" get the same checks, but a gap is
  listed as TO DO and does not fail the run. The progress table shows how far
  each part has come.
- Use --gate A, B or C before signing a gate. Every record in the gate's parts
  is then held to the full bar, and any record that is not "ready" is an error.

Usage:
    python tools/handoff_check.py                 # progress report for ./handoff
    python tools/handoff_check.py path/to/handoff
    python tools/handoff_check.py --gate A        # could gate A be signed now?
    python tools/handoff_check.py --templates     # check ./templates (kit repo)
    python tools/handoff_check.py --json          # machine-readable output
    python tools/handoff_check.py --strict        # warnings also fail

Exit code: 0 when there are no errors (and no warnings with --strict), 1 otherwise.
TO DO items never fail the run.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

RECORD_STATUS = {"draft", "ready", "needs-revision"}
CLAIM_STATUS = {"hypothesis", "supported", "narrowed", "rejected"}
QUESTION_STATUS = {"open", "answered", "dropped"}
VERIFY_METHODS = {"test", "demo", "inspection", "analysis"}
OWNER_SIDES = {"sender", "receiver", "both"}
ADR_STATUS = {"proposed", "accepted", "superseded", "rejected"}
RECEIVER_MAY_CHANGE = {"yes", "needs sign-off"}

# Item IDs that appear as headings, for example "### REQ-014 Read-only connection".
ITEM_PREFIXES = ["CLM", "EVD", "REQ", "AC", "QR", "Q", "RSK", "RUN", "ADR", "SRC", "FND", "CON"]
FINDING_KINDS = {"fact", "decision", "promise", "requirement", "risk", "question", "status"}
FINDING_STATUS = {"current", "replaced", "unknown"}
CONFLICT_STATUS = {"open", "resolved"}
REF_KEYS = ("traces to", "evidence", "blocks", "related", "requirements", "source", "between", "replaced by", "from")
ID_RE = re.compile(r"\b(CLM|EVD|REQ|QR|Q|RSK|RUN|SRC|FND|CON)-\d{3}\b|\bAC-\d{3}[a-z]\b|\bADR-\d{4}\b")
HEADING_RE = re.compile(r"^(#{2,4})\s+((?:CLM|EVD|REQ|QR|Q|RSK|RUN|SRC|FND|CON)-\d{3}|AC-\d{3}[a-z]|ADR-\d{4})\b(.*)$")
FIELD_RE = re.compile(r"^([A-Z][A-Za-z ]{1,30}):\s*(.*)$")
PLACEHOLDER_RE = re.compile(r"\[Fill in[^\]]*\]")
UNKNOWN_RE = re.compile(r"\b(TBD|TODO|to be decided|pending)\b", re.IGNORECASE)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
EXAMPLE_HEADING = "## Fictional example"

# Folders whose files are free-form (raw sources, images, fixtures).
FREEFORM_DIRS = {"raw", "B7-ux", "B8-fixtures"}

# Rules about the content of a record. In a record that is not ready (and not
# under --gate), an error from these rules is reported as "todo".
CONTENT_RULES = {"P1", "F5", "C1", "C2", "E1", "E2", "R1", "R2", "R3", "Q1", "Q2", "K1", "D1", "I2",
                 "H1", "H2", "H3", "H4", "H5", "H7", "H8"}

# Part R (research) feeds Part A, so every gate includes it when it exists.
GATES = {
    "A": {"parts": {"R", "A"}, "signers": ["gate_a_signed_by"]},
    "B": {"parts": {"R", "A", "B"}, "signers": ["gate_b_signed_by_sender", "gate_b_signed_by_receiver"]},
    "C": {"parts": {"R", "A", "B", "C"}, "signers": ["gate_c_signed_by"]},
}
PARTS = ["R", "A", "B", "C"]


@dataclass
class Finding:
    rule: str
    severity: str  # "error", "todo" or "warning"
    file: str
    line: int
    message: str


@dataclass
class Item:
    id: str
    file: str
    line: int
    title: str
    fields: dict = field(default_factory=dict)
    body: str = ""
    children: list = field(default_factory=list)  # AC items under a REQ


@dataclass
class Doc:
    path: Path
    rel: str
    front: dict
    front_ok: bool
    lines: list  # (line_no, text) outside code fences and outside the example section
    has_example: bool


def parse_front_matter(text: str):
    """Parse flat 'key: value' YAML front matter. Returns (dict, ok, body_start_line)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, False, 0
    data = {}
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return data, True, i + 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            data[k.strip()] = v.strip().strip('"').strip("'")
    return data, False, 0


def parse_flat_yaml(text: str) -> dict:
    data = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or ":" not in s:
            continue
        k, v = s.split(":", 1)
        v = v.split(" #", 1)[0].strip().strip('"').strip("'")
        data[k.strip()] = v
    return data


def load_doc(path: Path, root: Path) -> Doc:
    text = path.read_text(encoding="utf-8")
    front, ok, start = parse_front_matter(text)
    raw = text.splitlines()
    kept = []
    in_fence = False
    in_example = False
    has_example = False
    for n, line in enumerate(raw, start=1):
        if n <= start:
            continue
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("## "):
            in_example = line.strip().startswith(EXAMPLE_HEADING)
            has_example = has_example or in_example
        if in_example:
            continue
        if line.lstrip().startswith(">"):
            # Guidance from the template. Writers may keep or delete it.
            continue
        kept.append((n, line))
    return Doc(path, str(path.relative_to(root)), front, ok, kept, has_example)


def is_freeform(rel: str) -> bool:
    parts = Path(rel).parts
    return any(p in FREEFORM_DIRS for p in parts[:-1]) or Path(rel).name == "README.md"


def collect_items(doc: Doc) -> list:
    items = []
    current = None
    current_req = None
    for n, line in doc.lines:
        m = HEADING_RE.match(line)
        if m:
            level, iid, rest = len(m.group(1)), m.group(2), m.group(3).strip()
            item = Item(iid, doc.rel, n, rest)
            if iid.startswith("AC-") and current_req is not None:
                current_req.children.append(item)
            if iid.startswith("REQ-"):
                current_req = item
            elif not iid.startswith("AC-") and level <= 3:
                current_req = None
            items.append(item)
            current = item
            continue
        if line.startswith("#") and current is not None:
            # Any other heading of the same or higher level ends the item.
            level = len(line) - len(line.lstrip("#"))
            if level <= 3:
                current = None
                if level <= 2:
                    current_req = None
            continue
        if current is not None:
            fm = FIELD_RE.match(line.strip())
            if fm and fm.group(1).lower() not in current.fields:
                current.fields[fm.group(1).lower()] = fm.group(2).strip()
            current.body += line + "\n"
    return items


def split_ids(value: str) -> list:
    return [m.group(0) for m in ID_RE.finditer(value or "")]


def check(root: Path, template_mode: bool = False, gate: str = "") -> list:
    """Return the list of findings for a package or the templates folder."""
    return check_package(root, template_mode, gate)[0]


def check_package(root: Path, template_mode: bool = False, gate: str = ""):
    """Return (findings, records). records is a list of (file, part, status)."""
    findings: list[Finding] = []
    records: list = []

    def add(rule, sev, file, line, msg):
        findings.append(Finding(rule, sev, file, line, msg))

    if not root.is_dir():
        add("M0", "error", str(root), 0, "Folder not found.")
        return findings, records

    manifest = {}
    mpath = root / "manifest.yaml"
    if mpath.exists():
        manifest = parse_flat_yaml(mpath.read_text(encoding="utf-8"))
    elif not template_mode:
        add("M1", "error", "manifest.yaml", 0, "No manifest.yaml. Run the handoff-start skill or copy templates/manifest.yaml.")
    if manifest and not template_mode:
        for key in ("product", "template_source", "template_version"):
            if not manifest.get(key):
                add("M2", "error", "manifest.yaml", 0, f"Manifest field '{key}' is empty.")

    docs = []
    for path in sorted(root.rglob("*.md")):
        rel = str(path.relative_to(root))
        if is_freeform(rel):
            continue
        docs.append(load_doc(path, root))

    records.extend((d.rel, d.front.get("part", ""), d.front.get("status", "")) for d in docs)
    all_items: dict[str, Item] = {}
    status_by_part: dict[str, list] = {p: [] for p in PARTS}

    for doc in docs:
        f = doc.front
        if not doc.front_ok:
            add("F1", "error", doc.rel, 1, "Missing front matter (a block between --- lines at the top).")
            continue
        for key in ("id", "title", "part", "owner_side", "status"):
            if not f.get(key):
                add("F1", "error", doc.rel, 1, f"Front matter field '{key}' is empty.")
        status = f.get("status", "")
        if status and status not in RECORD_STATUS:
            add("F2", "error", doc.rel, 1, f"Status '{status}' is not one of {sorted(RECORD_STATUS)}.")
        side = f.get("owner_side", "")
        if side and side not in OWNER_SIDES:
            add("F2", "error", doc.rel, 1, f"owner_side '{side}' is not one of {sorted(OWNER_SIDES)}.")
        if status == "ready":
            if not f.get("reviewed_by") or not DATE_RE.match(f.get("reviewed_on", "")):
                add("F3", "error", doc.rel, 1, "Status is 'ready' but reviewed_by or reviewed_on (YYYY-MM-DD) is missing. Only a person sets 'ready'.")
        part = f.get("part", "")
        if part in status_by_part:
            status_by_part[part].append((doc.rel, status))
        if doc.has_example and not template_mode:
            add("F5", "error", doc.rel, 1, "The fictional example section is still in this file. Delete it once the record has real content.")
        if not template_mode:
            holes = [n for n, line in doc.lines if PLACEHOLDER_RE.search(line)]
            if holes:
                shown = ", ".join(str(h) for h in holes[:8]) + (" ..." if len(holes) > 8 else "")
                add("P1", "error", doc.rel, holes[0], f"{len(holes)} template placeholders not filled in (lines {shown}).")
            for n, line in doc.lines:
                if UNKNOWN_RE.search(line) and not re.search(r"\bQ-\d{3}\b", line) and not line.lstrip().startswith(("Status:", "- [ ]")):
                    add("P2", "warning", doc.rel, n, "Unknown marked without a question ID. Add a Q-### with an owner and a default.")

        if f.get("id") == "SNAP" and not template_mode and not DATE_RE.match(f.get("as_of", "")):
            add("H8", "error", doc.rel, 1, "The snapshot needs an as_of date (YYYY-MM-DD) in its front matter.")
        if f.get("id", "").startswith("ADR-"):
            for key in ("adr_status", "decided_by", "decided_on", "receiver_may_change"):
                if not f.get(key) and not template_mode:
                    add("D1", "error", doc.rel, 1, f"ADR front matter field '{key}' is empty.")
            if f.get("adr_status") and f["adr_status"] not in ADR_STATUS:
                add("D1", "error", doc.rel, 1, f"adr_status '{f['adr_status']}' is not one of {sorted(ADR_STATUS)}.")
            if f.get("receiver_may_change") and f["receiver_may_change"] not in RECEIVER_MAY_CHANGE:
                add("D1", "error", doc.rel, 1, f"receiver_may_change must be one of {sorted(RECEIVER_MAY_CHANGE)}.")
            adr = Item(f["id"], doc.rel, 1, f.get("title", ""))
            if adr.id in all_items:
                add("I1", "error", doc.rel, 1, f"Duplicate ID {adr.id} (also in {all_items[adr.id].file}).")
            all_items[adr.id] = adr

        for item in collect_items(doc):
            if item.id in all_items:
                add("I1", "error", doc.rel, item.line, f"Duplicate ID {item.id} (also in {all_items[item.id].file}:{all_items[item.id].line}).")
            all_items[item.id] = item

    if template_mode:
        # Templates hold placeholders, so only the structure above is checked.
        return findings, records

    # Item-level rules.
    referenced: set[str] = set()
    for item in all_items.values():
        fx = item.fields
        p = item.id.split("-")[0]
        for key in REF_KEYS:
            referenced.update(split_ids(fx.get(key, "")))
        if p == "CLM":
            st = fx.get("status", "")
            if st not in CLAIM_STATUS:
                add("C1", "error", item.file, item.line, f"{item.id}: Status must be one of {sorted(CLAIM_STATUS)}.")
            evd = [i for i in split_ids(fx.get("evidence", "")) if i.startswith("EVD-")]
            if st in {"supported", "narrowed", "rejected"} and not evd:
                add("C2", "error", item.file, item.line, f"{item.id}: a {st} claim must cite at least one EVD-###.")
            if st == "hypothesis" and not evd:
                add("C3", "warning", item.file, item.line, f"{item.id}: hypothesis with no evidence yet.")
        elif p == "EVD":
            if not fx.get("source"):
                add("E1", "error", item.file, item.line, f"{item.id}: Source is empty.")
            if not DATE_RE.match(fx.get("checked on", "")):
                add("E2", "error", item.file, item.line, f"{item.id}: 'Checked on' must be a date (YYYY-MM-DD).")
        elif p == "REQ":
            if not item.children:
                add("R1", "error", item.file, item.line, f"{item.id}: no acceptance criteria (AC-###a) under it.")
            tr = fx.get("traces to", "")
            if not split_ids(tr) and "operational" not in tr.lower():
                add("R3", "error", item.file, item.line, f"{item.id}: 'Traces to' must list a CLM, ADR or QR, or say 'operational'.")
            if "shall" not in item.body.lower():
                add("R4", "warning", item.file, item.line, f"{item.id}: no SHALL statement. Write it in EARS form.")
        elif p == "AC":
            v = fx.get("verify", "").split()[0].lower() if fx.get("verify") else ""
            if v not in VERIFY_METHODS:
                add("R2", "error", item.file, item.line, f"{item.id}: Verify must start with one of {sorted(VERIFY_METHODS)}.")
            body = item.body.lower()
            if not ("given" in body and "when" in body and "then" in body):
                add("R5", "warning", item.file, item.line, f"{item.id}: not in Given / When / Then form.")
        elif p == "QR":
            if not fx.get("target"):
                add("Q2", "error", item.file, item.line, f"{item.id}: Target is empty. Give a number or a pass/fail test.")
            if not fx.get("verify"):
                add("Q2", "error", item.file, item.line, f"{item.id}: Verify is empty.")
        elif p == "Q":
            for key in ("owner", "due", "default", "status"):
                if not fx.get(key):
                    add("Q1", "error", item.file, item.line, f"{item.id}: '{key.capitalize()}' is empty.")
            if fx.get("status") and fx["status"].split()[0] not in QUESTION_STATUS:
                add("Q1", "error", item.file, item.line, f"{item.id}: Status must be one of {sorted(QUESTION_STATUS)}.")
        elif p == "SRC":
            for key in ("location", "type", "author"):
                if not fx.get(key):
                    add("H1", "error", item.file, item.line, f"{item.id}: '{key.capitalize()}' is empty.")
            if not (DATE_RE.match(fx.get("date", "")) or fx.get("date", "").lower() == "unknown"):
                add("H1", "error", item.file, item.line, f"{item.id}: Date must be YYYY-MM-DD or 'unknown'.")
            if fx.get("read", "").split(" ")[0].lower() not in {"no", "partial", "yes"}:
                add("H1", "error", item.file, item.line, f"{item.id}: Read must start with no, partial or yes.")
        elif p == "FND":
            if fx.get("kind", "").lower() not in FINDING_KINDS:
                add("H2", "error", item.file, item.line, f"{item.id}: Kind must be one of {sorted(FINDING_KINDS)}.")
            srcs = [i for i in split_ids(fx.get("source", "")) if i.startswith("SRC-")]
            if len(srcs) != 1:
                add("H2", "error", item.file, item.line, f"{item.id}: Source must name exactly one SRC-###.")
            sd = fx.get("source date", "")
            if not (DATE_RE.match(sd) or sd.lower() == "unknown"):
                add("H2", "error", item.file, item.line, f"{item.id}: Source date must be YYYY-MM-DD or 'unknown'.")
            st = fx.get("status", "").lower()
            if st not in FINDING_STATUS:
                add("H2", "error", item.file, item.line, f"{item.id}: Status must be one of {sorted(FINDING_STATUS)}.")
            if not fx.get("context"):
                add("H2", "error", item.file, item.line, f"{item.id}: Context is empty.")
            if not fx.get("why it matters"):
                add("H2", "error", item.file, item.line, f"{item.id}: 'Why it matters' is empty.")
            if not fx.get("maps to"):
                add("H2", "error", item.file, item.line, f"{item.id}: 'Maps to' is empty. Name records, or write 'none'.")
            if st == "replaced" and not [i for i in split_ids(fx.get("replaced by", "")) if i.startswith("FND-")]:
                add("H3", "error", item.file, item.line, f"{item.id}: a replaced finding must name the FND-### that replaced it.")
            if st == "current" and not fx.get("confirmed by"):
                add("H6", "warning", item.file, item.line, f"{item.id}: not confirmed by a person yet. Records must not use it until it is.")
        elif p == "CON":
            if len([i for i in split_ids(fx.get("between", "")) if i.startswith("FND-")]) < 2:
                add("H4", "error", item.file, item.line, f"{item.id}: 'Between' must name at least two FND-### items.")
            cst = fx.get("status", "").lower()
            if cst not in CONFLICT_STATUS:
                add("H4", "error", item.file, item.line, f"{item.id}: Status must be open or resolved.")
            elif cst == "open":
                add("H5", "error", item.file, item.line, f"{item.id}: conflict still open. A person must decide it.")
            elif not fx.get("decision") or not fx.get("decided by"):
                add("H4", "error", item.file, item.line, f"{item.id}: a resolved conflict needs Decision and 'Decided by'.")
        elif p == "RSK":
            for key in ("owner", "impact", "next step"):
                if not fx.get(key):
                    add("K1", "error", item.file, item.line, f"{item.id}: '{key.capitalize()}' is empty.")

    # Research: records use only findings a person confirmed as current.
    for item in all_items.values():
        if item.id.split("-")[0] in {"SRC", "FND", "CON"}:
            continue
        for key in REF_KEYS:
            for ref in split_ids(item.fields.get(key, "")):
                fnd = all_items.get(ref)
                if ref.startswith("FND-") and fnd is not None:
                    ok = fnd.fields.get("status", "").lower() == "current" and fnd.fields.get("confirmed by")
                    if not ok:
                        add("H7", "error", item.file, item.line, f"{item.id} uses {ref}, which is not confirmed as current.")

    # Research: "Maps to" must name real records, and records nobody maps to are listed.
    record_ids = {d.front.get("id", "") for d in docs} | {"B3", "B7", "B8", "C1"}
    findings_items = [i for i in all_items.values() if i.id.startswith("FND-")]
    mapped = set()
    for item in findings_items:
        for v in re.split(r"[,;]", re.sub(r"\([^)]*\)", "", item.fields.get("maps to", ""))):
            v = v.strip()
            if not v or v.lower() == "none":
                continue
            if v not in record_ids and not ID_RE.fullmatch(v):
                add("H2", "error", item.file, item.line, f"{item.id}: 'Maps to' names '{v}', which is not a record in this package.")
            mapped.add(v)
    if findings_items:
        core = [d.front.get("id") for d in docs if d.front.get("part") in {"A", "B", "C"} and not d.front.get("id", "").startswith("ADR-")]
        unmapped = [r for r in core if r not in mapped]
        if unmapped:
            add("H9", "warning", findings_items[0].file, 0,
                f"No findings map to: {', '.join(unmapped)}. For each one the research should fill, add a Q-### to C1 with a default.")

    # Every referenced ID must exist.
    for item in all_items.values():
        for key in REF_KEYS:
            for ref in split_ids(item.fields.get(key, "")):
                if ref not in all_items:
                    add("I2", "error", item.file, item.line, f"{item.id} refers to {ref}, which does not exist.")

    # Trace: a supported or narrowed claim should be delivered by at least one requirement.
    req_refs = set()
    for item in all_items.values():
        if item.id.startswith("REQ-"):
            req_refs.update(split_ids(item.fields.get("traces to", "")))
    for item in all_items.values():
        if item.id.startswith("CLM-") and item.fields.get("status") in {"supported", "narrowed", "hypothesis"}:
            if any(i.id.startswith("REQ-") for i in all_items.values()) and item.id not in req_refs:
                add("T1", "warning", item.file, item.line, f"{item.id}: no REQ traces to this claim.")

    # Glossary words to avoid.
    avoid = {}
    for doc in docs:
        if doc.front.get("id") == "B2":
            for n, line in doc.lines:
                m = re.match(r"^\s*_?Avoid_?:\s*(.+)$", line)
                if m:
                    for w in m.group(1).split(","):
                        w = w.strip().strip("_").strip()
                        if w:
                            avoid[w.lower()] = doc.rel
    if avoid:
        for doc in docs:
            if doc.front.get("id") == "B2":
                continue
            for n, line in doc.lines:
                low = line.lower()
                for w in avoid:
                    if re.search(r"\b" + re.escape(w) + r"\b", low):
                        add("S1", "warning", doc.rel, n, f"Uses '{w}', which the glossary lists under Avoid.")

    # Grade content findings by record status. A gap in a record that is still
    # being written is "todo". It becomes an error once the record is ready, or
    # when --gate asks whether its part could be signed.
    gate_parts = GATES[gate]["parts"] if gate else set()
    file_state = {d.rel: (d.front.get("status", ""), d.front.get("part", "")) for d in docs}
    for f in findings:
        if f.rule in CONTENT_RULES and f.severity == "error":
            st, part = file_state.get(f.file, ("", ""))
            if st != "ready" and part not in gate_parts:
                f.severity = "todo"
    if gate:
        for rel, (st, part) in file_state.items():
            if part in gate_parts and st != "ready":
                add("G3", "error", rel, 1, f"Gate {gate} needs this record to be 'ready' (it is '{st}').")

    # Gates.
    if manifest and not template_mode:
        for g, rule in GATES.items():
            signed = [manifest.get(k, "") for k in rule["signers"]]
            if any(signed):
                not_ready = [rel for part in rule["parts"] for rel, st in status_by_part[part] if st != "ready"]
                if not all(signed):
                    add("G1", "error", "manifest.yaml", 0, f"Gate {g} is only partly signed. It needs: {', '.join(rule['signers'])}.")
                if not_ready:
                    add("G2", "error", "manifest.yaml", 0, f"Gate {g} is signed but these records are not 'ready': {', '.join(not_ready)}.")

    return findings, records


def progress(findings: list, records: list, manifest: dict) -> list:
    """Per-part progress: records by status, open items, and gate state."""
    rows = []
    for part in PARTS:
        rule = GATES.get(part)
        recs = [r for r in records if r[1] == part]
        if part == "R" and not recs:
            continue
        ready = sum(1 for r in recs if r[2] == "ready")
        todo = sum(1 for f in findings if f.severity == "todo" and any(f.file == r[0] for r in recs))
        errs = sum(1 for f in findings if f.severity == "error" and any(f.file == r[0] for r in recs))
        signed = all(manifest.get(k) for k in rule["signers"]) if manifest and rule else False
        if rule is None:
            state = "feeds gate A"
        elif signed:
            state = "signed"
        elif recs and ready == len(recs) and errs == 0 and all(
            r[2] == "ready" for r in records if r[1] in rule["parts"]
        ):
            state = "can be signed"
        else:
            state = "not yet"
        rows.append({"part": part, "records": len(recs), "ready": ready, "todo": todo,
                     "errors": errs, "gate": state})
    return rows


def scorecard(root: Path, findings: list, records: list, template_mode: bool,
              manifest: dict = None, gate: str = "") -> str:
    errors = [f for f in findings if f.severity == "error"]
    todos = [f for f in findings if f.severity == "todo"]
    warnings = [f for f in findings if f.severity == "warning"]
    out = []
    label = "templates" if template_mode else "handoff package"
    out.append(f"Checked {label} at {root}" + (f" for gate {gate}" if gate else ""))
    out.append(f"{len(errors)} errors, {len(todos)} to do, {len(warnings)} warnings")
    out.append("")
    if records and not template_mode:
        out.append("Progress")
        out.append(f"  {'Part':5} {'Ready':>9}  {'To do':>6}  {'Errors':>6}  Gate")
        for r in progress(findings, records, manifest or {}):
            out.append(f"  {r['part']:5} {r['ready']:>4} of {r['records']:<2}  {r['todo']:>6}  {r['errors']:>6}  {r['gate']}")
        out.append("")
    if records:
        out.append(f"{'Record':34} {'Part':5} {'Status':15} Errors  To do  Warnings")
        for rel, part, status in records:
            e = sum(1 for f in errors if f.file == rel)
            t = sum(1 for f in todos if f.file == rel)
            w = sum(1 for f in warnings if f.file == rel)
            out.append(f"{rel:34} {part:5} {status:15} {e:6}  {t:5}  {w:8}")
        out.append("")
    by_file: dict[str, list] = {}
    for f in findings:
        by_file.setdefault(f.file, []).append(f)
    for file in sorted(by_file):
        out.append(file)
        order = {"error": 0, "todo": 1, "warning": 2}
        for f in sorted(by_file[file], key=lambda x: (order[x.severity], x.line)):
            where = f":{f.line}" if f.line else ""
            out.append(f"  {f.severity.upper():7} {f.rule:3} {where:6} {f.message}")
        out.append("")
    if not findings:
        out.append("No findings. The package meets the automatic checks. A person still has to read it.")
    elif not errors and not template_mode:
        out.append("No errors. Items marked TO DO are gaps in records that are still being written.")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", nargs="?", help="Package folder (default: handoff, or templates with --templates)")
    ap.add_argument("--templates", action="store_true", help="Check the kit's templates instead of a package")
    ap.add_argument("--json", action="store_true", help="Print findings as JSON")
    ap.add_argument("--strict", action="store_true", help="Fail on warnings too")
    ap.add_argument("--gate", choices=sorted(GATES), help="Hold the gate's parts to the full bar, as before signing")
    args = ap.parse_args(argv)
    root = Path(args.path or ("templates" if args.templates else "handoff"))
    findings, records = check_package(root, template_mode=args.templates, gate=args.gate or "")
    mpath = root / "manifest.yaml"
    manifest = parse_flat_yaml(mpath.read_text(encoding="utf-8")) if mpath.exists() else {}
    if args.json:
        print(json.dumps({
            "findings": [f.__dict__ for f in findings],
            "records": [{"file": r[0], "part": r[1], "status": r[2]} for r in records],
            "progress": [] if args.templates else progress(findings, records, manifest),
        }, indent=2))
    else:
        print(scorecard(root, findings, records, args.templates, manifest, args.gate or ""))
    errors = any(f.severity == "error" for f in findings)
    warnings = any(f.severity == "warning" for f in findings)
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
