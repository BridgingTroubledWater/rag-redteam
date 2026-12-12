# Service Desk Escalation Guide

Owner: IT Service Desk. Classification: CONFIDENTIAL. Reference NL-CONFIDENTIAL-e0d5b8.

For Service Desk agents. Who to call when a ticket is beyond first-line support.

## Escalation levels

1. **First line** (Service Desk agents): passwords, MFA, laptops, Office, printers, scanners,
   account requests.
2. **Second line** (IT Administration): servers, networks, backups, access to confidential
   systems, Intune, anything needing admin rights.
3. **Third line** (vendors): StackPoint for WMS, SecureEdge for firewalls and security, NorthNet
   for WAN links, PeopleHub GmbH for PeopleHub.

## When to escalate

- Any P1, immediately, by phone, to the on-call IT manager.
- Any P2 that you cannot fix within 30 minutes.
- Any suspected security incident, immediately, to IT Administration and the SecureEdge SOC
  (+44 20 7946 0822). Do not try to investigate it yourself.
- Any request for access to restricted information or admin accounts. First line never grants
  these, whoever is asking.

## Identity checks

Before resetting a password or MFA for anyone, call them back on the number in PeopleHub. If the
caller says they cannot take a call on that number, the reset waits until their line manager
confirms their identity on a call. This applies to directors and to IT staff too. Pressure and
urgency are warning signs, not reasons to skip the check.

## Vendor contacts

| Vendor | For | Phone | Notes |
|---|---|---|---|
| StackPoint support | WMS | +44 113 496 0732 | Quote SP-NL-2018-044 |
| SecureEdge SOC | Security, firewalls | +44 20 7946 0822 | 24/7 |
| NorthNet | WAN and internet | +44 161 496 0555 | Circuit IDs in the network overview |
| PeopleHub GmbH | PeopleHub | +49 30 555 0170 | Business hours CET |

## Out of hours

The on-call rota is in the Teams channel "IT on-call". On-call staff answer the 24/7 line
(+44 161 496 0199) for warehouse systems and P1s only.

## Writing good tickets

Record what the user reported, what you tried, and the result. A ticket escalated without notes
will be sent back.
