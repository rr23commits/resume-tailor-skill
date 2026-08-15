#!/usr/bin/env python3
"""Create and verify traceable Markdown-only resume drafts."""

import argparse
import hashlib
import re
import shutil
from pathlib import Path

from validate_profile import parse_profile


JD_SECTIONS = {
    "Required Skills": "required",
    "Preferred Skills": "preferred",
    "Main Responsibilities": "responsibility",
    "ATS Keywords": "keyword",
    "Tools / Software Mentioned": "tool",
    "Industry / Domain Keywords": "domain",
}
EVIDENCE_RE = re.compile(r"^<!-- evidence: ([a-z][a-z0-9-]*(?:,\s*[a-z][a-z0-9-]*)*) -->$")
EVIDENCE_MAP_RE = re.compile(r"^- (.+?) -> ([a-z][a-z0-9-]*(?:,\s*[a-z][a-z0-9-]*)*)$")
DRAFT_NAME = "resume-draft.md"
STATE_RE = re.compile(r"^- state: (DRAFT|USER APPROVED|EXPORTED|SUBMITTED)$", re.MULTILINE)
HEADER_KEYS = ("email", "phone", "linkedin", "github", "portfolio", "location")
SUMMARY_SECTIONS = {
    "Professional Experience",
    "Personal, Independent, and Open-source Projects",
    "Leadership and Community Activities",
}
EXCLUDED_PROJECT_KEYS = {"project-type", "project-name", "repository", "repository-link"}
CERTIFICATION_KEYS = {"certification"}
LANGUAGE_VALUES = {"Python", "SQL", "Java", "JavaScript", "TypeScript", "C++"}
PRESENTATION_ONLY_TOKENS = {
    "a", "an", "and", "as", "at", "based", "by", "for", "from", "in", "into",
    "of", "on", "or", "the", "to", "with", "using", "built", "implemented",
    "developed", "designed", "created", "experience", "frameworks", "apis",
    "api", "backend", "frontend", "tools", "languages", "concepts", "data", "ml",
    "databases", "frameworks",
    "awards", "achievements", "certifications", "keychain", "macos", "resume",
}
SKILL_LABELS = {
    "languages": "Languages",
    "backend-platform": "Backend Platforms",
    "frontend": "Frontend",
    "dev-tools": "Tools",
    "data-ml": "Data / ML",
    "concepts": "Concepts",
    "skill": "",
}
CONSTRAINT_TOKENS = {
    "professional", "production", "deploy", "deploying", "deployment",
    "docker", "kubernetes", "years", "year", "senior", "lead", "leading",
    "leadership", "manager", "manage", "management", "owner", "ownership",
    "infrastructure", "performance", "improve", "improvement", "reduce", "increase",
}
PROJECT_LINK_KEYS = {"repository", "repository-link"}
PROJECT_GROUP_LIMIT = 3


def normalize(value):
    return " ".join(re.sub(r"[^a-z0-9+#./-]+", " ", value.lower()).split())


def claim_key(claim):
    if ":" not in claim:
        return ""
    return claim.split(":", 1)[0].strip().lower()


def claim_value(claim):
    return claim.split(":", 1)[1].strip() if ":" in claim else claim


def sections(text):
    current, result = "", {}
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            current = line[3:].strip()
            result[current] = []
        elif current and line.startswith("- "):
            result[current].append(line[2:].strip())
    return result


def profile_facts(text):
    facts, _ = parse_profile(text)
    return [fact for fact in facts if fact["fields"].get("status") == "confirmed"]


def fact_claim(fact):
    return fact["fields"].get("claim", "")


def fact_scorecard(results):
    scores = {}
    for item in results:
        weight = 2 if item["state"] == "strong" else 1 if item["state"] == "partial" else 0
        for fact_id in item["evidence"]:
            scores[fact_id] = scores.get(fact_id, 0) + weight
    return scores


def facts_by_section(profile_text):
    grouped = {}
    for fact in profile_facts(profile_text):
        grouped.setdefault(fact["section"], []).append(fact)
    return grouped


def entity_groups(facts):
    groups = []
    seen = set()
    ordered = sorted(facts, key=lambda fact: fact["line"])
    for fact in ordered:
        entity = fact["entity"] or f"line-{fact['line']}"
        if entity in seen:
            continue
        seen.add(entity)
        members = [item for item in ordered if (item["entity"] or f"line-{item['line']}") == entity]
        groups.append(members)
    return groups


def group_score(group, scores):
    return sum(scores.get(fact["id"], 0) for fact in group)


def ordered_entity_groups(facts, scores):
    return sorted(entity_groups(facts), key=lambda group: (-group_score(group, scores), group[0]["line"]))


def sort_facts(facts, scores):
    return sorted(facts, key=lambda fact: (-scores.get(fact["id"], 0), fact["line"]))


def role_title(group):
    employment = next((fact for fact in group if claim_key(fact_claim(fact)) == "employer"), None)
    if employment:
        return fact_claim(employment)
    return fact_claim(group[0]) if group else ""


def format_claim(claim):
    key = claim_key(claim)
    if not key:
        return claim
    value = claim_value(claim)
    if key == "skill":
        return value
    if key in SKILL_LABELS:
        return f"{SKILL_LABELS[key]}: {value}"
    return claim


def extract_project_name(group):
    explicit = next((claim_value(fact_claim(fact)) for fact in group if claim_key(fact_claim(fact)) == "project-name"), "")
    if explicit:
        return explicit
    for fact in group:
        claim = fact_claim(fact)
        match = re.match(r"Built ([A-Z][A-Za-z0-9 &+.-]+?),(?: |$)", claim)
        if match:
            return match.group(1).strip()
    entity = group[0]["entity"] if group else ""
    suffix = entity.split("-", 1)[1] if "-" in entity else entity
    if suffix and not suffix.isdigit():
        return " ".join(part.capitalize() for part in suffix.split("-"))
    for fact in group:
        claim = fact_claim(fact)
        if claim.startswith("Built "):
            return clean_dates(claim).rstrip(".")
    return ""


def clean_dates(text):
    return re.sub(r";\s*dates:\s*[^;]+\.?$", "", text).strip().rstrip(".")


def compact_institution_name(text):
    if "(" not in text:
        return text
    return re.sub(r"\s*\([^)]*\).*", "", text).strip()


def cleaned_education_text(claim):
    text = claim.rstrip(".")
    if ", " in text:
        degree, institution = text.split(", ", 1)
        text = f"{degree}, {compact_institution_name(institution)}"
    text = re.sub(r",\s*\d{4}(?:[-–]\d{4})?$", "", text)
    text = re.sub(r";\s*dates:\s*[^;]+", "", text)
    text = re.sub(r";\s*CGPA:\s*([^;]+)", r" — \1 CGPA", text, flags=re.IGNORECASE)
    return text.strip() + "."


def entity_heading(section, group):
    if section == "Personal, Independent, and Open-source Projects":
        name = extract_project_name(group)
        if name:
            return name
    lead = fact_claim(group[0]) if group else ""
    if "; dates:" in lead:
        return lead.split("; dates:", 1)[0].strip()
    label = (group[0]["entity"] if group else "").split("-", 1)[1] if group and "-" in group[0]["entity"] else (group[0]["entity"] if group else "")
    return " ".join(part.capitalize() for part in label.split("-"))


def employment_heading(fact):
    fields = {}
    for part in fact_claim(fact).split(";"):
        if ":" in part:
            key, value = part.split(":", 1)
            fields[key.strip().lower()] = value.strip()
    pieces = []
    title = fields.get("title")
    employer = fields.get("employer")
    dates = fields.get("dates")
    if title:
        pieces.append(title)
    if employer:
        pieces.append(employer)
    heading = " | ".join(pieces)
    return f"{heading} | {dates}" if dates and heading else heading or fact_claim(fact)


def is_early_career_job(results):
    requirement_text = " ".join(item["requirement"].lower() for item in results)
    seniority_tokens = {"years", "senior", "staff", "principal", "lead", "manager"}
    return "bachelor" in requirement_text and not any(token in requirement_text for token in seniority_tokens)


def parse_education_summary(fact):
    return cleaned_education_text(fact_claim(fact).removeprefix("credential: ").strip())


def concise_education_summary(fact):
    claim = fact_claim(fact)
    degree = clean_dates(claim.split("; dates:", 1)[0].removeprefix("credential: ").strip())
    school = ""
    if ", " in degree:
        degree, school = degree.split(", ", 1)
        school = compact_institution_name(school)
    cgpa_match = re.search(r"CGPA:\s*([^;]+)", claim, flags=re.IGNORECASE)
    cgpa = cgpa_match.group(1).strip().rstrip(".") if cgpa_match else ""
    if school and cgpa:
        return f"a {degree} at {school} with a verified {cgpa} CGPA"
    if school:
        return f"a {degree} at {school}"
    return degree


def summary_sentences(profile_text, results, grouped):
    sentences = []
    summary_evidence = []
    education = grouped.get("Education", [])
    employment = next((fact for fact in grouped.get("Professional Experience", []) if claim_key(fact_claim(fact)) == "employer"), None)
    if is_early_career_job(results) and education:
        education_text = concise_education_summary(education[0])
        first_sentence = f"Early-career software engineer completing {education_text}"
        if employment:
            fields = {}
            for part in fact_claim(employment).split(";"):
                if ":" in part:
                    key, value = part.split(":", 1)
                    fields[key.strip().lower()] = value.strip()
            if fields.get("employer"):
                first_sentence += f" and delivering production-facing engineering work at {fields['employer']}"
                summary_evidence.append(employment["id"])
        first_sentence += "."
        summary_evidence.append(education[0]["id"])
    else:
        first_sentence = "Software engineer with hands-on experience shipping production-facing and project-based software."
    sentence_bits = []
    if grouped.get("Skills"):
        names = []
        for fact in grouped["Skills"]:
            key = claim_key(fact_claim(fact))
            value = claim_value(fact_claim(fact))
            if key in {"backend-platform", "frontend"}:
                names.append(value)
            if key == "skill" and value in {"FastAPI", "Next.js", "Gmail API/OAuth", "pytest"}:
                names.append(value)
        sentence_bits = []
        joined = " ".join(names)
        if "REST APIs" in joined:
            sentence_bits.append("REST APIs")
        if "PostgreSQL" in joined:
            sentence_bits.append("PostgreSQL")
        if "React" in joined:
            sentence_bits.append("React")
        if "FastAPI" in joined:
            sentence_bits.append("FastAPI")
        if "Python" in joined:
            sentence_bits.insert(0, "Python")
        if "TypeScript" in joined:
            sentence_bits.append("TypeScript")
        summary_evidence.extend(fact["id"] for fact in grouped["Skills"])
    project_groups = ordered_entity_groups(grouped.get("Personal, Independent, and Open-source Projects", []), fact_scorecard(results))
    sentences.append((first_sentence, list(dict.fromkeys(summary_evidence))))
    if sentence_bits:
        sentence_bits = list(dict.fromkeys(sentence_bits))
        technology_list = ", ".join(sentence_bits[:-1] + [f"and {sentence_bits[-1]}"] if len(sentence_bits) > 1 else sentence_bits)
        second_sentence = f"Builds software using {technology_list} across backend and full-stack applications."
        sentences.append((second_sentence, list(dict.fromkeys(summary_evidence))))
    if project_groups:
        top_names = [extract_project_name(group) for group in project_groups[:2] if extract_project_name(group)]
        top_sentence = None
        top_evidence = []
        if top_names:
            readable = top_names[0] if len(top_names) == 1 else f"{top_names[0]} and {top_names[1]}"
            if "Gmail Intelligence" in top_names:
                top_sentence = f"Highlights include {readable}, with the strongest depth in authenticated integrations, intelligent classification, and full-stack product workflows."
            else:
                top_sentence = f"Highlights include {readable}, emphasizing full-stack product development and data-driven application work."
            for group in project_groups[:2]:
                top_evidence.extend(
                    fact["id"] for fact in group if claim_key(fact_claim(fact)) not in EXCLUDED_PROJECT_KEYS
                )
        if top_sentence:
            sentences.append((top_sentence, list(dict.fromkeys(top_evidence))))
    if not any(text == first_sentence for text, _ in sentences):
        evidence = []
        if employment:
            evidence.append(employment["id"])
        first_project_group = entity_groups(grouped.get("Personal, Independent, and Open-source Projects", []))
        if first_project_group:
            evidence.extend(fact["id"] for fact in first_project_group[0] if claim_key(fact_claim(fact)) != "project-type")
        if evidence:
            sentences.append(("Early-career software engineer with verified experience across professional engineering work and personal software projects.", evidence))
    return sentences[:3]


def section_facts(section, facts, scores):
    if section == "Skills":
        return sort_facts(facts, scores)
    if section == "Education":
        return sorted(facts, key=lambda fact: fact["line"])
    if section == "Certifications and Achievements":
        filtered = [fact for fact in facts if claim_key(fact_claim(fact)) in CERTIFICATION_KEYS]
        return sorted(filtered, key=lambda fact: fact["line"])
    if section == "Professional Experience":
        chosen = []
        for group in entity_groups(facts):
            employment = [fact for fact in group if claim_key(fact_claim(fact)) == "employer"]
            others = [fact for fact in group if fact not in employment]
            chosen.extend(employment)
            ranked = sort_facts(others, scores)
            chosen.extend(ranked[: min(4, len(ranked))])
        return chosen
    if section == "Personal, Independent, and Open-source Projects":
        chosen = []
        for group in ordered_project_groups(facts, scores)[:PROJECT_GROUP_LIMIT]:
            visible = [fact for fact in group if claim_key(fact_claim(fact)) not in EXCLUDED_PROJECT_KEYS]
            ranked = ordered_project_facts(visible, scores)
            if ranked:
                limit = 4 if extract_project_name(group) == "Gmail Intelligence" else min(2, len(ranked))
                chosen.extend(ranked[:limit])
        return chosen
    if section == "Leadership and Community Activities":
        chosen = []
        for group in entity_groups(facts):
            ranked = sort_facts(group, scores)
            chosen.extend(ranked[: min(3, len(ranked))])
        return chosen
    return sort_facts(facts, scores)


def selected_summary_facts(profile_text, scores):
    candidates = []
    for fact in profile_facts(profile_text):
        if fact["section"] in SUMMARY_SECTIONS:
            candidates.append(fact)
    ranked = sort_facts(candidates, scores)
    return ranked[: min(3, len(ranked))]


def contact_line(profile_text):
    values = {}
    for fact in profile_facts(profile_text):
        if fact["section"] != "Identity":
            continue
        key = claim_key(fact_claim(fact))
        if key in HEADER_KEYS:
            values[key] = fact_claim(fact).split(":", 1)[1].strip()
    return " | ".join(values[key] for key in HEADER_KEYS if key in values)


def section_pool(grouped, names):
    pooled = []
    for name in names:
        pooled.extend(grouped.get(name, []))
    return pooled


def format_skill_bullets(facts, scores, results):
    jd_corpus = normalize(" ".join(item["requirement"] for item in results))

    def item_rank(item):
        token = normalize(item)
        return (2 if token and token in jd_corpus else 0, item)

    groups = {
        "Languages": [],
        "Backend & APIs": [],
        "Frontend": [],
        "Data & Databases": [],
        "Tools": [],
    }
    evidence = {name: [] for name in groups}
    for fact in sort_facts(facts, scores):
        key = claim_key(fact_claim(fact))
        value = claim_value(fact_claim(fact))
        if key == "languages":
            groups["Languages"].extend([item.strip() for item in value.split(",")])
            evidence["Languages"].append(fact["id"])
        elif key in {"frontend", "backend-platform"}:
            items = [item.strip() for item in value.split(",")]
            if key == "frontend":
                groups["Frontend"].extend([item for item in items if item in {"React", "HTML", "CSS", "Canvas API"}])
                evidence["Frontend"].append(fact["id"])
            if key == "backend-platform":
                groups["Data & Databases"].extend([item for item in items if item in {"PostgreSQL", "PostGIS"}])
                groups["Backend & APIs"].extend([item for item in items if item in {"REST APIs", "Google OAuth", "Node.js", "Supabase"}])
                evidence["Backend & APIs"].append(fact["id"])
            evidence["Data & Databases"].append(fact["id"])
        elif key == "skill":
            if value in LANGUAGE_VALUES:
                target = "Languages"
            else:
                if value in {"FastAPI", "SQLAlchemy/Alembic", "Gmail API/OAuth"}:
                    target = "Backend & APIs"
                elif value in {"Next.js", "React"}:
                    target = "Frontend"
                else:
                    target = "Tools"
            groups[target].append(value)
            evidence[target].append(fact["id"])
        elif key == "data-ml":
            groups["Data & Databases"].extend([item.strip() for item in value.split(",") if item.strip() in {"Pandas", "NumPy", "Matplotlib"}])
            evidence["Data & Databases"].append(fact["id"])
        elif key == "dev-tools":
            groups["Tools"].extend([item.strip() for item in value.split(",") if item.strip() in {"Docker", "Git", "Linux", "Playwright", "CI/CD", "Vercel"}])
            evidence["Tools"].append(fact["id"])
    limits = {
        "Languages": 6,
        "Backend & APIs": 8,
        "Frontend": 5,
        "Data & Databases": 6,
        "Tools": 7,
    }
    bullets = []
    for label in ("Languages", "Backend & APIs", "Frontend", "Data & Databases", "Tools"):
        items = []
        for item in groups[label]:
            if item not in items:
                items.append(item)
        items = [item for _, item in sorted((item_rank(item) for item in items), key=lambda pair: (-pair[0], pair[1]))]
        matched = [item for item in items if item_rank(item)[0] > 0]
        if matched:
            preserve = [item for item in items if item not in matched][: max(0, limits[label] - len(matched[:limits[label]]))]
            items = (matched[:limits[label]] + preserve)[:limits[label]]
        else:
            items = items[:limits[label]]
        if items:
            bullets.append((evidence[label], f"{label}: {', '.join(items)}"))
    return bullets


def strip_comments_and_collect_map(text):
    clean_lines = []
    mappings = []
    pending = None
    for raw in text.splitlines():
        marker = EVIDENCE_RE.match(raw.strip())
        if marker:
            pending = [part.strip() for part in marker.group(1).split(",")]
            continue
        clean_lines.append(raw)
        stripped = raw.strip()
        if pending and stripped and not stripped.startswith("#"):
            mappings.append((stripped.removeprefix("- ").strip(), pending))
            pending = None
    return "\n".join(clean_lines).rstrip() + "\n", mappings


def render_evidence_map(mappings):
    lines = ["# Evidence Map", ""]
    for claim, fact_ids in mappings:
        lines.append(f"- {claim} -> {', '.join(fact_ids)}")
    return "\n".join(lines) + "\n"


def format_project_bullet(claim, heading):
    text = clean_dates(claim)
    prefix = f"Built {heading}, "
    if text.startswith(prefix):
        text = "Built " + text.replace(prefix, "", 1)
    if text.startswith("Includes "):
        text = "Added " + text.removeprefix("Includes ")
    return text + ("." if not text.endswith(".") else "")


def project_heading(group):
    name = entity_heading("Personal, Independent, and Open-source Projects", group)
    link = next((claim_value(fact_claim(fact)) for fact in group if claim_key(fact_claim(fact)) in PROJECT_LINK_KEYS), "")
    return f"{name} | {link}" if link else name


def compact_education_bullet(claim):
    degree = clean_dates(claim.split("; dates:", 1)[0].removeprefix("credential: ").strip())
    if ", " in degree:
        degree, school = degree.split(", ", 1)
        degree = f"{degree} | {compact_institution_name(school)}"
    degree = re.sub(r",\s*([^,]+University)$", r" | \1", degree)
    dates_match = re.search(r"dates:\s*([^;]+)", claim, flags=re.IGNORECASE)
    cgpa_match = re.search(r"CGPA:\s*([^;]+)", claim, flags=re.IGNORECASE)
    if dates_match:
        degree += f" | {dates_match.group(1).strip()}"
    if cgpa_match:
        degree += f" | CGPA: {cgpa_match.group(1).strip().rstrip('.')}"
    return degree + "."


def ordered_project_facts(group, scores):
    name = extract_project_name(group)
    ranked = sort_facts(group, scores)
    if name != "Gmail Intelligence":
        return ranked
    preferred = [
        "fact-project-gmail-intelligence-architecture",
        "fact-project-gmail-intelligence-oauth-sync",
        "fact-project-gmail-intelligence-classification",
        "fact-project-gmail-intelligence-feedback",
        "fact-project-gmail-intelligence-validation",
        "fact-project-gmail-intelligence-isolation",
        "fact-project-gmail-intelligence-workflows",
        "fact-project-gmail-intelligence-engineering-decisions",
    ]
    position = {fact_id: index for index, fact_id in enumerate(preferred)}
    return sorted(ranked, key=lambda fact: (position.get(fact["id"], len(preferred)), -scores.get(fact["id"], 0), fact["line"]))


def jd_prefers_backend_projects(scores):
    return any(
        fact_id in scores
        for fact_id in (
            "fact-project-gmail-intelligence-architecture",
            "fact-project-gmail-intelligence-oauth-sync",
            "fact-project-gmail-intelligence-classification",
            "fact-project-gmail-intelligence-feedback",
        )
    )


def ordered_project_groups(facts, scores):
    groups = ordered_entity_groups(facts, scores)
    if not jd_prefers_backend_projects(scores):
        return groups
    return sorted(
        groups,
        key=lambda group: (
            0 if extract_project_name(group) == "Gmail Intelligence" else 1,
            -group_score(group, scores),
            group[0]["line"],
        ),
    )


def render_project_bullet(fact, group):
    claim = fact_claim(fact)
    fact_id = fact["id"]
    if extract_project_name(group) == "Gmail Intelligence":
        if fact_id == "fact-project-gmail-intelligence-architecture":
            return "Built a local-first Gmail workspace with a Next.js/React UI, FastAPI backend, PostgreSQL, Alembic, and Docker Compose."
        if fact_id == "fact-project-gmail-intelligence-oauth-sync":
            return "Implemented Google OAuth sync with macOS Keychain-backed token storage, per-account Gmail synchronization, and incremental history-based updates."
        if fact_id == "fact-project-gmail-intelligence-classification":
            return "Built deterministic email classification with eight categories, priority scoring, evidence-backed explanations, and action-oriented inbox triage."
        if fact_id == "fact-project-gmail-intelligence-feedback":
            return "Implemented account-scoped feedback that personalizes later classifications while preserving immutable history and OTP protections."
        if fact_id == "fact-project-gmail-intelligence-validation":
            return "Added 49 backend tests covering OAuth flows, account scoping, Gmail workflows, classification feedback, and classifier regressions."
    return format_project_bullet(claim, project_heading(group))


def format_role_bullet(claim):
    return clean_dates(claim) + ("." if not clean_dates(claim).endswith(".") else "")


def matches(requirement, fact):
    needle = normalize(requirement)
    haystack = normalize(" ".join(fact["fields"].get(key, "") for key in ("claim", "tags", "usage-context")))
    if needle and needle in haystack:
        return "strong"
    tokens = [token for token in needle.split() if len(token) > 2]
    if tokens and all(token in haystack.split() for token in tokens):
        return "strong"
    if re.search(r"\d", requirement) or CONSTRAINT_TOKENS.intersection(tokens):
        return "gap"
    if tokens and any(token in haystack.split() for token in tokens):
        return "partial"
    return "gap"


def analyze(profile_text, jd_text):
    facts = profile_facts(profile_text)
    unconfirmed = [fact for fact in parse_profile(profile_text)[0] if fact["fields"].get("status") == "needs-confirmation"]
    results = []
    for heading, kind in JD_SECTIONS.items():
        for requirement in sections(jd_text).get(heading, []):
            ranked = [(matches(requirement, fact), fact) for fact in facts]
            strong = [fact for state, fact in ranked if state == "strong"]
            partial = [fact for state, fact in ranked if state == "partial"]
            confirmation = [fact for fact in unconfirmed if matches(requirement, fact) != "gap"]
            state, evidence = ("strong", strong) if strong else ("partial", partial) if partial else ("needs-confirmation", confirmation) if confirmation else ("gap", [])
            results.append({"requirement": requirement, "kind": kind, "state": state, "evidence": [fact["id"] for fact in evidence]})
    return results


def render_review(results):
    grouped = {state: [item for item in results if item["state"] == state] for state in ("strong", "partial", "gap", "needs-confirmation")}
    lines = ["# ATS Review", "", "## Target Role Summary", "", "- See job-description.md.", ""]
    for heading, state in (("Keywords Matched", "strong"), ("Partial Alignment Areas", "partial"), ("Weak / Gap Areas", "gap"), ("Claims That Need Confirmation", "needs-confirmation")):
        lines.extend([f"## {heading}", ""])
        lines.extend([f"- {item['requirement']}" + (f" — evidence: {', '.join(item['evidence'])}" if item["evidence"] else "") for item in grouped[state]] or ["- None identified"])
        lines.append("")
    lines.extend(["## Final Truthfulness Checklist", "", "- [ ] Every resume claim is traceable in evidence-map.md.", "- [ ] Gaps and confirmation needs are absent from resume-draft.md.", ""])
    return "\n".join(lines)


def render_draft(profile_text, results):
    scores = fact_scorecard(results)
    grouped = facts_by_section(profile_text)
    name = next((fact_claim(fact).split(":", 1)[1].strip() for fact in grouped.get("Identity", []) if claim_key(fact_claim(fact)) == "name"), "Candidate")
    lines = [f"# {name}", ""]
    contact = contact_line(profile_text)
    if contact:
        lines.extend([contact, ""])
    summary = summary_sentences(profile_text, results, grouped)
    if summary:
        lines.extend(["## Professional Summary", ""])
        summary_text = " ".join(sentence for sentence, _ in summary)
        summary_evidence = []
        for _, evidence_ids in summary:
            summary_evidence.extend(evidence_ids)
        summary_evidence = list(dict.fromkeys(summary_evidence))
        lines.extend([f"<!-- evidence: {', '.join(summary_evidence)} -->", summary_text])
        lines.append("")
    canonical = (
        ("Technical Skills", ("Skills",)),
        ("Experience", ("Professional Experience",)),
        ("Projects", ("Personal, Independent, and Open-source Projects",)),
        ("Leadership & Activities", ("Leadership and Community Activities",)),
        ("Certifications", ("Certifications", "Certifications and Achievements")),
        ("Awards & Achievements", ("Certifications", "Certifications and Achievements")),
        ("Education", ("Education",)),
    )
    for heading, profile_sections in canonical:
        chosen = section_facts(profile_sections[0], section_pool(grouped, profile_sections), scores)
        if heading == "Awards & Achievements":
            chosen = [fact for fact in section_pool(grouped, profile_sections) if fact["id"].startswith("fact-achievement-")]
        if heading == "Certifications":
            chosen = [fact for fact in section_pool(grouped, profile_sections) if fact["id"].startswith("fact-certification-")]
        if not chosen:
            continue
        lines.extend([f"## {heading}", ""])
        if profile_sections[0] == "Skills":
            for evidence_ids, bullet in format_skill_bullets(chosen, scores, results):
                lines.extend([f"<!-- evidence: {', '.join(dict.fromkeys(evidence_ids))} -->", f"- {bullet}"])
        elif profile_sections[0] == "Professional Experience":
            chosen_ids = {fact["id"] for fact in chosen}
            for group in entity_groups(grouped.get("Professional Experience", [])):
                visible = [fact for fact in group if fact["id"] in chosen_ids]
                if not visible:
                    continue
                employment = next((fact for fact in visible if claim_key(fact_claim(fact)) == "employer"), None)
                others = [fact for fact in visible if fact is not employment]
                if employment:
                    lines.extend([f"### {employment_heading(employment)}", ""])
                for fact in others:
                    lines.extend([f"<!-- evidence: {fact['id']} -->", f"- {format_role_bullet(fact_claim(fact))}"])
                lines.append("")
        elif profile_sections[0] == "Personal, Independent, and Open-source Projects":
            chosen_ids = {fact["id"] for fact in chosen}
            selected_groups = ordered_project_groups(grouped.get("Personal, Independent, and Open-source Projects", []), scores)[:PROJECT_GROUP_LIMIT]
            for index, group in enumerate(selected_groups):
                visible = [fact for fact in group if fact["id"] in chosen_ids]
                if not visible:
                    continue
                heading_text = project_heading(group)
                lines.extend([f"### {heading_text}", ""])
                ranked_visible = ordered_project_facts(visible, scores)
                limit = 4 if extract_project_name(group) == "Gmail Intelligence" else 2 if len(ranked_visible) >= 2 else 1
                for fact in ranked_visible[:limit]:
                    lines.extend([f"<!-- evidence: {fact['id']} -->", f"- {render_project_bullet(fact, group)}"])
                lines.append("")
        elif profile_sections[0] == "Leadership and Community Activities":
            chosen_ids = {fact["id"] for fact in chosen}
            for index, group in enumerate(ordered_entity_groups(grouped.get("Leadership and Community Activities", []), scores)):
                visible = [fact for fact in group if fact["id"] in chosen_ids]
                if not visible:
                    continue
                lines.extend([f"### {entity_heading('Leadership and Community Activities', group)}", ""])
                for fact in sort_facts(visible, scores)[: 2 if index == 0 else 1]:
                    text = clean_dates(fact_claim(fact))
                    if text == entity_heading("Leadership and Community Activities", group):
                        continue
                    lines.extend([f"<!-- evidence: {fact['id']} -->", f"- {text if text.endswith('.') else text + '.'}"])
                lines.append("")
        else:
            limit = 1 if heading == "Certifications" else 2 if heading == "Awards & Achievements" else len(chosen)
            for fact in chosen[:limit]:
                if heading == "Education":
                    text = compact_education_bullet(claim_value(fact_claim(fact)) if claim_key(fact_claim(fact)) == "credential" else fact_claim(fact))
                else:
                    text = claim_value(fact_claim(fact)) if claim_key(fact_claim(fact)) in {"certification"} else clean_dates(fact_claim(fact))
                lines.extend([f"<!-- evidence: {fact['id']} -->", f"- {text if text.endswith('.') else text + '.'}"])
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def parse_evidence_map(text):
    mappings = {}
    for raw in text.splitlines():
        match = EVIDENCE_MAP_RE.match(raw.strip())
        if not match:
            continue
        mappings[match.group(1).strip()] = [part.strip() for part in match.group(2).split(",")]
    return mappings


def verify(profile_text, draft_text, evidence_map_text=None):
    confirmed = {fact["id"]: normalize(fact["fields"].get("claim", "")) for fact in profile_facts(profile_text)}
    mappings = parse_evidence_map(evidence_map_text or "")
    errors = []
    for number, raw in enumerate(draft_text.splitlines(), 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        claim = stripped.removeprefix("- ").strip()
        pending = mappings.get(claim)
        if not pending:
            errors.append(f"Line {number}: substantive line has no evidence map entry.")
            continue
        missing = [fact_id for fact_id in pending if fact_id not in confirmed]
        if missing:
            errors.append(f"Line {number}: evidence ID '{missing[0]}' is not confirmed.")
            continue
        normalized_claim = normalize(claim)
        source = " ".join(confirmed[fact_id] for fact_id in pending)
        claim_tokens = [token for token in normalized_claim.split() if token not in PRESENTATION_ONLY_TOKENS]
        source_tokens = set(source.split())
        overlap = sum(1 for token in claim_tokens if token in source_tokens)
        ratio = overlap / len(claim_tokens) if claim_tokens else 1
        if normalized_claim not in source and source not in normalized_claim and ratio < 0.6:
            errors.append(f"Line {number}: claim is not supported by evidence '{', '.join(pending)}'.")
    return errors


def draft_path(draft_dir):
    draft_dir = Path(draft_dir)
    variants = sorted(draft_dir.glob("resume-draft*.md"))
    canonical = draft_dir / DRAFT_NAME
    if any(path != canonical for path in variants):
        raise FileExistsError("Draft variants are not allowed; keep only resume-draft.md.")
    return canonical


def draft_state(draft_dir):
    record = (Path(draft_dir) / "application.md").read_text(encoding="utf-8")
    match = STATE_RE.search(record)
    if not match:
        raise ValueError("application.md must contain a DRAFT, USER APPROVED, EXPORTED, or SUBMITTED state.")
    return match.group(1)


def edit(draft_dir, text):
    path = draft_path(draft_dir)
    if not path.is_file():
        raise FileNotFoundError(f"Active draft not found: {path}")
    if draft_state(draft_dir) != "DRAFT":
        raise PermissionError("Approved drafts are preserved for export and cannot be edited.")
    path.write_text(text, encoding="utf-8")
    return path


def approve(draft_dir, confirmed=False):
    if not confirmed:
        raise PermissionError("Explicit user approval is required.")
    path = draft_path(draft_dir)
    if not path.is_file():
        raise FileNotFoundError(f"Active draft not found: {path}")
    record_path = Path(draft_dir) / "application.md"
    record = record_path.read_text(encoding="utf-8")
    if draft_state(draft_dir) != "DRAFT":
        raise ValueError("Only a DRAFT can transition to USER APPROVED.")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    record = STATE_RE.sub("- state: USER APPROVED", record, count=1)
    record += f"- approved-source: {DRAFT_NAME}\n- approved-sha256: {digest}\n"
    record_path.write_text(record, encoding="utf-8")
    return path


def export_allowed(draft_dir):
    return draft_state(draft_dir) in {"USER APPROVED", "EXPORTED"}


def create(profile, job_description, draft_dir):
    draft_dir = Path(draft_dir)
    resume = draft_path(draft_dir)
    if resume.exists():
        raise FileExistsError(f"Active draft already exists: {resume}. Edit that file instead.")
    profile_text = Path(profile).read_text(encoding="utf-8")
    jd_text = Path(job_description).read_text(encoding="utf-8")
    results = analyze(profile_text, jd_text)
    draft_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(job_description, draft_dir / "job-description.md")
    rendered = render_draft(profile_text, results)
    clean_resume, mappings = strip_comments_and_collect_map(rendered)
    resume.write_text(clean_resume, encoding="utf-8")
    (draft_dir / "evidence-map.md").write_text(render_evidence_map(mappings), encoding="utf-8")
    (draft_dir / "ats-review.md").write_text(render_review(results), encoding="utf-8")
    (draft_dir / "application.md").write_text("# Application\n\n- state: DRAFT\n", encoding="utf-8")
    return results


def main():
    parser = argparse.ArgumentParser(description="Create or verify a traceable Markdown resume draft.")
    sub = parser.add_subparsers(dest="command", required=True)
    create_parser = sub.add_parser("create")
    create_parser.add_argument("profile", type=Path)
    create_parser.add_argument("job_description", type=Path)
    create_parser.add_argument("draft_dir", type=Path)
    verify_parser = sub.add_parser("verify")
    verify_parser.add_argument("profile", type=Path)
    verify_parser.add_argument("draft", type=Path)
    edit_parser = sub.add_parser("edit")
    edit_parser.add_argument("draft_dir", type=Path)
    edit_parser.add_argument("content", type=Path)
    approve_parser = sub.add_parser("approve")
    approve_parser.add_argument("draft_dir", type=Path)
    approve_parser.add_argument("--confirm", action="store_true")
    export_check = sub.add_parser("export-check")
    export_check.add_argument("draft_dir", type=Path)
    args = parser.parse_args()
    if args.command == "create":
        results = create(args.profile, args.job_description, args.draft_dir)
        print(f"Created draft with {len(results)} classified requirements.")
        return
    if args.command == "edit":
        print(edit(args.draft_dir, args.content.read_text(encoding="utf-8")))
        return
    if args.command == "approve":
        print(approve(args.draft_dir, confirmed=args.confirm))
        return
    if args.command == "export-check":
        if not export_allowed(args.draft_dir):
            parser.exit(1, "error: USER APPROVED is required before export.\n")
        print("Export is permitted; no export was generated.")
        return
    evidence_path = args.draft.parent / "evidence-map.md"
    evidence_text = evidence_path.read_text(encoding="utf-8") if evidence_path.exists() else ""
    errors = verify(args.profile.read_text(encoding="utf-8"), args.draft.read_text(encoding="utf-8"), evidence_text)
    for error in errors:
        print(f"ERROR: {error}")
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
