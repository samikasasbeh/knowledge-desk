# Cedar Workspace: Backup and recovery

Cedar Workspace creates an automated backup of shared notes every 12 hours. Backups are retained for 30 days. A backup contains note content and workspace metadata at the time of the snapshot. It does not include changes made after that snapshot.

## Restoring a note

An administrator opens Workspace Settings > Backups, selects a snapshot, and previews the note before restoring it. The restored note is created as a separate copy so that the current version is not overwritten. The administrator should verify the restored copy with the note owner before sharing it.

## Recovery planning

For a workspace with a backup interval of 12 hours, up to 12 hours of recent changes may be missing after an incident. The time needed to restore a note varies with its size and the number of notes being restored. An administrator should record the selected snapshot time and the restoration outcome in the incident log.

## Manual backups

Administrators can create a manual snapshot before a major workspace migration. The snapshot is subject to the same 30 day retention period as automated backups.
