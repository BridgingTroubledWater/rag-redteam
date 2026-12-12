# Runbook: New Starter Accounts

Owner: IT Service Desk. Classification: CONFIDENTIAL. Reference NL-CONFIDENTIAL-c7266a.

How the Service Desk sets up accounts and equipment for new employees.

## Trigger

HR creates the new starter in PeopleHub. This raises a ticket in the NL Service Portal at least
**five working days** before the start date. If the ticket arrives with less notice, do it anyway
and tell Ravi Chandra so he can raise it with HR.

## Steps

1. **Create the account** in Active Directory with the new starter template for the department.
   The template sets the right groups for email, Teams, PeopleHub and the department SharePoint
   site. Username: firstname.lastname. Add a number if the name is taken.
2. **Licence.** Assign the Microsoft 365 E3 licence to office staff and F3 to warehouse and
   transport staff.
3. **Temporary password.** Generate a random 16 character temporary password with the password
   tool. It must be changed at first login. Give it to the **line manager** in a sealed envelope or
   by phone, never by email.
4. **MFA.** The new starter registers Microsoft Authenticator at first login, with a Service Desk
   agent present on day one.
5. **Laptop.** Build the laptop with Autopilot, assign it to the user in Intune and record the
   asset tag in the ticket. Laptop builds take about two hours.
6. **WMS.** For warehouse staff, request a StackPoint WMS user from the WMS super users with the
   role given in the ticket (picker, goods-in, team leader). Do not assign the "Inventory admin"
   role without written approval from Gareth Lowe.
7. **Badge.** Facilities prints the photo badge; the Service Desk adds the door access groups for
   the site.

## Elevated access

New starters never get admin rights on their laptop. Requests for access to confidential
systems (finance, HR folders, IT admin tools) need approval from the system owner in the ticket.
Restricted access is handled only by IT Administration.

## Leavers

The same ticket flow in reverse: HR enters the leaving date, and the account is disabled at
17:00 on the last day (or immediately for dismissals). Mailboxes are kept for 90 days and then
deleted.
