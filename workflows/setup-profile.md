# Set up the master profile

1. Read `references/profile-schema.md` and create `user_data/master-profile.md` from user-provided material only.
2. Create a fact record for every reusable claim: identity/contact link, employment detail, responsibility, metric, achievement, project statement, skill/proficiency, education item, and certification.
3. Put employer-based work only in Professional Experience. Put personal, independent, and open-source work only in Projects and record its project type.
4. For every fact, assign a stable ID and record `claim`, `source`, `status`, and `last-verified`. Add skill `usage-context` and `proficiency` when relevant.
5. Ask focused questions for missing dates, scope, metric definitions, ownership, links, source, or proficiency. Use `needs-confirmation` until answered; do not guess.
6. Run `python3 scripts/validate_profile.py user_data/master-profile.md`. Resolve errors and present warnings as confirmation questions.
7. Explain that the profile stores FACTS only; future resumes may change presentation but cannot create facts.
