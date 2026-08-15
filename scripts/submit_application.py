#!/usr/bin/env python3
"""Explicitly archive an exported resume after the user submits it."""

import argparse
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from draft_resume import STATE_RE, draft_state
from export_resume import approved_source


REQUIRED = ("job-description.md", "resume-draft.md", "evidence-map.md", "ats-review.md", "application.md", "resume.docx", "resume.pdf")


def slug(value):
    value = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    if not value:
        raise ValueError("Company and role must contain letters or numbers.")
    return value


def default_root(draft_dir):
    draft_dir = Path(draft_dir).resolve()
    return next((parent for parent in (draft_dir, *draft_dir.parents) if (parent / "user_data").exists()), draft_dir.parent)


def next_version(archives, company, role):
    versions = []
    for path in archives.glob(f"*--{company}--{role}/v*"):
        match = re.fullmatch(r"v(\d+)", path.name)
        if match:
            versions.append(int(match.group(1)))
    return max(versions, default=0) + 1


def append_history(path, submitted_at, company, role, application_id, archive):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# Application History\n\n| Submitted | Company | Role | Status | Application ID | Archive |\n| --- | --- | --- | --- | --- | --- |\n", encoding="utf-8")
    with path.open("a", encoding="utf-8") as history:
        history.write(f"| {submitted_at} | {company} | {role} | SUBMITTED | {application_id} | {archive} |\n")


def application_history(root, company=None, role=None, date=None, application_id=None):
    """Return submitted-history rows filtered by any supplied field."""
    history = Path(root) / "user_data" / "application-history.md"
    if not history.exists():
        return []
    rows = []
    for line in history.read_text(encoding="utf-8").splitlines():
        values = [value.strip() for value in line.strip().strip("|").split("|")]
        if len(values) != 6 or values[0] in {"Submitted", "---"}:
            continue
        row = dict(zip(("submitted_at", "company", "role", "status", "application_id", "archive"), values))
        if ((company is None or row["company"] == company) and (role is None or row["role"] == role)
                and (date is None or row["submitted_at"].startswith(date)) and (application_id is None or row["application_id"] == application_id)):
            rows.append(row)
    return rows


def submit(draft_dir, company, role, *, confirmed=False, root=None, submitted_at=None):
    if not confirmed:
        raise PermissionError("Explicit confirmation of submission is required.")
    draft_dir = Path(draft_dir)
    if draft_state(draft_dir) != "EXPORTED":
        raise PermissionError("EXPORTED is required before submission.")
    approved_source(draft_dir)
    missing = [name for name in REQUIRED if not (draft_dir / name).is_file()]
    if missing:
        raise FileNotFoundError("Exported submission set is incomplete: " + ", ".join(missing))

    root = Path(root) if root else default_root(draft_dir)
    company_slug, role_slug = slug(company), slug(role)
    timestamp = submitted_at or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    day = timestamp[:10]
    archives = root / "outputs" / "applications"
    version = next_version(archives, company_slug, role_slug)
    application_id = f"{day}--{company_slug}--{role_slug}--v{version}"
    archive = archives / f"{day}--{company_slug}--{role_slug}" / f"v{version}"

    record_path = draft_dir / "application.md"
    record = record_path.read_text(encoding="utf-8")
    record = STATE_RE.sub("- state: SUBMITTED", record, count=1)
    record += f"- company: {company}\n- role: {role}\n- submitted-at: {timestamp}\n- application-id: {application_id}\n"
    record_path.write_text(record, encoding="utf-8")
    archive.mkdir(parents=True, exist_ok=False)
    for name in REQUIRED:
        shutil.copy2(draft_dir / name, archive / name)
    archived_record = (archive / "application.md").read_text(encoding="utf-8")
    (archive / "application.md").write_text(STATE_RE.sub("- state: ARCHIVED", archived_record, count=1) + f"- archive-path: {archive}\n", encoding="utf-8")
    for path in archive.iterdir():
        path.chmod(0o444)
    archive.chmod(0o555)
    append_history(root / "user_data" / "application-history.md", timestamp, company, role, application_id, archive)
    return {"application_id": application_id, "archive": archive, "version": version}


def main():
    parser = argparse.ArgumentParser(description="Archive an exported resume after explicit user submission.")
    parser.add_argument("draft_dir", type=Path)
    parser.add_argument("--company", required=True)
    parser.add_argument("--role", required=True)
    parser.add_argument("--confirm", action="store_true")
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()
    result = submit(args.draft_dir, args.company, args.role, confirmed=args.confirm, root=args.root)
    print(result["application_id"])
    print(result["archive"])


if __name__ == "__main__":
    main()
