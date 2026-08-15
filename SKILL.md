---
name: resume-tailor
description: Maintain a verified career profile and create truthful, ATS-friendly, job-specific resumes. Use when setting up or updating career facts, analyzing a job description, tailoring or exporting a resume, auditing evidence or ATS fit, or tracking and archiving a submitted application.
---

# Resume Tailor

Maintain two layers:

- **Facts:** verified, user-confirmed evidence in `user_data/master-profile.md`.
- **Presentation:** job-specific selection, order, and wording of those facts.

The job description is a relevance source, never an experience source. Every substantive resume claim must map to stable fact IDs.

## Choose the workflow

1. No master profile: read [setup-profile.md](workflows/setup-profile.md).
2. New or corrected career information: read [update-profile.md](workflows/update-profile.md).
3. Job description or resume request: read [tailor-resume.md](workflows/tailor-resume.md).
4. Profile quality check: read [audit-profile.md](workflows/audit-profile.md).
5. Confirmed submission, application status, or history: read [track-application.md](workflows/track-application.md).

Read [profile-schema.md](references/profile-schema.md) before profile edits. For tailoring, read [tailoring-rules.md](references/tailoring-rules.md), [truthfulness-rules.md](references/truthfulness-rules.md), [ats-rules.md](references/ats-rules.md), [scoring-rubric.md](references/scoring-rubric.md), and [output-requirements.md](references/output-requirements.md). Read [template-rules.md](references/template-rules.md) only for DOCX/PDF export.

For profile setup, updates, or audits, run `python3 scripts/validate_profile.py user_data/master-profile.md` after edits. Treat errors as required fixes and warnings as questions for the user; never infer missing values.

## Lifecycle

```text
DRAFT → USER APPROVED → EXPORTED → SUBMITTED → ARCHIVED
```

- **DRAFT:** keep exactly one active `resume-draft.md` per target application in its private draft directory, with its JD, evidence map, and ATS review.
- **USER APPROVED:** record the user’s approval; do not create history or an archive.
- **EXPORTED:** generate requested DOCX/PDF only after approval and complete export checks. An exported but unsubmitted resume remains a private draft.
- **SUBMITTED:** require explicit confirmation that the user submitted the resume.
- **ARCHIVED:** immediately snapshot the exact submitted artifacts in a new read-only application version and append its historical entry. Filesystem permissions prevent ordinary writes; they are not tamper-proof against an owner or privileged user who restores write access.

Never overwrite an archived version. A later master-profile change never edits drafts that have been submitted or any archived artifact.

## Required rules

- Classify requirements as strong match, partial match, gap, or needs confirmation.
- Keep partial matches qualified and gaps out of the resume.
- Separate professional employment from personal, independent, and open-source projects.
- Keep the private evidence map beside the draft and archive; omit it from the submitted resume.
- Do not claim proficiency, seniority, scope, ownership, results, dates, or metrics beyond the profile.
- Never read unrelated private files or use fictional examples as user facts.

## Storage

```text
user_data/master-profile.md
user_data/drafts/<company--role>/
outputs/applications/YYYY-MM-DD--company--role/vN/
user_data/application-history.md
```

Use `v1` for the first submitted snapshot and increment only for a later submission to the same application. Drafts and approved exports are not applications and do not belong in application history.
