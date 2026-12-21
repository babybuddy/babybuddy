# Managing Users

## Creating a User

<video style="max-width: 320px;" autoplay controls loop muted playsinline>
  <source src="../../assets/videos/user_add.mp4" type="video/mp4">
</video>

## Changing User Settings

<video style="max-width: 320px;" autoplay controls loop muted playsinline>
  <source src="../../assets/videos/user_settings.mp4" type="video/mp4">
</video>

## Changing User Password

<video style="max-width: 320px;" autoplay controls loop muted playsinline>
  <source src="../../assets/videos/user_password.mp4" type="video/mp4">
</video>

## Caregiver Users

A caregiver is a user intended for a babysitter or other temporary carer. The
role is a Django group, so it grants a set of model permissions and nothing
more.

With the default group permissions, a caregiver can:

- view children, timers, feedings, diaper changes, sleep entries, medication,
  temperature, weight, notes and tummy time;
- add and edit feedings, diaper changes, sleep entries, timers, medication,
  temperature, weight, notes and tummy time, through both the web interface and
  the API;
- open the child dashboard, the timeline and the reports for those entry types;
- read the [app data](../api.md#app-data) that applications keep through the
  API, without changing it.

With those defaults, a caregiver cannot:

- delete any entry, including a timer;
- see or record pumping, height, BMI or head circumference, in lists, on the
  dashboard, in the timeline or in reports;
- manage children, tags, users, change site settings or reach the database
  admin area.

The group is a starting point, not a fixed role. A caregiver is an ordinary
Django user, so the permissions can be extended per user afterwards — grant the
ones the group does not include, such as pumping or the growth measurements —
from the database admin area at `/admin/`, where Django's built-in permission
picker lives. The granularity is **additive only**: Django has no per-user deny,
so an individual can be given more than the group, not less. Take a permission
away from one caregiver and it either stays granted through the group or has to
be removed for everybody.

Group permission changes apply to all existing members, not just newly created
users. Each migration run adds any missing default permissions back to the
group and retains manually added permissions. Removing a default from the group
is therefore not a lasting restriction: the next `migrate` restores it.
Per-user permissions are the way to extend one caregiver's access without
changing everybody else's defaults.

Converting a timer into a feeding, sleep or tummy-time entry deletes the timer.
A caregiver can do this for the timers they started. Converting another user's
timer requires `core.delete_timer`, which also permits deleting any timer.
Editing a timer does not change who it belongs to, and changing the user of an
existing timer through the API also requires `core.delete_timer`.

Tags already attached to an entry remain visible and are preserved when a
caregiver edits the entry without changing its tags. Changing tag assignments
requires `core.change_tag`; creating new tag names additionally requires
`core.add_tag`. These permissions are not included in the caregiver group.

!!! warning "The role is not limited to one child"

    A caregiver has access to every child on the instance, and may edit entries
    that other users created. There is no per-child grant, and Baby Buddy does
    not record which user created an entry, so a caregiver's entries cannot be
    told apart from anyone else's afterwards.

To withdraw access, clear the **Active** checkbox on the user, or delete the
user. Subsequent web and API requests are denied, including requests using an
existing API key. Do not simply clear the **Caregiver** checkbox in Baby Buddy's
user form: saving with neither restricted role selected makes the account a
standard (superuser) user. Removing group membership directly in Django's admin
does not itself change the superuser flag, but any other permissions remain.

Read only and caregiver are mutually exclusive: a caregiver creates entries,
which is exactly what the read-only role forbids. Caregiver and **Staff** are
also mutually exclusive in the user form and the `createuser` command, because
staff access opens administrative pages. When converting an existing account,
review its other groups and individual permissions as well. Changing a role
does not remove those additional grants, so switching an extended caregiver to
read only does not necessarily remove all write access.

## Access Expiry

A user can be given an **Access expires** time in the user form, for example
for a babysitter who helps out for a weekend. From that time on, the user is
signed out, cannot sign in and cannot use the API, including with an existing
API key. The account itself is left unchanged: clearing or moving the time
restores access. Users cannot change their own expiry time.

## Caregivers from Another Application

An application can create a caregiver without the admin area, through the
[API](../api.md) at `/api/caregivers/`. It needs the same permissions as adding
a user in the admin area, so caregivers and read-only users cannot create
caregivers of their own.

```bash
curl -X POST https://baby.example.com/api/caregivers/ \
  -H "Authorization: Token <api key>" \
  -H "Content-Type: application/json" \
  -d '{"username": "grandma", "email": "grandma@example.com", "first_name": "Grandma", "access_expires": "2026-10-04T18:00:00+02:00"}'
```

The account is a caregiver with the group defaults described above. It is meant
to be used through its API key, which is returned in the response to that
request and not again.

An `email` address is optional, whether it is given when the account is created
or later. Without one the account has no usable password and the API key is the
only way in. With one it has a password nobody knows, so its owner can use the
forgot-password flow to set a password of their own and sign in to Baby Buddy
directly. `access_expires` is optional and is the same
[Access Expiry](#access-expiry) as in the user form.

The route reaches caregiver accounts and nothing else. An account in any other
role, or with staff or superuser status, cannot be read or changed through it,
and the role of an account made here cannot be raised through it either —
there is no staff, superuser or groups field to send. There is no delete: to
withdraw access, `PATCH` the account with `"is_active": false`, or set an
`access_expires` in the past.

## Creating a User from the Command Line

A user's type can be:

- Caregiver (can view the child dashboard and add/edit feedings, diaper
  changes, sleep entries, timers, medication, temperature, weight, notes and
  tummy time for every child on the instance. Intended for a babysitter or
  other temporary carer; the default timer and tag restrictions above apply)
- Read only (can access all data but not make new entries)
- Standard (default, can access and make/edit any type of entry)
- Staff (can access user management, site settings and the Database Admin area;
  available actions still depend on the account's permissions)

There are 2 ways you can create a user from the command line:

1. Passing user's password as an argument:

```shell
python manage.py createuser --username <username> --password <password>
```

This will create a user with the standard privileges.

2. Interactively setting user's password:

```shell
python manage.py createuser --username <username>
```

You will then be prompted to enter and confirm a password.

- If you want to create a user with read only privileges, pass in the `--read-only` flag:

```shell
python manage.py createuser --username <username> --password <password> --read-only
```

- To create a caregiver who can log feedings, diaper changes, sleep, timers,
  medication, temperature, weight, notes and tummy time, pass `--caregiver`.
  It cannot be combined with `--read-only` or `--is-staff`:

```shell
python manage.py createuser --username <username> --password <password> --caregiver
```

- If you want to create a user with the highest level of permission, you can append the `--is-staff` argument:

```shell
python manage.py createuser --username <username> --is-staff
```

- Another argument you can use with this command is `--email`

```shell
python manage.py createuser --username <username> --email <email>
```

- To get a list of supported commands:

```shell
python manage.py createuser --help
```

## Feature visibility

Open **User → Settings → Hidden features**, select any activities or
measurements you want to hide, and save. New accounts show all features by
default. Your choices apply to the navigation, quick-add menus, dashboards,
timeline, and report listings for your account. Clear a selection to show
the feature again. Permissions continue to govern access through direct
links and the API.
