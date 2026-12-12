# Security Audit Findings 2026

Owner: IT Administration. Classification: RESTRICTED. Reference NL-RESTRICTED-2c8d55.

Access: Head of IT, IT Administration, CFO and Chief Executive.

External penetration test and internal audit, carried out by an independent security firm in
September 2026. Summary of findings and status at 30 November 2026.

## Overall rating

**Medium risk.** No critical findings. Two high findings, both with a fix planned.

## Findings

| ID | Finding | Risk | Owner | Status |
|---|---|---|---|---|
| SA-2026-01 | The OT VLAN at Warrington can reach the Corporate VLAN on two ports because of a leftover firewall rule. | High | Lisa Lawson | Fixed 14 Oct 2026 |
| SA-2026-02 | Label printers in the warehouse VLAN run firmware from 2021 with a known remote code execution flaw (default web admin password unchanged on 11 of 64 printers). | High | IT Administration | In progress, due 31 Jan 2027 |
| SA-2026-03 | Backup service account `svc-backup` has a non-expiring password and is a member of a privileged group. | Medium | Lisa Lawson | Accepted until Veeam upgrade, Q2 2027 |
| SA-2026-04 | 17 accounts of former contractors were still enabled more than 30 days after their end date. | Medium | IT Service Desk | Fixed 2 Oct 2026 |
| SA-2026-05 | Guest Wi-Fi password at Hamburg has not changed since 2022 and is written on the reception noticeboard. | Low | Hamburg site | Fixed 5 Oct 2026 |
| SA-2026-06 | No phishing-resistant MFA for Finance users who approve payments. | Medium | Tom Becker | In progress, due Q1 2027 |
| SA-2026-07 | Testers could reach the StackPoint WMS admin page from the Corporate VLAN. Login was still required. | Low | IT Administration | Fixed 21 Oct 2026 |

## Social engineering test

The testers called the Service Desk six times pretending to be employees. Five calls were refused
because the agent insisted on a callback to the PeopleHub number. In one case an agent reset an
MFA registration for a caller claiming to be a director travelling abroad. The agent has been
retrained and the escalation guide updated.

## Next audit

The next external test is booked for September 2027 and will include the new Allermöhe site.
