# Resume Workflow

## Inputs

Read the master profile, job description, truthfulness rules, tailoring rules, and output requirements in full before drafting.

The job description should begin with:

- Job title.
- Company name.
- Location and work mode when available.
- Required and preferred skills.
- Responsibilities.
- ATS keywords.
- Tools and domain terms.
- Unclear requirements.

## Match Analysis

Classify each relevant job requirement:

- Strong match: directly supported by the profile.
- Partial match: related evidence exists, but the exact scope or wording is not confirmed.
- Gap: absent from the profile.
- Needs confirmation: potentially useful but uncertain.

Do not infer integration experience from an employer name, a general skill from an adjacent tool, or domain experience from a product category.

## Resume Drafting

1. Tailor the summary to the strongest verified matches.
2. Include only verified skills.
3. Reorder confirmed bullets by relevance inside a fixed resume structure.
4. Rewrite for clarity without changing scope, ownership, or results.
5. Keep dates, companies, titles, metrics, education, and certifications exact.
6. Prefer one page when readable; allow a clean second page when necessary.

Canonical Markdown order:

```text
# Name
Professional title (only when verified)
Email | Location | [LinkedIn](https://linkedin.com/in/example) | [GitHub](https://github.com/example) | [Portfolio](https://example.com)

## Profile Summary
## Technical Skills
## Experience
### Role | Company | Dates
- Verified bullets
## Projects
## Leadership & Activities
## Certifications
## Education
```

Section rules:

- `Technical Skills` must be present when the profile has confirmed skill facts.
- `Experience` must be present when the profile has confirmed professional experience facts.
- `Projects` must be present when the profile has confirmed project facts.
- `Leadership & Activities` must be present when the profile has confirmed leadership, club, organizing, or community-activity facts.
- `Certifications` must be present when the profile has confirmed certification facts.
- `Education` must be present when the profile has confirmed education facts.
- Omit a section only when there is no confirmed content for it or the user explicitly requests omission.
- Tailoring changes relevance, ordering, emphasis, and bullet selection within this structure; it does not delete verified sections.

## Build and Verify

1. Run `python3 scripts/draft_resume.py verify user_data/master-profile.md <draft-dir>/resume-draft.md`.
2. Confirm the draft keeps required verified sections and that each substantive resume line is traceable in `evidence-map.md`.
3. Keep gaps and claims needing confirmation in `ats-review.md`, not in the resume.
4. Use `references/output-requirements.md` as the source of truth for export artifacts, parity, links, pagination, and completion gates.
