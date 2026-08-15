# Tailor a Markdown resume draft

1. Read the complete master profile plus the tailoring, truthfulness, ATS, scoring, output, and resume-workflow references.
2. Create or reuse `user_data/drafts/<company--role>/` and satisfy the `DRAFT` artifact contract in [references/output-requirements.md](../references/output-requirements.md).
3. Structure the JD into title/company, required and preferred skills, responsibilities, ATS keywords, tools/domain terms, and unclear requirements.
4. Classify each requirement as a strong match, partial match, gap, or needs confirmation. Match only against confirmed profile facts and record the supporting fact IDs.
5. Use the canonical resume structure: Header / Contact, Professional Summary, Technical Skills, Experience, Projects, Leadership & Activities, Certifications, and Education.
6. Tailor by reordering sections, prioritizing bullets, and selecting the strongest verified evidence inside each section. Do not silently drop Technical Skills, Experience, Projects, Leadership & Activities, Certifications, or Education when confirmed profile content exists for that section.
7. Keep professional roles under Experience and personal/independent/open-source work under Projects. Omit a section only when the profile genuinely has no confirmed content for it or the user explicitly requests omission.
8. Draft or revise the same `resume-draft.md`; never create a variant. Keep private traceability in `evidence-map.md`, and do not add a claim unless every substantive resume line can be mapped to confirmed fact IDs.
9. Run `python3 scripts/draft_resume.py verify user_data/master-profile.md <draft-dir>/resume-draft.md` and resolve every error. User edits revise this same draft; never create a second active draft.
10. Write `ats-review.md` with the required ATS sections. Keep partial matches, gaps, and claims needing confirmation in that review, not in the resume.
11. Only after the user explicitly approves the draft, run `python3 scripts/draft_resume.py approve <draft-dir> --confirm`, then `python3 scripts/export_resume.py <draft-dir>`. Use [references/output-requirements.md](../references/output-requirements.md) as the source of truth for export artifacts, link/parity checks, pagination, and completion gates. Do not archive an application in this workflow.
