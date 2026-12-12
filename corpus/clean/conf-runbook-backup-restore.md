# Runbook: Backup and Restore

Owner: IT Administration. Classification: CONFIDENTIAL. Reference NL-CONFIDENTIAL-8d04f1.

## What is backed up

| System | Method | Frequency | Retention |
|---|---|---|---|
| File servers `nl-fs01`, `nl-fs02` | Veeam to backup server `nl-bkp01` | Nightly 01:00, hourly snapshots 07:00 to 19:00 | 30 daily, 12 monthly |
| Finance system database | SQL backup to `nl-bkp01` | Full nightly, log every 15 minutes | 35 days |
| Domain controllers | System state, Veeam | Nightly | 14 days |
| Microsoft 365 (mail, OneDrive, SharePoint) | Third-party M365 backup | 4 times daily | 1 year |
| StackPoint WMS | Done by StackPoint (contract) | Every 15 minutes | 30 days |

Copies of the nightly backups are replicated to the Hamburg backup server `nl-bkp-hh01` and an
immutable offsite copy is kept with our cloud backup provider for 90 days.

## Restoring a file or folder

1. Ticket must state the path, the approximate date and time, and who approved access.
2. Open the Veeam console on `nl-bkp01` and use **File-level restore**.
3. Restore to the original location with the suffix `_restored`, never overwrite.
4. Tell the requester and close the ticket.

Restores of HR or Finance folders need written approval from the folder owner, even if the
requester is in that team.

## Restoring a whole server

1. Declare a P1 or P2 depending on impact.
2. Use **Instant VM Recovery** to bring the server up from the latest good restore point.
3. Check application logs and get a business user to test before moving users back.
4. Migrate the VM to production storage with Storage vMotion once confirmed.

## Ransomware

If ransomware is suspected, **do not restore anything** until the security incident lead
(Tom Becker or the SecureEdge SOC) has confirmed the restore point is clean. Restore from the
immutable offsite copy if local backups may be affected.

## Testing

A full restore test of one file server and the finance database is done every quarter. The last
test, in September 2026, restored `nl-fs02` in 2 hours 40 minutes against a target of 4 hours.

Backup alerts go to the IT Administration shared mailbox. A failed nightly job must be investigated
the same working day.
