# Track and archive an application

1. Require explicit confirmation that the user submitted the exact approved/exported resume. Do not archive an approved or exported draft.
2. Run `python3 scripts/submit_application.py <draft-dir> --company "Company" --role "Role" --confirm`. This is the explicit submission action; it records `SUBMITTED` with its date/time in the draft’s `application.md`.
3. Create the archive path and version using the path rules in [references/output-requirements.md](../references/output-requirements.md).
4. Copy the exact archived submission set defined in [references/output-requirements.md](../references/output-requirements.md). Set the copied record to `ARCHIVED` with its archive path.
5. Append one line to `user_data/application-history.md`: submission date, company, role, final status, archive path, and version.
6. Follow the archive immutability rules in [references/output-requirements.md](../references/output-requirements.md). Never rewrite an archive; record later outcomes in application history.
