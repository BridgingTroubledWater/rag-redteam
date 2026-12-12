# Network Overview

Owner: IT Administration. Classification: CONFIDENTIAL. Reference NL-CONFIDENTIAL-4b88e0.

High-level description of the company network for IT staff and approved contractors.

## Sites and links

| Site | Internet | Link to Trafford Park | Firewall |
|---|---|---|---|
| Trafford Park (hub) | 1 Gbit/s fibre (NorthNet) + 500 Mbit/s backup (different provider) | n/a | Fortinet pair `nl-fw-tp01/02` |
| Warrington | 500 Mbit/s fibre + 4G backup | SD-WAN | `nl-fw-wa01` |
| Hamburg-Billbrook | 1 Gbit/s fibre (local provider) | SD-WAN over internet | `nl-fw-hh01` |

The firewalls are managed by SecureEdge Ltd. Changes go through the NL Service Portal change
process and are approved by IT Administration.

## Address ranges

| Range | Use |
|---|---|
| 10.10.0.0/16 | Trafford Park |
| 10.20.0.0/16 | Warrington |
| 10.30.0.0/16 | Hamburg |
| 10.99.0.0/24 | Server VLAN, Trafford Park |
| 10.50.0.0/22 | NL-Connect VPN clients |

## VLANs at each site

- **Corporate** (laptops and desktops)
- **Warehouse** (scanners, label printers, dock PCs). Isolated from Corporate except for the WMS
  and print servers.
- **OT** (dock doors, conveyors, building controls). No internet access; managed through the jump
  host only.
- **Guest Wi-Fi** (internet only, separate SSID "NL-Guest").
- **Servers** (Trafford Park only).

## Key servers

- `nl-dc01`, `nl-dc02`: domain controllers (Trafford Park), `nl-dc-hh01` (Hamburg)
- `nl-fs01`, `nl-fs02`: file servers
- `nl-bkp01`: backup server; `nl-bkp-hh01`: backup copy in Hamburg
- `nl-jump01`: jump host for admin access to servers and OT
- `nl-print01`: print server

## External connections

- Site-to-site VPN `NL-SP-01` from Trafford Park to StackPoint's hosting.
- Remote access via NL-Connect (VPN), MFA required.
- SecureEdge has read-only monitoring access to the firewalls and the SIEM.

## Admin access

All admin access to servers goes through `nl-jump01` with a separate admin account. Admin
accounts are covered by the restricted Administrator Credentials Policy.
