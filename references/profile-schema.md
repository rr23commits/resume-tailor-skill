# Master profile schema

Use Markdown. The master profile contains **FACTS only**; job-specific wording belongs in a draft, never here. Every reusable factual claim is a `fact` record with a stable ID, source, verification status, and review date.

```markdown
# Master Career Profile
Updated: YYYY-MM-DD

## Identity
- fact: fact-identity-name
  - claim: name: Fictional Example
  - source: user-confirmed
  - status: confirmed
  - last-verified: YYYY-MM-DD

## Professional Experience
### role: role-001
- fact: fact-role-001-employment
  - claim: employer: Example Company; title: Engineer; location: Remote; dates: YYYY-MM–YYYY-MM
  - source: user-confirmed
  - status: confirmed
  - last-verified: YYYY-MM-DD
- fact: fact-role-001-achievement-01
  - claim: [verified responsibility, achievement, or metric]
  - source: user-confirmed | resume:YYYY-MM-DD | document:[description]
  - status: confirmed | needs-confirmation
  - last-verified: YYYY-MM-DD
  - tags: [skill, domain, responsibility]
  - type: responsibility | achievement | metric | link

## Personal, Independent, and Open-source Projects
### project: project-001
- fact: fact-project-001-type
  - claim: project-type: personal | independent | open-source
  - source: user-confirmed
  - status: confirmed
  - last-verified: YYYY-MM-DD
- fact: fact-project-001-01
  - claim: [verified project statement]
  - source: user-confirmed
  - status: confirmed | needs-confirmation
  - last-verified: YYYY-MM-DD
  - tags: [skill, domain]
  - type: responsibility | achievement | metric | link

## Skills
### skill: skill-001
- fact: fact-skill-001
  - claim: skill: [name]
  - usage-context: role-001 | project-001 | fact-001
  - proficiency: basic | working | proficient | advanced | expert
  - source: fact-001 | user-confirmed
  - status: confirmed | needs-confirmation
  - last-verified: YYYY-MM-DD

## Education
### education: education-001
- fact: fact-education-001
  - claim: [verified institution, credential, field, and dates]
  - source: user-confirmed | document:[description]
  - status: confirmed | needs-confirmation
  - last-verified: YYYY-MM-DD

## Certifications
### certification: certification-001
- fact: fact-certification-001
  - claim: [verified certification, issuer, date, and credential link when available]
  - source: user-confirmed | document:[description]
  - status: confirmed | needs-confirmation
  - last-verified: YYYY-MM-DD

## Needs Confirmation
- fact: fact-confirmation-001
  - claim: [candidate fact awaiting user confirmation]
  - source: [why it is uncertain]
  - status: needs-confirmation
  - last-verified: YYYY-MM-DD
```

Rules:

- IDs use lowercase letters, digits, and hyphens. Never reuse an ID for a different claim.
- Keep employment facts under a `role` and project facts under a `project`; do not infer either from the other.
- Record dates, metrics, links, achievements, education, and certifications as fact records.
- A skill’s proficiency is itself a claim: include it only when confirmed and retain its usage context.
- Preserve a correction as a new fact or replace the old fact only after user confirmation; do not silently merge conflicts.
