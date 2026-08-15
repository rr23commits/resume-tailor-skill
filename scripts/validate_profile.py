#!/usr/bin/env python3
"""Validate the Markdown facts in a resume-tailor master profile."""

import argparse
import re
from datetime import date, datetime
from pathlib import Path


ID_RE = re.compile(r"^[a-z][a-z0-9-]*$")
FACT_RE = re.compile(r"^\s*- fact:\s*([a-z][a-z0-9-]*)\s*$")
ENTITY_RE = re.compile(r"^###\s+(role|project|skill|education|certification):\s*([a-z][a-z0-9-]*)\s*$")
FIELD_RE = re.compile(r"^\s*- ([a-z-]+):\s*(.+?)\s*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
REQUIRED_FACT_FIELDS = {"claim", "source", "status", "last-verified"}
VALID_STATUSES = {"confirmed", "needs-confirmation"}
VALID_PROFICIENCY = {"basic", "working", "proficient", "advanced", "expert"}


def parse_profile(text):
    facts, entities = [], []
    current, current_entity = None, ""
    section = ""
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if line.startswith("## "):
            section = line[3:].strip()
        entity = ENTITY_RE.match(line)
        if entity:
            entities.append((entity.group(1), entity.group(2), number, section))
            current_entity = entity.group(2)
        fact = FACT_RE.match(line)
        if fact:
            current = {
                "id": fact.group(1),
                "line": number,
                "section": section,
                "entity": current_entity,
                "fields": {},
            }
            facts.append(current)
            continue
        field = FIELD_RE.match(line)
        if current and field:
            key, value = field.groups()
            current["fields"][key] = value
    return facts, entities


def claim_key(claim):
    if ":" not in claim:
        return ""
    return claim.split(":", 1)[0].strip().lower()


def validate(text, today=None):
    today = today or date.today()
    errors, warnings = [], []
    facts, entities = parse_profile(text)
    seen_ids, seen_entities, seen_claims = set(), set(), {}

    if not facts:
        errors.append("No fact records found.")
    for kind, entity_id, line, _ in entities:
        if entity_id in seen_entities:
            errors.append(f"Line {line}: duplicate {kind} ID '{entity_id}'.")
        seen_entities.add(entity_id)
        if not ID_RE.fullmatch(entity_id):
            errors.append(f"Line {line}: invalid {kind} ID '{entity_id}'.")
    for fact in facts:
        fact_id, line, fields = fact["id"], fact["line"], fact["fields"]
        if fact_id in seen_ids:
            errors.append(f"Line {line}: duplicate fact ID '{fact_id}'.")
        seen_ids.add(fact_id)
        missing = REQUIRED_FACT_FIELDS - fields.keys()
        if missing:
            errors.append(f"Line {line}: missing " + ", ".join(sorted(missing)) + ".")
            continue
        status = fields["status"]
        if status not in VALID_STATUSES:
            errors.append(f"Line {line}: invalid status '{status}'.")
        elif status == "needs-confirmation":
            warnings.append(f"Line {line}: '{fact_id}' needs user confirmation.")
        reviewed = fields["last-verified"]
        if not DATE_RE.fullmatch(reviewed):
            errors.append(f"Line {line}: last-verified must use YYYY-MM-DD.")
        else:
            review_date = datetime.strptime(reviewed, "%Y-%m-%d").date()
            if review_date > today:
                errors.append(f"Line {line}: last-verified is in the future.")
            elif (today - review_date).days > 365:
                warnings.append(f"Line {line}: '{fact_id}' is stale; confirm it with the user.")
        key = (fact["section"], fact["entity"], claim_key(fields["claim"]))
        if key[2] and key in seen_claims and seen_claims[key] != fields["claim"]:
            errors.append(f"Line {line}: conflicting {key[2]} claims in {fact['section']}.")
        seen_claims[key] = fields["claim"]
        if "proficiency" in fields and fields["proficiency"] not in VALID_PROFICIENCY:
            errors.append(f"Line {line}: invalid proficiency '{fields['proficiency']}'.")
        if fact["section"] == "Skills":
            for name in ("usage-context", "proficiency"):
                if name not in fields:
                    errors.append(f"Line {line}: skill fact missing {name}.")
    return errors, warnings


def main():
    parser = argparse.ArgumentParser(description="Validate a resume-tailor master profile.")
    parser.add_argument("profile", type=Path)
    args = parser.parse_args()
    text = args.profile.read_text(encoding="utf-8")
    errors, warnings = validate(text)
    for message in errors:
        print(f"ERROR: {message}")
    for message in warnings:
        print(f"WARNING: {message}")
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
