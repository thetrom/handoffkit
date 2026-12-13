#!/usr/bin/env python3
"""Import an existing glossary or folder of decision records into a handoff package in one pass.

Uses only the Python standard library (3.9+). It never invents a value: fields the
source does not give (such as who made a decision) are left empty and listed at the
end, so a person can fill them in one batch.

Usage:
    python tools/handoff_import.py glossary path/to/GLOSSARY.md            # writes handoff/B2-glossary.md
    python tools/handoff_import.py adr path/to/adr/                        # writes handoff/B3-decisions/ADR-*.md
    python tools/handoff_import.py adr path/to/adr/ --dest other/folder --force
    python tools/handoff_import.py adr path/to/adr/ --working sender --manifest handoff/manifest.yaml

Records name roles, not people. A "Decided by: <name>" line becomes the role that the
manifest maps to that name (for example "sender_lead: Dana" gives "sender-lead").
A name the manifest does not map is left out of the record and listed at the end.

Glossary formats read:  "**Term**:" or "**Term**" lines, "### Term" headings,
                        "_Avoid_:" or "Avoid:" lines, and "## Group" headings.
Decision record formats read: files named NNNN-*.md or ADR-NNNN-*.md with a "# Title",
                        an optional "Status: ..." line (accepted, proposed, superseded,
                        rejected, with an optional date), an optional "Decided by: ..."
                        line (a name or role, with an optional date), and any body.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

ADR_STATUS = {"proposed", "accepted", "superseded", "rejected"}
MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}


def today() -> str:
    return dt.date.today().isoformat()


def parse_date(text: str) -> str:
    """Find a date in text. Returns YYYY-MM-DD or ''."""
    m = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", text)
    if m:
        return m.group(0)
    m = re.search(r"\b([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2}),?\s+(\d{4})\b", text)
    if m and m.group(1).lower() in MONTHS:
        return f"{int(m.group(3)):04d}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}"
    m = re.search(r"\b(\d{1,2})\s+([A-Za-z]{3})[a-z]*\.?\s+(\d{4})\b", text)
    if m and m.group(2).lower() in MONTHS:
        return f"{int(m.group(3)):04d}-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"
    return ""


ROLE_KEYS = {"sender_lead": "sender-lead", "sender_team": "sender-team", "writer": "writer",
             "receiver_lead": "receiver-lead", "receiver_team": "receiver-team"}
ROLES = set(ROLE_KEYS.values())


def read_manifest(path: Path) -> dict:
    data = {}
    if path and path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^([A-Za-z0-9_]+):\s*(.*?)\s*(?:#.*)?$", line)
            if m:
                data[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return data


def people_to_roles(manifest: dict) -> dict:
    """Map each person named in the manifest to a role. 'role_<name>: person' adds a custom role."""
    out = {}
    for key, value in manifest.items():
        role = ROLE_KEYS.get(key) or (key[5:].replace("_", "-") if key.startswith("role_") else "")
        if role and value:
            out.setdefault(value.strip().lower(), role)
    return out


def to_role(who: str, mapping: dict) -> str:
    """Return the role for a name or role, or '' when the manifest does not map it."""
    w = who.strip().strip("*").strip().lower()
    if w in ROLES or w in mapping.values():
        return w
    return mapping.get(w, "")


def existing_working(path: Path) -> str:
    if path.exists():
        m = re.search(r"^working:\s*(\S+)", path.read_text(encoding="utf-8"), re.MULTILINE)
        if m:
            return m.group(1)
    return ""


def front_matter(fields: dict) -> str:
    lines = ["---"] + [f"{k}: {v}".rstrip() for k, v in fields.items()] + ["---", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------- glossary

def import_glossary(src: Path, dest: Path, force: bool, working: str = "sender") -> list:
    """Convert a glossary. Returns a list of notes for the person."""
    if dest.exists() and not force and "[Fill in" not in dest.read_text(encoding="utf-8"):
        raise SystemExit(f"{dest} already has content. Use --force to replace it.")
    text = src.read_text(encoding="utf-8")
    out, notes, about = [], [], []
    terms = 0
    current = None  # term being written
    for raw in text.splitlines():
        line = raw.rstrip()
        if line.startswith("# "):
            continue  # document title
        m_group = re.match(r"^##\s+(.+)$", line)
        m_bold = re.match(r"^\*\*(.+?)\*\*:?\s*(.*)$", line)
        m_head = re.match(r"^###\s+(.+)$", line)
        m_avoid = re.match(r"^_?Avoid_?:\s*(.*)$", line)
        if m_group:
            out += ["", f"## {m_group.group(1).strip()}"]
            current = None
        elif m_head or m_bold:
            term = (m_head or m_bold).group(1).strip().rstrip(":")
            out += ["", f"### {term}"]
            terms += 1
            current = term
            rest = m_bold.group(2).strip() if m_bold else ""
            if rest:
                out.append(rest)
        elif m_avoid:
            out.append(f"Avoid: {m_avoid.group(1).strip()}")
        elif line.strip() and current is None and not any(x.startswith("## ") for x in out):
            about.append(line.strip())
        elif line.strip():
            out.append(line)
        elif out and out[-1] != "":
            pass  # keep terms compact; blank lines are added before headings
    fields = {
        "id": "B2", "title": "Glossary", "part": "B", "owner_side": "both", "status": "draft",
        "working": existing_working(dest) or working, "owner": "", "reviewed_by": "", "reviewed_on": "", "updated": today(),
        "imported_from": str(src),
    }
    body = [
        "# B2. Glossary",
        "",
        f"> Imported from `{src}` on {today()} by tools/handoff_import.py. Check each definition.",
        "> Words listed under \"Avoid:\" are checked across the package. If a word is fine",
        "> outside its own term, add it to the \"Allow:\" line below.",
        "",
        "Allow:",
    ] + (["", "## About", ""] + about if about else []) + out + ["", "## Words that cause trouble with readers", "", "[Fill in.]", ""]
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(front_matter(fields) + "\n".join(body), encoding="utf-8")
    notes.append(f"Glossary: {terms} terms written to {dest}.")
    return notes


# ---------------------------------------------------------------- decisions

def import_adrs(src: Path, dest: Path, force: bool, working: str = "sender", manifest: dict = None) -> list:
    mapping = people_to_roles(manifest or {})
    files = sorted(p for p in src.glob("*.md") if re.match(r"^(ADR-)?\d{4}-", p.name, re.IGNORECASE))
    if not files:
        raise SystemExit(f"No files named NNNN-*.md or ADR-NNNN-*.md in {src}.")
    dest.mkdir(parents=True, exist_ok=True)
    rows = []
    for path in files:
        m = re.match(r"^(?:ADR-)?(\d{4})-(.+)\.md$", path.name, re.IGNORECASE)
        num, slug = m.group(1), m.group(2)
        out_path = dest / f"ADR-{num}-{slug}.md"
        if out_path.exists() and not force:
            rows.append((f"ADR-{num}", "skipped: already exists (use --force)", "", ""))
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        title, status, date, body = slug.replace("-", " "), "", "", []
        decided_by, decider_text = "", ""
        for line in lines:
            if line.startswith("# ") and title == slug.replace("-", " "):
                title = line[2:].strip()
                continue
            ms = re.match(r"^\*{0,2}Status\*{0,2}:\s*(.+)$", line.strip(), re.IGNORECASE)
            if ms and not status:
                word = ms.group(1).strip().split()[0].strip(".,;()").lower()
                status = word if word in ADR_STATUS else ""
                date = parse_date(ms.group(1))
                note = ms.group(1).strip()
                if note.lower().rstrip(".") not in ADR_STATUS:
                    body.append(f"Original status line: {note}")
                continue
            mb = re.match(r"^\*{0,2}Decided by\*{0,2}:\s*(.+)$", line.strip(), re.IGNORECASE)
            if mb and not decider_text:
                decider_text = mb.group(1).strip()
                who = re.split(r"[,;(]", decider_text, maxsplit=1)[0].strip().rstrip(".")
                decided_by = to_role(who, mapping)
                if not decided_by:
                    decider_text = who
                if not date:
                    date = parse_date(decider_text if decided_by else mb.group(1))
                rest = re.search(r"\((.+)\)", mb.group(1))
                if rest:
                    note = re.sub(re.escape(who), decided_by or "the decider", rest.group(1), flags=re.IGNORECASE).strip()
                    body.append(f"Decision note: {note}")
                continue
            md = re.match(r"^\*{0,2}Date\*{0,2}:\s*(.+)$", line.strip(), re.IGNORECASE)
            if md and not date:
                date = parse_date(md.group(1))
                continue
            body.append(line)
        while body and not body[0].strip():
            body.pop(0)
        fields = {
            "id": f"ADR-{num}", "title": title, "part": "B", "owner_side": "both", "status": "draft",
            "adr_status": status or "proposed", "decided_by": decided_by, "decided_on": date,
            "working": existing_working(out_path) or working,
            "receiver_may_change": "needs sign-off", "owner": "", "reviewed_by": "", "reviewed_on": "",
            "updated": today(), "imported_from": str(path),
        }
        missing = []
        if not decided_by:
            missing.append(f"decided_by (source names '{decider_text}': map that person to a role in the manifest, then re-run)"
                           if decider_text else "decided_by")
        if not date:
            missing.append("decided_on")
        if not status:
            missing.append("adr_status (set to 'proposed' until a person confirms)")
        missing.append("receiver_may_change (set to 'needs sign-off', the safe default)")
        text = front_matter(fields) + f"# {title}\n\n> Imported from `{path}` on {today()}. Sections are kept as written.\n\n" + "\n".join(body) + "\n"
        out_path.write_text(text, encoding="utf-8")
        rows.append((f"ADR-{num}", title, date or "missing", "; ".join(missing)))
    notes = [f"Decisions: {len([r for r in rows if not r[1].startswith('skipped')])} written to {dest}.", "",
             "Fields for a person to fill in, in one pass:", "",
             "| ADR | Title | Decided on | Missing or defaulted |", "| --- | --- | --- | --- |"]
    notes += [f"| {a} | {t} | {d} | {m} |" for a, t, d, m in rows]
    return notes


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["glossary", "adr"])
    ap.add_argument("source", help="Glossary file, or folder of decision records")
    ap.add_argument("--dest", help="Output file (glossary) or folder (adr). Default: inside handoff/")
    ap.add_argument("--force", action="store_true", help="Replace files that already exist")
    ap.add_argument("--working", default="sender", choices=["sender", "receiver", "both", "none"],
                    help="Who is working on the imported records (default: sender). A value already in a replaced file is kept.")
    ap.add_argument("--manifest", default="handoff/manifest.yaml", help="Manifest that maps people to roles")
    args = ap.parse_args(argv)
    src = Path(args.source)
    if args.kind == "glossary":
        notes = import_glossary(src, Path(args.dest or "handoff/B2-glossary.md"), args.force, args.working)
    else:
        notes = import_adrs(src, Path(args.dest or "handoff/B3-decisions"), args.force, args.working,
                           read_manifest(Path(args.manifest)))
    print("\n".join(notes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
