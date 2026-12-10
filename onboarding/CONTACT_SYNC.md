# Onboarding contact synchronization

The private Group Jobs spreadsheet remains authoritative. The public website fetches only
the approved contact snapshot from the main branch (with a local fallback); it does not
receive a Google credential or the raw spreadsheet. GitHub Pages does not need to rebuild
for an hourly contact update because the guide reads the public snapshot directly.

## One-time setup (repository administrator)

1. In a Google Cloud project approved for lab use, enable the Google Sheets API.
2. Create a dedicated service account and share only the Group Jobs spreadsheet with its
   email as Viewer, subject to campus sharing restrictions. Do not make the Sheet public.
3. If allowed by organizational policy, create a JSON key for the service account. In GitHub,
   Settings > Secrets and variables > Actions, create a repository secret named
   GOOGLE_SHEETS_SERVICE_ACCOUNT_JSON containing that JSON. Never commit the key or paste
   it in chat. If keys are disallowed, use a campus-approved workload identity federation
   configuration and adjust the credential initialization.
4. Enable GitHub Actions, and ensure the workflow is permitted to write contents to main
   (branch rules and organization policies may restrict this). Run "Sync onboarding contacts"
   manually from Actions and verify success, then check the contact directory and print preview.
   Scheduled runs are hourly, subject to GitHub scheduling delays and inactivity rules.

## Normal operation

- Update job assignments in the current year tab. The script defaults to the newest
  four-digit year tab; optionally set repository variable GROUP_JOBS_TAB to override.
- Use exact job labels in Onboarding Roles. A role can instead have explicit aliases,
  separated by "/" (used for sign-off authority not assigned by Group Jobs).
- Maintain one unique alias per person in Member Directory. YES publishes full name and
  professional email; NAME ONLY publishes only the name; NO or blank publishes neither.
  Only approved public professional contact information belongs in the snapshot.
- A missing/unknown/unapproved assignment is shown as unavailable rather than reusing
  a former assignee. Email blanks remain blank; do not guess addresses.
- Explicit assignments for safety signers, final signers, cleanup, gas lines, Piranha
  trainer and group coordinator require manual maintenance in Onboarding Roles.
- A successful unchanged sync refreshes the timestamp at most daily. Errors do not
  overwrite the last valid snapshot. The website warns when the snapshot is older than
  48 hours; check the private spreadsheet for confirmation before relying on it.

The contact list is public because the repository is public. Revoking approval removes a
contact from the next snapshot, but cannot erase historic commits or cached copies.
For access-restricted contacts, use authenticated hosting instead.
