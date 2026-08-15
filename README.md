# Resume Tailor

`resume-tailor` creates truthful, ATS-friendly resumes from a private, verified career profile. It separates career facts from job-specific presentation so a job description can influence relevance without inventing experience.

## Quick Start

1. Keep the repository private data-free; your profile and applications belong under ignored `user_data/` and `outputs/` paths.
2. Ask Codex to use `resume-tailor` with a confirmed career history, existing resume, or LinkedIn export.
3. Provide a job description and review the generated private draft.
4. Approve the draft before exporting DOCX/PDF or recording a submission.

```text
/resume-tailor I want to apply for this job:
[job description]
```

Run the checks locally:

```bash
python3 scripts/validate_profile.py user_data/master-profile.md
python3 scripts/draft_resume.py verify user_data/master-profile.md user_data/drafts/<company--role>/resume-draft.md
python3 -m unittest discover -s tests
```

## Workflow

`DRAFT -> USER APPROVED -> EXPORTED -> SUBMITTED -> ARCHIVED`

Each application keeps its job description, Markdown resume, evidence map, ATS review, and lifecycle record together. Approval locks the Markdown source for export. Only an explicitly confirmed submission creates an immutable application archive. See [output requirements](references/output-requirements.md) for artifact, link, parity, pagination, and completion rules.

## Truthfulness And ATS

- `user_data/master-profile.md` is the only factual source; a job description is never an experience source.
- Every substantive resume claim maps to stable evidence IDs. Gaps and uncertain claims stay in the private ATS review, never in the resume.
- Requirements are classified as strong match, partial match, gap, or needs confirmation.
- The resume uses selectable text, semantic headings, conventional lists, and clean labeled external links.

Read [truthfulness rules](references/truthfulness-rules.md), [ATS rules](references/ats-rules.md), and [tailoring rules](references/tailoring-rules.md) for the full contract.

## Privacy And Publishing

This repository is safe to publish only when it contains reusable code, fictional examples, and documentation. `.gitignore` excludes private profiles, drafts, archives, generated DOCX/PDF files, and macOS metadata.

Before pushing, verify that no private file is tracked:

```bash
git status --ignored
git check-ignore -v user_data/master-profile.md
git check-ignore -v outputs/applications/example/resume.pdf
```

Do not publish resumes, job descriptions, contact details, application history, confirmation notes, access tokens, or binary exports. Use the fictional files in `examples/` for demonstrations. See the [privacy guide](docs/privacy-guide.md) before publishing a fork.

## Repository Layout

```text
resume-tailor/
├── SKILL.md                 # agent entry point
├── workflows/               # task procedures
├── references/              # truthfulness, ATS, profile, and output rules
├── scripts/                 # validation, drafting, exporting, archiving
├── tests/                   # regression suite
├── examples/                # fictional-only data
├── user_data/               # private, ignored
└── outputs/applications/    # private archives, ignored
```

## Installation

Keep the repository anywhere and invoke the skill by path, or copy/symlink it into `${CODEX_HOME:-$HOME/.codex}/skills/resume-tailor` for automatic discovery.
