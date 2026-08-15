# Resume Tailor

Resume Tailor is a Codex skill for creating truthful, ATS-friendly, job-specific resumes from a private, verified career profile. It separates facts from presentation: a job description can change relevance, ordering, and wording, but it cannot add experience.

## Principles

- **Evidence-based:** every substantive resume claim maps to confirmed profile facts.
- **Truthful:** gaps and uncertain claims stay out of the resume and are recorded in the private ATS review.
- **ATS-safe:** exports use selectable text, conventional headings, real lists, and semantic reading order.
- **User-approved:** source Markdown must be explicitly approved before DOCX/PDF export.
- **Privacy/local-first:** real profiles, drafts, applications, and exports stay in ignored local paths.

## Lifecycle

`DRAFT -> USER APPROVED -> EXPORTED -> SUBMITTED -> ARCHIVED`

Each target application has one private draft directory containing its job description, Markdown resume, evidence map, ATS review, and lifecycle record. Only confirmed submission creates an immutable application archive.

## Quick Start

Keep personal data under ignored `user_data/` and `outputs/` paths. Then ask Codex:

```text
/resume-tailor I want to apply for this job:
[job description]
```

Codex can build a verified profile from career information you confirm, analyze the role, create a private draft, and export only after your approval.

Keep the repository anywhere and invoke the skill by path, or copy/symlink it into `${CODEX_HOME:-$HOME/.codex}/skills/resume-tailor` for automatic discovery.

## Validate And Test

```bash
python3 scripts/validate_profile.py user_data/master-profile.md
python3 scripts/draft_resume.py verify user_data/master-profile.md user_data/drafts/<company--role>/resume-draft.md
python3 -m unittest discover -s tests
```

## Output Contract

Markdown is the canonical approved source. Exports produce `resume.docx` and `resume.pdf` with matching facts and hierarchy, visible labeled external links with correct destinations, and a visible mailto-clickable email address. Every draft includes a structured private ATS review; export checks enforce source integrity, parity, links, required artifacts, and PDF visual QA.

The complete contract, including pagination, archive contents, and completion gates, is in [output requirements](references/output-requirements.md).

## Privacy And Publishing

Never commit real resumes, job descriptions, profile data, contact details, application history, approval notes, credentials, or generated DOCX/PDF files. `.gitignore` protects the private runtime paths and common local artifacts; `examples/` contains fictional-only data for demonstrations.

Before publishing a fork, review the [privacy guide](docs/privacy-guide.md) and run:

```bash
git status --ignored
git check-ignore -v user_data/master-profile.md
```

## Repository Guide

```text
resume-tailor/
├── SKILL.md                 # skill entry point and lifecycle
├── workflows/               # setup, update, tailoring, and archive procedures
├── references/              # profile, truthfulness, ATS, template, and output rules
├── scripts/                 # validation, drafting, export, and submission tools
├── tests/                   # regression suite
├── examples/                # fictional profile example
├── user_data/               # ignored private working data
└── outputs/applications/    # ignored private archives
```

Start with [SKILL.md](SKILL.md). Detailed guidance lives in [workflows](workflows/), [truthfulness rules](references/truthfulness-rules.md), [ATS rules](references/ats-rules.md), [tailoring rules](references/tailoring-rules.md), and [profile schema](references/profile-schema.md).

## Limitations

- The exporter requires Python with `python-docx` plus Poppler's `pdftotext` and `pdftoppm` tools.
- DOCX visual rendering depends on LibreOffice; when unavailable, the exporter reports DOCX visual QA as unavailable instead of claiming it passed.
- This repository provides the skill and local workflow only; GitHub repository description, topics, releases, and hosting are configured separately.

## License

Released under the [MIT License](LICENSE).
