#!/usr/bin/env python3
"""Check a handoff package against the quality bar in QUALITY-BAR.md.

Uses only the Python standard library (3.9+).

Run it at any time, from the first empty copy to the final sign-off.

- Records with status "ready" are held to the full bar: a gap is an ERROR.
- Records still in "draft" or "needs-revision" get the same checks, but a gap is
  listed as TO DO and does not fail the run. The progress table shows how far
  each part has come.
- Records with status "not-yet" (left for later on purpose, with a reason) are
  skipped. Use it for Part A records when there is no prototype yet.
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
import datetime as dt
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

RECORD_STATUS = {"not-yet", "draft", "ready", "needs-revision"}
STAGES = {"design", "prototype", "validated", "production"}
HANDOFF_STATES = {"not-started", "in-motion", "receiver-owns", "done"}

# Records name roles, never people. The manifest maps each role to a person once.
# Built-in roles and the manifest key that names who fills each one:
BUILT_IN_ROLES = {
    "sender-lead": "sender_lead",
    "sender-team": "sender_team",
    "writer": "writer",
    "receiver-lead": "receiver_lead",
    "receiver-team": "receiver_team",
}
# Fields that name who did something. Front matter keys, and item fields.
ROLE_FRONT_KEYS = ("owner", "reviewed_by", "decided_by")
ROLE_ITEM_KEYS = ("owner", "confirmed by", "decided by")


def roles_from_manifest(manifest: dict) -> dict:
    """Return {role: person} from the manifest. Custom roles use 'role_<name>: person'."""
    roles = {r: manifest.get(k, "") for r, k in BUILT_IN_ROLES.items()}
    for k, v in manifest.items():
        if k.startswith("role_") and len(k) > 5:
            roles[k[5:].replace("_", "-").lower()] = v
    return roles


def role_of(value: str) -> str:
    """The role part of a field such as 'sender-lead, 2026-12-13'. 'Receiver lead' reads as 'receiver-lead'."""
    head = re.split(r"[,;(]", value, maxsplit=1)[0].strip().lower()
    return head if head in {"not set", "none"} else re.sub(r"[\s_]+", "-", head)
WORKING = {"sender", "receiver", "both", "none"}
CLAIM_STATUS = {"hypothesis", "supported", "narrowed", "rejected"}
QUESTION_STATUS = {"open", "answered", "dropped"}
VERIFY_METHODS = {"test", "demo", "inspection", "analysis"}
OWNER_SIDES = {"sender", "receiver", "both"}
ADR_STATUS = {"proposed", "accepted", "superseded", "rejected"}
RECEIVER_MAY_CHANGE = {"yes", "needs sign-off"}

# Item IDs that appear as headings, for example "### REQ-014 Read-only connection".
ITEM_PREFIXES = ["CLM", "EVD", "REQ", "AC", "QR", "Q", "RSK", "RUN", "ADR", "SRC", "FND", "CON"]
FINDING_KINDS = {"fact", "decision", "promise", "requirement", "risk", "question", "status", "observation"}
FINDING_STATUS = {"current", "replaced", "unknown"}
CONFLICT_STATUS = {"open", "resolved"}
REF_KEYS = ("traces to", "evidence", "blocks", "related", "requirements", "source", "between", "replaced by", "from", "version of")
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
            if rest.startswith("[Fill in"):
                # An empty template entry. It is not a real item yet.
                current = None
                continue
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


def parse_when(value: str):
    """'2026-12-13' or '2026-12-13 14:05' -> datetime (end of day when no time is given)."""
    value = (value or "").strip()
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            d = dt.datetime.strptime(value[:16] if "%H" in fmt else value[:10], fmt)
            return d if "%H" in fmt else d.replace(hour=23, minute=59)
        except ValueError:
            continue
    return None


def source_mtime(location: str, root: Path):
    """When a source's Location is a file or folder we can reach, return when it last changed."""
    m = re.search(r"(?:^|\s)((?:/|\./|\.\./|[\w.-]+/)[^\s,;()]*)", location or "")
    if not m:
        return None
    raw = m.group(1).rstrip(".")
    for base in (Path("."), root, root.parent):
        p = Path(raw) if raw.startswith("/") else base / raw
        try:
            if p.is_file():
                return dt.datetime.fromtimestamp(p.stat().st_mtime)
            if p.is_dir():
                times = [f.stat().st_mtime for f in p.rglob("*") if f.is_file()]
                return dt.datetime.fromtimestamp(max(times)) if times else None
        except OSError:
            return None
    return None


BATCH_RE = re.compile(r"^\s*Confirmed:\s*(.+?)\s+by\s+(.+)$", re.IGNORECASE)


def expand_ids(spec: str) -> list:
    """'FND-001 to FND-004, FND-009' -> list of IDs."""
    out = []
    for part in re.split(r",|\band\b", spec):
        m = re.search(r"([A-Z]+)-(\d{3})\s+to\s+\1-(\d{3})", part.strip())
        if m:
            out += [f"{m.group(1)}-{i:03d}" for i in range(int(m.group(2)), int(m.group(3)) + 1)]
        else:
            out += re.findall(r"\b[A-Z]+-\d{3}\b", part)
    return out


def apply_batch_confirmations(docs: list, items: dict) -> None:
    """A person may confirm many findings in one line. They become current and confirmed."""
    for doc in docs:
        if doc.front.get("id") != "FND":
            continue
        for _, line in doc.lines:
            m = BATCH_RE.match(line)
            if not m or line.lower().startswith("confirmed by"):
                continue
            spec, who = m.group(1), m.group(2).strip()
            keep, _, skip = spec.partition(" except ")
            ids = set(expand_ids(keep)) - set(expand_ids(skip))
            for iid in ids:
                it = items.get(iid)
                if it is None or not iid.startswith("FND-"):
                    continue
                if not it.fields.get("confirmed by"):
                    it.fields["confirmed by"] = who
                if it.fields.get("status", "").lower() in {"", "unknown"}:
                    it.fields["status"] = "current"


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
        if manifest.get("stage") and manifest["stage"] not in STAGES:
            add("M3", "warning", "manifest.yaml", 0, f"stage '{manifest['stage']}' is not one of {sorted(STAGES)}.")
        hs = manifest.get("handoff_state", "")
        if hs and hs not in HANDOFF_STATES:
            add("M4", "warning", "manifest.yaml", 0, f"handoff_state '{hs}' is not one of {sorted(HANDOFF_STATES)}.")
        if hs == "receiver-owns" and not all(manifest.get(k) for k in GATES["B"]["signers"]):
            add("W2", "warning", "manifest.yaml", 0, "handoff_state is 'receiver-owns' but gate B is not signed. Sign gate B or set handoff_state to 'in-motion'.")
        if hs == "done" and not manifest.get("gate_c_signed_by"):
            add("W2", "warning", "manifest.yaml", 0, "handoff_state is 'done' but gate C is not signed.")

    docs = []
    for path in sorted(root.rglob("*.md")):
        rel = str(path.relative_to(root))
        if is_freeform(rel):
            continue
        docs.append(load_doc(path, root))

    records.extend((d.rel, d.front.get("part", ""), d.front.get("status", ""), d.front.get("working", "")) for d in docs)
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
        working = f.get("working", "")
        if working and working not in WORKING:
            add("F7", "warning", doc.rel, 1, f"working '{working}' is not one of {sorted(WORKING)}.")
        if working in {"receiver", "both"} and manifest.get("handoff_state", "not-started") == "not-started" and not template_mode:
            add("W1", "warning", doc.rel, 1, "The receiver is working on this record, but the manifest says handoff_state is 'not-started'. A person should set it to 'in-motion'.")
        if status == "not-yet" and not f.get("reason"):
            add("F6", "warning", doc.rel, 1, "Status is 'not-yet'. Add a one-line 'reason' to the front matter.")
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

    # Batch confirmation lines in findings.md, for example:
    #   Confirmed: FND-001 to FND-024 except FND-008, FND-017 by sender-lead, 2026-12-13
    apply_batch_confirmations(docs, all_items)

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
            if not DATE_RE.match(fx.get("checked on", "")[:10]):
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
                    add("Q1", "error", item.file, item.line, f"{item.id}: '{key.capitalize()}' is empty. For no date, write 'Due: not set'.")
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
            read_on, changed = fx.get("read on", ""), fx.get("date", "")
            mtime = source_mtime(fx.get("location", ""), root)
            read_at = parse_when(read_on)
            if mtime and read_at and mtime > read_at:
                add("H10", "todo", item.file, item.line,
                    f"{item.id}: the file changed on {mtime:%Y-%m-%d %H:%M}, after it was read on {read_on}. Read it again for new findings.")
            elif DATE_RE.match(read_on) and DATE_RE.match(changed) and changed > read_on:
                add("H10", "todo", item.file, item.line, f"{item.id}: changed on {changed}, after it was read on {read_on}. Read it again for new findings.")
        elif p == "FND":
            if fx.get("kind", "").lower() not in FINDING_KINDS:
                add("H2", "error", item.file, item.line, f"{item.id}: Kind must be one of {sorted(FINDING_KINDS)}.")
            srcs = [i for i in split_ids(fx.get("source", "")) if i.startswith("SRC-")]
            if not srcs:
                add("H2", "error", item.file, item.line, f"{item.id}: Source must name at least one SRC-###.")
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
            if st in {"current", "unknown"} and not fx.get("confirmed by"):
                add("H6", "todo", item.file, item.line, f"{item.id}: not confirmed by a person yet. Records must not use it until it is.")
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

    # Roles: records name roles, and the manifest names the people.
    roles = roles_from_manifest(manifest)
    people = {v.strip().lower(): r for r, v in roles.items() if v.strip()}
    def check_role(value, file, line, label):
        r = role_of(value)
        if r in {"", "not set", "none"} or r.startswith("[fill"):
            return
        if r in roles:
            return
        r_name = re.split(r"[,;(]", value, maxsplit=1)[0].strip().lower()
        if r_name in people:
            r = r_name
            add("N1", "warning", file, line, f"{label} names the person '{value.split(',')[0].strip()}'. Use the role '{people[r]}'; the manifest maps it to the person.")
        else:
            add("N2", "warning", file, line, f"{label} '{value.split(',')[0].strip()}' is not a role. Use one of: {', '.join(sorted(roles))}, or add 'role_<name>: person' to the manifest.")
    for doc in docs:
        for key in ROLE_FRONT_KEYS:
            check_role(doc.front.get(key, ""), doc.rel, 1, key)
    for item in all_items.values():
        for key in ROLE_ITEM_KEYS:
            check_role(item.fields.get(key, ""), item.file, item.line, f"{item.id} {key.capitalize()}")

    # Research: records use only findings a person confirmed as current.
    # This covers fields and plain text alike.
    for doc in docs:
        if doc.front.get("part") == "R":
            continue
        seen = set()
        for n, line in doc.lines:
            for ref in re.findall(r"\bFND-\d{3}\b", line):
                fnd = all_items.get(ref)
                if fnd is None or ref in seen:
                    continue
                seen.add(ref)
                ok = fnd.fields.get("status", "").lower() == "current" and fnd.fields.get("confirmed by")
                if not ok:
                    add("H7", "error", doc.rel, n, f"Uses {ref}, which a person has not confirmed as current.")

    # Research: "Maps to" must name real records, and records nobody maps to are listed.
    record_ids = {d.front.get("id", "").upper() for d in docs} | {"B3", "B7", "B8", "C1"}
    # File names work too: "evidence" for EVD, "snapshot" for SNAP.
    record_ids |= {Path(d.rel).stem.upper() for d in docs}
    findings_items = [i for i in all_items.values() if i.id.startswith("FND-")]
    mapped = set()
    for item in findings_items:
        for v in re.split(r"[,;]", re.sub(r"\([^)]*\)", "", item.fields.get("maps to", ""))):
            v = v.strip()
            if not v or v.lower() == "none":
                continue
            v = v.upper()
            if v not in record_ids and not ID_RE.fullmatch(v):
                add("H2", "error", item.file, item.line, f"{item.id}: 'Maps to' names '{v}', which is not a record in this package.")
            mapped.add(v)
    if findings_items:
        core = [d.front.get("id") for d in docs if d.front.get("part") in {"A", "B", "C"} and not d.front.get("id", "").startswith("ADR-")]
        not_yet = {d.front.get("id") for d in docs if d.front.get("status") == "not-yet"}
        if not (manifest.get("receiver_team") or manifest.get("receiver_lead")):
            # No receiving team yet, so its records are not expected to have findings.
            not_yet |= {d.front.get("id") for d in docs if d.front.get("owner_side") == "receiver"}
        unmapped = [r for r in core if r.upper() not in mapped and r not in not_yet]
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

    # Glossary words to avoid. Research and evidence quote their sources, so
    # they are skipped. Field labels, paths, links and code are ignored.
    # B2 may list words that are fine elsewhere under "Allow:".
    avoid, allow, terms = {}, set(), set()
    for doc in docs:
        if doc.front.get("id") == "B2":
            for n, line in doc.lines:
                mt = re.match(r"^###\s+(.+)$", line)
                if mt:
                    terms.add(mt.group(1).strip().lower())
                m = re.match(r"^\s*_?(Avoid|Allow)_?:\s*(.+)$", line)
                if not m:
                    continue
                words = re.sub(r"\([^)]*\)", "", m.group(2))
                for w in words.split(","):
                    w = w.strip().strip("_*").strip().lower()
                    if not w:
                        continue
                    if m.group(1) == "Avoid":
                        avoid[w] = doc.rel
                    else:
                        allow.add(w)
    for w in allow:
        avoid.pop(w, None)
    if avoid:
        # C1 discusses words on purpose, and evidence quotes its sources.
        skip_ids = {"B2", "EVD", "C1"}
        # Glossary terms that contain an avoided word ("Experiment request") are fine.
        multi = sorted((t for t in terms if " " in t), key=len, reverse=True)
        for doc in docs:
            if doc.front.get("id") in skip_ids or doc.front.get("part") == "R":
                continue
            hits: dict[str, list] = {}
            in_rejected = False
            for n, line in doc.lines:
                if line.startswith("#"):
                    # Decision records list rejected names on purpose.
                    in_rejected = bool(re.search(r"considered|rejected|options|alternatives", line, re.IGNORECASE))
                    continue  # headings come from the kit's templates
                if in_rejected:
                    continue
                text = re.sub(r"`[^`]*`", " ", line)
                text = re.sub(r"\S*(?:/|\\|https?:)\S*", " ", text)
                text = re.sub(r"^\s*[-*]?\s*[A-Z][A-Za-z ]{1,30}:", " ", text)
                low = text.lower()
                for t in multi:
                    low = low.replace(t, " ")
                for w in avoid:
                    if re.search(r"\b" + re.escape(w) + r"\b", low):
                        hits.setdefault(w, []).append(n)
            for w, lines_ in hits.items():
                shown = ", ".join(str(x) for x in lines_[:6]) + (" ..." if len(lines_) > 6 else "")
                add("S1", "warning", doc.rel, lines_[0],
                    f"Uses '{w}' {len(lines_)} time(s) (lines {shown}). The glossary lists it under Avoid. If it is fine here, add it to an 'Allow:' line in B2.")

    # Grade content findings by record status. A gap in a record that is still
    # being written is "todo". It becomes an error once the record is ready, or
    # when --gate asks whether its part could be signed.
    gate_parts = GATES[gate]["parts"] if gate else set()
    file_state = {d.rel: (d.front.get("status", ""), d.front.get("part", "")) for d in docs}
    # At the design stage there is no code, demo or trial yet. A record left
    # "not-yet" with a reason is the expected state, even for a gate.
    design = manifest.get("stage", "") == "design"
    accepted_later = {d.rel for d in docs if design and d.front.get("status") == "not-yet" and d.front.get("reason")}
    if not gate or accepted_later:
        findings[:] = [f for f in findings
                       if not (f.rule not in {"F6", "G1", "G2"} and file_state.get(f.file, ("", ""))[0] == "not-yet"
                               and (not gate or f.file in accepted_later))]
    for f in findings:
        if f.rule in CONTENT_RULES and f.severity == "error":
            st, part = file_state.get(f.file, ("", ""))
            if st != "ready" and part not in gate_parts:
                f.severity = "todo"
    if gate:
        for rel, (st, part) in file_state.items():
            if part in gate_parts and st != "ready" and rel not in accepted_later:
                add("G3", "error", rel, 1, f"Gate {gate} needs this record to be 'ready' (it is '{st}').")

    # Gates.
    if manifest and not template_mode:
        for g, rule in GATES.items():
            signed = [manifest.get(k, "") for k in rule["signers"]]
            if any(signed):
                not_ready = [rel for part in rule["parts"] for rel, st in status_by_part[part]
                             if st != "ready" and rel not in accepted_later]
                if not all(signed):
                    add("G1", "error", "manifest.yaml", 0, f"Gate {g} is only partly signed. It needs: {', '.join(rule['signers'])}.")
                if not_ready:
                    add("G2", "error", "manifest.yaml", 0, f"Gate {g} is signed but these records are not 'ready': {', '.join(not_ready)}.")

    return findings, records


def progress(findings: list, records: list, manifest: dict) -> list:
    """Per-part progress: records by status, open items, and gate state."""
    design = (manifest or {}).get("stage") == "design"
    def done(status):
        return status == "ready" or (design and status == "not-yet")
    rows = []
    for part in PARTS:
        rule = GATES.get(part)
        recs = [r for r in records if r[1] == part]
        if part == "R" and not recs:
            continue
        ready = sum(1 for r in recs if r[2] == "ready")
        later = sum(1 for r in recs if r[2] == "not-yet")
        todo = sum(1 for f in findings if f.severity == "todo" and any(f.file == r[0] for r in recs))
        errs = sum(1 for f in findings if f.severity == "error" and any(f.file == r[0] for r in recs))
        signed = all(manifest.get(k) for k in rule["signers"]) if manifest and rule else False
        if rule is None:
            state = "feeds gate A"
        elif signed:
            state = "signed"
        elif recs and errs == 0 and all(done(r[2]) for r in records if r[1] in rule["parts"]):
            state = "can be signed"
        else:
            state = "not yet"
        rows.append({"part": part, "records": len(recs), "ready": ready, "not_yet": later,
                     "todo": todo, "errors": errs, "gate": state})
    return rows


STATE_TEXT = {
    "not-started": "only the sender is working",
    "in-motion": "both teams are working before every gate is signed. Unsigned gates are expected",
    "receiver-owns": "the receiver leads; the sender answers questions",
    "done": "the transfer is accepted",
}


def handoff_lines(manifest: dict) -> list:
    """Who is working and where the handoff stands, as the manifest declares it."""
    hs = manifest.get("handoff_state", "")
    if not hs:
        return []
    def team(side):
        name = manifest.get(f"{side}_team") or manifest.get(f"{side}_lead") or "not named"
        members = manifest.get(f"{side}_members")
        return f"{name} ({members})" if members else name
    lines = [f"  Handoff: {hs}, {STATE_TEXT.get(hs, 'unknown state')}."]
    lines.append(f"  Sender: {team('sender')}. Receiver: {team('receiver')}"
                 + (f", started {manifest['receiver_started_on']}." if manifest.get("receiver_started_on") else "."))
    if manifest.get("state_note"):
        lines.append(f"  Note: {manifest['state_note']}")
    return lines


def research_summary(root: Path) -> dict:
    """Counts for the research part, read straight from its files."""
    out = {"findings": 0, "confirmed": 0, "open_conflicts": 0, "sources": 0, "sources_unread": 0}
    rdir = root / "research"
    if not rdir.is_dir():
        return {}
    docs = [load_doc(rdir / n, root) for n in ("findings.md", "conflicts.md", "sources.md") if (rdir / n).exists()]
    items = {}
    for d in docs:
        for it in collect_items(d):
            items[it.id] = it
    apply_batch_confirmations(docs, items)
    for item in items.values():
        fx, pre = item.fields, item.id.split("-")[0]
        if pre == "FND":
            out["findings"] += 1
            if fx.get("status", "").lower() in {"current", "replaced"} and fx.get("confirmed by"):
                out["confirmed"] += 1
        elif pre == "CON" and fx.get("status", "").lower() == "open":
            out["open_conflicts"] += 1
        elif pre == "SRC":
            out["sources"] += 1
            if fx.get("read", "").lower().startswith("no") and not fx.get("version of"):
                out["sources_unread"] += 1
    return out if any(out.values()) else {}


def scorecard(root: Path, findings: list, records: list, template_mode: bool,
              manifest: dict = None, gate: str = "") -> str:
    research = {} if template_mode else research_summary(root)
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
        out.append(f"  {'Part':5} {'Ready':>9}  {'Not yet':>7}  {'To do':>6}  {'Errors':>6}  Gate")
        for r in progress(findings, records, manifest or {}):
            out.append(f"  {r['part']:5} {r['ready']:>4} of {r['records']:<2}  {r['not_yet']:>7}  {r['todo']:>6}  {r['errors']:>6}  {r['gate']}")
        if research:
            out.append(f"  Research: {research['confirmed']} of {research['findings']} findings confirmed by a person, "
                       f"{research['open_conflicts']} conflicts open, {research['sources_unread']} of {research['sources']} sources not read.")
        if manifest and manifest.get("stage"):
            out.append(f"  Stage: {manifest['stage']}")
        if manifest:
            out.extend(handoff_lines(manifest))
        out.append("")
    if records:
        out.append(f"{'Record':44} {'Part':5} {'Status':15} {'Working':9} Errors  To do  Warnings")
        for rel, part, status, working in records:
            e = sum(1 for f in errors if f.file == rel)
            t = sum(1 for f in todos if f.file == rel)
            w = sum(1 for f in warnings if f.file == rel)
            out.append(f"{rel:44} {part:5} {status:15} {working or '-':9} {e:6}  {t:5}  {w:8}")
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
            "records": [{"file": r[0], "part": r[1], "status": r[2], "working": r[3]} for r in records],
            "handoff": {k: manifest.get(k, "") for k in ("handoff_state", "state_note", "sender_team", "sender_lead",
                        "sender_members", "receiver_team", "receiver_lead", "receiver_members", "receiver_started_on")},
            "progress": [] if args.templates else progress(findings, records, manifest),
            "research": {} if args.templates else research_summary(root),
        }, indent=2))
    else:
        print(scorecard(root, findings, records, args.templates, manifest, args.gate or ""))
    errors = any(f.severity == "error" for f in findings)
    warnings = any(f.severity == "warning" for f in findings)
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
