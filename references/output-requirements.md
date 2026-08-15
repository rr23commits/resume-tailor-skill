# Output Requirements

This file is the source of truth for resume artifacts, export contracts, completion gates, and archive contents.

## Lifecycle Artifacts

### DRAFT

Each active private draft directory contains exactly one active Markdown resume plus:

- `job-description.md`
- `resume-draft.md`
- `evidence-map.md`
- `ats-review.md`
- `application.md`

`application.md` records the target company/role and lifecycle state. While state is `DRAFT`, edits overwrite the same `resume-draft.md`; do not create `resume-draft-v2.md` or any other draft variant.

### USER APPROVED

Approval keeps the same private draft set and records:

- `approved-source: resume-draft.md`
- `approved-sha256: <hash>`

Approval permits export. It does not create application history or an archive.

### EXPORTED

An exported private draft directory contains the full draft set plus:

- `resume.docx`
- `resume.pdf`

The approved Markdown remains the export source and must stay unchanged. Internal QA renders such as `.export-qa/page-*.png` may exist, but they are verification byproducts rather than submission artifacts.

### SUBMITTED / ARCHIVED

Only confirmed submission creates `outputs/applications/YYYY-MM-DD--company--role/vN/`. The archived snapshot contains the exact submitted set:

- `job-description.md`
- `resume-draft.md`
- `resume.docx`
- `resume.pdf`
- `evidence-map.md`
- `ats-review.md`
- `application.md`

The evidence map stays private beside the draft and archive; it is not part of the submitted resume content itself.

## Path Rules

- Use an explicit draft directory under `user_data/drafts/<company--role>/`.
- Keep all artifacts for one target application together.
- Do not overwrite a completed archive.
- Use `outputs/applications/YYYY-MM-DD--company--role/vN/` for submitted snapshots.
- Use `v1` for the first submitted snapshot and increment only for later submissions to the same company/role target.

## Markdown

- Acts as the resume content source for export.
- Remains readable as plain text.
- Uses standard headings and hyphen bullets.
- Keeps traceability through `evidence-map.md`; every substantive resume line must have a matching evidence-map entry.
- Displays the full email address as a mailto-clickable link.
- Uses clean visible labels for verified HTTP(S) destinations, such as `[LinkedIn](https://linkedin.com/in/example) | [GitHub](https://github.com/example) | [Portfolio](https://example.com)`. Do not display raw HTTP(S) URLs in the resume header.

## DOCX

- Uses selectable text and real list paragraphs.
- Uses standard headings and semantic reading order.
- Avoids core-content tables and text boxes.
- Preserves the same core facts and section hierarchy as the approved Markdown.
- Keeps the visible external-link labels with external relationships to their exact verified HTTP(S) destinations.
- Keeps the full visible email address with a `mailto:` relationship.

## PDF

- Uses selectable text.
- Preserves the same core facts and section hierarchy as DOCX.
- Keeps the visible external-link labels with URI annotations to their exact verified HTTP(S) destinations.
- Keeps the full visible email address with a `mailto:` URI annotation.
- Fits on one page when naturally readable; otherwise uses a clean second page.
- Must not rely on blank overflow pages or clipped content as a pagination strategy.

## ATS Review

- `ats-review.md` is a required artifact for every active draft and archived submission set.
- It must contain every required ATS section from `references/ats-rules.md`.
- Partial matches, gaps, and claims needing confirmation belong in `ats-review.md`, not in the resume.

## Export And Completion Gates

Generate DOCX/PDF only after explicit `USER APPROVED` state. Record successful generation as `EXPORTED`.

Export must:

- verify the approved Markdown hash before generation
- leave the approved Markdown unchanged
- use deterministic filenames `resume.docx` and `resume.pdf`
- reject parity, link, or verification failures
- render PDF pages to PNGs for visual QA

A run is export-complete only when:

- the truth verifier passes
- the ATS review includes every required section
- all required export artifacts exist and are nonempty
- key facts match across Markdown, DOCX, and PDF
- email remains visible and mailto-clickable; external links remain visible as labels and clickable to their exact verified destinations
- visual inspection passes

DOCX visual rendering depends on LibreOffice. If that runtime is unavailable, mark DOCX visual QA unavailable rather than silently claiming success.

## Archive Immutability

- Archive files are made read-only (`0444`) and the archive directory non-writable (`0555`).
- This prevents ordinary writes but is not tamper-proof against an owner or privileged user who restores write permission.
- Never overwrite, delete, or regenerate an archive when the master profile changes.
