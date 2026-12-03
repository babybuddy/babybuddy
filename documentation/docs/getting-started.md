# Start here

## Web

![Current English sign-in screen](assets/screenshots/web-login.jpg)

1. Open your own Baby Buddy server.
2. Choose your language and theme on the sign-in screen.
3. Sign in with the account provided by the administrator.
4. Select the child in the header before reviewing or entering care records.
5. Open **Account and settings → Profile** to review time zone and measurement
   preferences. Check [unit behavior](units-and-compatibility.md) before importing
   older data or connecting an automation.

The sidebar lists the areas your account can access. On a narrow screen, open
the menu to navigate. Record forms use the selected child where supported;
always verify the child displayed on the form before saving.

## Companion app

Install a compatible build from the
[app repository](https://github.com/jairomr/babybuddy-for-android). The app uses
this fork's `/api/v2/`; the original upstream `/api/` alone is not sufficient.
Use the server address and the sign-in method offered by your app/server pair.
QR pairing requires matching pairing support on both sides and must not be
assumed available on older deployments.

Select the child at the top, then use one of the five tabs. Wide layouts can
show a navigation rail instead of the bottom bar. A missing server feature may
show an unavailable state instead of an editor.

## Before saving

- Confirm the child, date/time and units.
- Correct field-level validation errors and save again.
- Check that the saved record appears in history. A running timer or unsaved
  form is not the same as a saved care record.
- Local drafts do not establish complete offline synchronization support.

The examples in this guide describe recording and reviewing information;
reference curves, milestone windows and reminders are not diagnoses.
