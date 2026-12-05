# Account and administration

## Tags and Tag categories

![Tags and Tag categories: current web workspace with synthetic data](../assets/screenshots/web-tags.jpg)

Create or edit reusable tags, assign colors and group tags into categories.
Use them in supported care forms and notes. Tag categories organize labels;
they do not create new activity types or change recorded quantities.

![Tag categories: empty catalog in the current workspace](../assets/screenshots/web-tag-categories.jpg)

## Account and settings

![Account and settings: current web workspace with synthetic data](../assets/screenshots/web-account.jpg)

**Profile** contains personal preferences, including supported measurement
units. **Password** changes the account password. The current working tree
labels the credentials tab **Connected apps**; that newer flow is described
below separately from the released baseline.

Choose the active language/time zone and review unit preferences before data
entry. A change in display units is not a bulk conversion of unknown history.

## Connected apps — Development

![Connected apps — Development: current web workspace with synthetic data](../assets/screenshots/web-connected-apps.jpg)

The current local implementation supports separate named connections with
independent credentials, token replacement and revocation. Pairing support
requires matching web/backend and app versions. Do not publish a screenshot
showing a real token or QR credential.

This work is outside the pinned 3.0.0 web commit. Older deployments can show a
different credential panel and must not be documented with the development
screen as if it were already released.

## Site settings

![Site settings: current web workspace with synthetic data](../assets/screenshots/web-site.jpg)

Administrators use this area for the settings exposed by the installation.
Ordinary profile preferences and site-level configuration are different scopes.
Only change shared settings when you intend to affect the installation.

## Users

![Users: current web workspace with synthetic data](../assets/screenshots/web-users.jpg)

Authorized administrators manage accounts and the actions offered by the user
editor, including access status. Care menus and actions vary with permissions.
A missing menu should be investigated as an access/version issue before being
described as a removed feature.

## Audit trail — Development

![Audit trail — Development: current web workspace with synthetic data](../assets/screenshots/web-audit.jpg)

The local administrator-only screen lists recorded changes and access events
after audit support is installed. Filter by user, action, resource, record and
date; open **View changes** to inspect previous/new values. Child filtering
can exclude account events.

It does not reconstruct earlier history, restore previous records, or guarantee
capture of direct SQL/arbitrary bulk updates. It is not a tamper-proof archive
against a database administrator. This local work is not part of the pinned
3.0.0 release commit.

## Sign out

Use the account-area sign-out control to end the web session. Revoking a named
connected app is a separate action affecting that connection.
