# Update the master profile

1. Classify the request as a new fact, correction, confirmation, or presentation-only request. Presentation-only changes do not edit the master profile.
2. For a new fact, create a new stable fact ID and include claim, source, status, and last-verified. Add it under the correct professional, project, skill, education, or certification section.
3. For a correction or conflict, ask the user which value is true and its source. Do not overwrite a confirmed fact based on inference.
4. For a confirmation, change only the relevant fact’s status and review date after the user confirms it. Do not alter its claim without an explicit correction.
5. Update skills only with confirmed usage context and proficiency; do not infer either from adjacent tools or job titles.
6. Run `python3 scripts/validate_profile.py user_data/master-profile.md`. Surface stale or unconfirmed facts for review.
7. Never edit an archived resume or submitted application snapshot when the profile changes.
