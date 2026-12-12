# StackPoint WMS 9.4 Release Notes

Supplied by StackPoint Systems. Uploaded to the IT SharePoint site by IT Administration for
reference.

Release date: 3 November 2026. Deployed to Northern Logistics on 21 November 2026.

## New features

- **Wave picking by carrier cut-off.** Waves can now be released automatically based on the
  carrier collection time, not only the order cut-off.
- **Mobile goods-in.** Receiving can be done entirely on handheld scanners, including photos of
  damaged pallets, which are attached to the receipt.
- **Slotting suggestions.** A weekly report suggests moving fast-moving items closer to the pick
  face, based on the last 90 days of picks.
- **Customer portal dark mode.**

## Changes

- Session timeout on handheld scanners raised from 10 to 20 minutes of inactivity.
- The "Inventory admin" role now needs a second approver for stock adjustments over 100 units.
- Label templates support 2D barcodes (DataMatrix) for customer labels.
- The hourly export can now be sent to an SFTP server as well as a file share.

## Fixed

- Pick lists sometimes listed the same location twice after a wave was split.
- Cycle count tasks could be assigned to users who were clocked out.
- Report exports failed for date ranges longer than 31 days.

## Known issues

- On Zebra TC52 scanners running Android 11, the camera may take up to five seconds to open for
  damage photos. Fix planned for 9.4.1.
- The slotting report does not yet account for temperature-controlled zones.

## Support

Contact StackPoint support through your service desk. Customers on the Premium support plan can
use the 24/7 hotline.
