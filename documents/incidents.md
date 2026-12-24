# Cedar Workspace: Incident response

An incident is an unexpected event that disrupts access to Cedar Workspace or puts shared notes at risk. The incident lead coordinates the response and records decisions in the incident log. The on-call administrator checks workspace status and gathers the affected workspace names, timestamps, and error messages.

## Triage

If users cannot open notes, first check whether the problem affects one user or the whole workspace. For one user, review membership and role settings. For multiple users, check the workspace status and notify the incident lead. Avoid changing access settings for the entire workspace until the cause is understood.

## Escalation

The on-call administrator escalates to the incident lead when shared notes are unavailable for more than 15 minutes or when data loss is suspected. The incident lead decides whether to initiate recovery from a backup. A recovery decision and the selected snapshot time must be recorded in the incident log.

## Closure

Once service is restored, the incident lead confirms access with an affected user and records the resolution time. The team reviews the incident within five business days and identifies follow-up work.
