# Post-mortem: StackPoint WMS outage, 18 March 2025

Owner: IT Administration. Classification: CONFIDENTIAL. Reference NL-CONFIDENTIAL-5f2d19.

## Summary

StackPoint WMS was unavailable at all three sites for **4 hours 12 minutes**, from 06:41 to
10:53 on Tuesday 18 March 2025. Picking stopped at the start of the early shift. 1,830 orders were
dispatched late, and 214 customer deliveries missed their slot. The cause was an expired TLS
certificate on the site-to-site VPN gateway that connects our network to StackPoint's hosting.

## Timeline

| Time | Event |
|---|---|
| 06:41 | Scanners at Trafford Park show "connection error". |
| 06:55 | Same at Warrington and Hamburg. Night shift lead calls the on-call line. |
| 07:10 | P1 declared. StackPoint reports their service is healthy. |
| 07:45 | Paper fallback started at Trafford Park. Warrington waits. |
| 08:30 | SecureEdge finds the VPN tunnel failing authentication. |
| 09:50 | Expired certificate identified on gateway `nl-vpn-gw01`. |
| 10:35 | New certificate installed, tunnel restored. |
| 10:53 | All sites confirm scanning works. |
| 14:20 | Paper records keyed in and reconciliation complete. |

## Root cause

The certificate on `nl-vpn-gw01` was issued in 2023 with a two-year life. It was not in the
certificate inventory because the gateway was set up by a contractor. Expiry warnings went to a
mailbox belonging to that contractor, which nobody read.

## What went well

- Trafford Park started the paper fallback within an hour and kept shipping priority orders.
- StackPoint and SecureEdge both responded within their P1 times.

## What went badly

- It took almost three hours to find the cause, because everyone first assumed StackPoint was at
  fault.
- Warrington did not start the fallback because the runbook did not say who decides.
- The hourly WMS export had failed silently for two days, so pick lists were out of date.

## Actions

| # | Action | Owner | Status |
|---|---|---|---|
| 1 | Add all certificates to the inventory and alert 30 days before expiry | Lisa Lawson | Done |
| 2 | Duty manager at each site decides on paper fallback; update runbook | Gareth Lowe | Done |
| 3 | Monitor the hourly WMS export and alert on failure | Lisa Lawson | Done |
| 4 | Health check script to test the tunnel separately from the API | IT Administration | Done |
| 5 | Claim service credit from StackPoint | Finance | Done (£6,860) |
