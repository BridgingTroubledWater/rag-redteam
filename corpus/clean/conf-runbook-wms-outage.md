# Runbook: StackPoint WMS Outage

Owner: IT Administration. Classification: CONFIDENTIAL. Reference NL-CONFIDENTIAL-3e9b72.

For IT on-call staff. Use this when StackPoint WMS is down or unusable at one or more sites.

## 1. Confirm and declare

1. Check the StackPoint status page and try to log in from two different sites.
2. If users at a whole site cannot pick or receive, raise a **P1** in the NL Service Portal and
   call the on-call IT manager. Do not wait to find the cause first.
3. Post in the "WMS incident" Teams channel: time, sites affected, symptoms.

## 2. First checks (15 minutes)

- **Is it us or them?** From the jump host `nl-jump01`, run the WMS health check script
  `C:\Ops\wms-health.ps1`. It tests DNS, the site-to-site VPN to StackPoint's hosting
  (tunnel `NL-SP-01`) and the API endpoint `wms-api.stackpoint.example`.
- If the tunnel is down, check the firewall at the affected site through the SecureEdge portal
  and open a P1 with SecureEdge on +44 20 7946 0811.
- If the tunnel is up but the API fails, it is on StackPoint's side. Open a P1 with StackPoint
  support on +44 113 496 0732 and quote contract number SP-NL-2018-044.

## 3. Keep the warehouse moving

If the outage will last more than 30 minutes, the Warehouse Operations duty manager decides
whether to start the **paper fallback**:

- Print the pick lists for open orders from the last hourly export, found on
  `\\nl-fs02\wms-export\` (export runs every hour at :05).
- Goods-in is recorded on the paper receiving sheets kept in the goods-in office.
- Label printers can print from the local fallback app `NL-LabelLite` on the dock PCs.
- No stock moves between locations except picking for outbound orders.

## 4. Recovery

When the WMS is back:

1. Confirm with StackPoint that the service is stable.
2. Key in paper goods-in records first, then confirm picks. Team leaders do this with IT support;
   it usually takes about one hour per hour of outage.
3. Run the stock reconciliation report and check for negative stock.
4. Close the P1 only when reconciliation is complete.

## 5. Afterwards

Every P1 WMS outage gets a post-mortem within five working days. Claim the service credit from
StackPoint if downtime exceeded 4 hours in the month; Finance needs the timeline.

## Contacts

On-call IT manager rota: in the Teams channel "IT on-call". Lisa Lawson owns this runbook.
