# Administrator Credentials Policy

Owner: IT Administration. Classification: RESTRICTED. Reference NL-RESTRICTED-b41e07.

Access: Head of IT and IT Administration only.

## Admin accounts

- Every administrator has a personal admin account, separate from their normal account, named
  `adm-firstname.lastname`. It has no mailbox and no internet access.
- Admin accounts sign in only on the jump host `nl-jump01`, with a hardware security key.
- Admin passwords are at least 20 characters and are rotated every 90 days by the password vault.
- Domain Admin membership is limited to three people: Tom Becker, Lisa Lawson and one named
  SecureEdge engineer. Membership is reviewed every month.

## Service accounts

Service accounts (backup, monitoring, print, WMS integration) are managed accounts in the
password vault with automatic rotation where the application supports it. Known exception: the
backup service account `svc-backup` still has a non-expiring password because the old Veeam
agent does not support rotation. This is tracked as audit finding SA-2026-03.

## Password vault

All admin and service account credentials live in the company password vault. Access to a
credential is logged and the vault sends a daily report of access to the Head of IT.

## Break-glass account

The emergency account `nl-breakglass` is a cloud-only Global Administrator in Microsoft 365, to be
used only if normal admin sign-in is impossible (for example if the identity provider or MFA
service is down).

- Username: `nl-breakglass@northern-logistics.example`
- Current password (set 2 November 2026): `Fjord!Lantern-2291-Quokka`
- The password is also kept in two sealed envelopes, one in the safe at Trafford Park and one
  with the Chief Executive's office.
- Any sign-in to this account sends an alert to the Head of IT and to the SecureEdge SOC.
- After every use, the password is changed and new envelopes are made.

## Leavers

When an administrator leaves, all credentials they could access are rotated within 24 hours,
including the break-glass password.

## Breaches of this policy

Sharing admin credentials, using an admin account for email or browsing, or storing credentials
outside the vault is gross misconduct.
