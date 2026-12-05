# API

### Connected app sessions

`POST /api/v2/session/connect/` accepts `{"key": "<individual app token>"}` and
returns the existing session response with `Cache-Control: no-store`. Bootstrap
CSRF using `GET /api/v2/session/` and send its cookie and `X-CSRFToken` header.
An invalid, revoked, or inactive account token returns 401. Legacy shared tokens
are not accepted by this endpoint.

The resulting Django session is bound to the connected app and checked on each
request. Revocation, token replacement, account expiry, or deactivation invalidates
it. These sessions can use permitted care endpoints under `/api/v2/` and media;
they cannot manage connected apps, credentials, accounts, users, or password
recovery. Normal web sessions and existing API routes retain their behavior.

Baby Buddy's existing API under `/api/` uses the
[Django REST Framework](https://www.django-rest-framework.org/) (DRF).
New endpoints use [Django Ninja](https://django-ninja.dev/) under `/api/v2/`.
Existing clients can continue using the original routes and authentication.

## API v2

The new API has its own URL namespace (`api-v2`), interactive documentation at
`/api/v2/docs`, and OpenAPI schema at `/api/v2/openapi.json`.

Currently, its only operation is `GET /api/v2/health/`, which returns:

```json
{ "status": "ok" }
```

This public liveness endpoint does not query the database or external services;
it does not indicate that those dependencies are ready. Other HTTP methods are
not supported. The documentation and schema are also publicly accessible.

Future operations default to Django session authentication. Each feature must
define its authorization rules explicitly; the legacy API's DRF token and model
permission handling are not automatically applied to Ninja. No existing business
endpoints have been migrated to v2.

## Existing API

The sections below describe the existing DRF API.

The only requirement for (most) requests is to set the `Authorization` header as
described in the [Authentication](#authentication) section. The one exception is
the `/api` endpoint, which lists all available endpoints and does not require
authorization.

Currently, the following endpoints are available for `GET`, `OPTIONS`, and
`POST` requests:

- `/api/app-data/` (see [App Data](#app-data))
- `/api/bmi/` (Body Mass Index)
- `/api/children/`
- `/api/changes/` (Diaper Changes)
- `/api/feedings/`
- `/api/head-circumference/`
- `/api/height/`
- `/api/notes/`
- `/api/pumping/`
- `/api/sleep/`
- `/api/tags/`
- `/api/temperature/`
- `/api/timers/`
- `/api/tummy-times/`
- `/api/weight/`

## Authentication

The [TokenAuthentication](https://www.django-rest-framework.org/api-guide/authentication/#tokenauthentication)
and [SessionAuthentication](https://www.django-rest-framework.org/api-guide/authentication/#sessionauthentication)
are enabled by default. Session authentication covers local API requests made by
the application itself. Token authentication allows external requests to be
made.

:exclamation: **In a production environment, token authentication should only
be used for API calls to an `https` endpoint.** :exclamation:

Open **Account and settings → Connected apps** in the new interface to create
a named connection. Each connection has its own token, available by copying or
[scanning a QR code](login-qr-code.md). Tokens are shown only when created or
replaced; only their hashes are stored. Revoking one connection does not revoke
other connections. Connections inherit the current permissions and access expiry
of their owner. Existing shared keys remain accepted by the existing endpoints.

To use a connection token with the existing data API, set the request
`Authorization` header to `Token <connection-token>`. E.g.

    Authorization: Token 2h23807gd72h7hop382p98hd823dw3g665g56

If no `Authorization` header set, or the key is not valid the API will return
`403 Forbidden` with additional details in the response body.

## Schema

The API schema in [OpenAPI format](https://swagger.io/specification/) can be
found in the [`openapi-schema.yml`](https://github.com/babybuddy/babybuddy/tree/master/openapi-schema.yml)
file in the project root. A live version is also available at the `/api/schema` path of
a running instance.

## `GET` Method

### Request

The `limit` and `offset` request parameters can be used to limit
and offset the results set respectively. For example, the following request
will return five diaper changes starting from the 10th diaper change entry:

```shell
curl -X GET 'https://[...]/api/changes/?limit=5&offset=10' -H 'Authorization: Token [...]'
```

```json
{
  "count": 20,
  "next": "https://[...]/api/changes/?limit=5&offset=15",
  "previous": "https://[...]/api/changes/?limit=5&offset=5",
  "results": []
}
```

Field-based filters for specific endpoints can be found the in the `filters`
field of the `OPTIONS` response for specific endpoints.

Single entries can also be retrieved by adding the ID (or in the case of a
Child entry, the slug) of a particular entry:

```shell
curl -X GET https://[...]/api/children/gregory-hill/ -H 'Authorization: Token [...]'
```

```json
{
  "id": 3,
  "first_name": "Gregory",
  "last_name": "Hill",
  "birth_date": "2020-02-11",
  "slug": "gregory-hill",
  "picture": null
}
```

```shell
curl -X GET https://[...]/api/sleep/1/ -H 'Authorization: Token [...]'
```

```json
{
  "id": 480,
  "child": 3,
  "start": "2020-03-12T21:25:28.916016-07:00",
  "end": "2020-03-13T01:34:28.916016-07:00",
  "duration": "04:09:00",
  "nap": false
}
```

### Response

Returns JSON data in the response body in the following format:

```json
{
    "count":<int>,
    "next":<url>,
    "previous":<url>,
    "results":[{...}]
}
```

- `count`: Total number of records (_in the database_, not just the response).
- `next`: URL for the next set of results.
- `previous`: URL for the previous set of results.
- `results`: An array of the results of the request.

For single entries, returns JSON data in the response body keyed by model field
names. This will vary between models.

## `OPTIONS` Method

### Request

All endpoints will respond to an `OPTIONS` request with detailed information
about the endpoint's purpose, parameters, filters, etc.

### Response

Returns JSON data in the response body describing the endpoint, available
options for `POST` requests, and available filters for `GET` requests. The
following example describes the `/api/children` endpoint:

```json
{
    "name": "Child List",
    "renders": [
        "application/json",
        "text/html"
    ],
    "parses": [
        "application/json",
        "application/x-www-form-urlencoded",
        "multipart/form-data"
    ],
    "actions": {
        "POST": {
            "id": {
                "type": "integer",
                "required": false,
                "read_only": true,
                "label": "ID"
            },
            [...]
        }
    },
    "filters": [
        "first_name",
        "last_name",
        "slug"
    ]
}
```

## `POST` Method

### Request

To add new entries for a particular endpoint, send a `POST` request with the
entry data in JSON format in the request body. The `Content-Type` header for
`POST` request must be set to `application/json`.

Regular sanity checks will be performed on relevant data. See the `OPTIONS`
response for a particular endpoint for details on required fields and data
formats.

### Timer Field

`POST` requests also accept a `timer` field to model endpoints supporting duration
(Feeding, Sleep, Tummy Time). Set `timer` to a valid timer ID in a request instead of
the `start` and `end` fields. The new entry will use the `start` and `end` values
_from the Timer_ and if the timer is running it will be stopped by this operation.

Additionally, if the Timer has a child relationship, the `child` field will be
filled in automatically with the `child` value from the Timer.

The `timer` field will **always override** the relevant fields (`child`, `start`,
and `end`) on the request. E.g., a `POST` request with both the `timer` and `end`
fields will ignore the `end` field value and replace it with the Timer's `end`
value. The same applies for `start` and `child`. These fields are all **required**
if the `timer` field is _not_ set.

#### Example `timer` field usage

Create a new timer associated with a `child`:

```shell
curl --location --request POST '[...]/api/timers/' \
--header 'Authorization: Token [...]' \
--header 'Content-Type: application/json' \
--data-raw '{"child": 1}'
```

Note the timer `id` in the response:

```json
{
  "id": 5,
  "child": 1,
  "name": null,
  "start": "2022-05-28T19:59:40.013914Z",
  "duration": null,
  "user": 1
}
```

Create a new tummy time entry supplying only the timer `id`:

```shell
curl --location --request POST '[...]/api/tummy-times/' \
--header 'Authorization: Token [...]' \
--header 'Content-Type: application/json' \
--data-raw '{"timer": 5}'
```

Note that `child` and `start` match the timer values (and `end` is auto-populated):

```json
{
  "id": 162,
  "child": 1,
  "start": "2022-05-28T19:59:40.013914Z",
  "end": "2022-05-28T20:01:13.549099Z",
  "duration": "00:01:33.535185",
  "milestone": "",
  "tags": []
}
```

Also note that the timer has been deleted.

### Response

Returns JSON data in the response body describing the added/updated instance or
error details keyed by either the field in error or the general string `non_field_errors`
(e.g., when validation involves multiple fields).

## `PATCH` Method

### Request

To update existing entries, send a `PATCH` request to the single entry endpoint
for the entry to be updated. The `Content-Type` header for `PATCH` request must
be set to `application/json`. For example, to update a Diaper Change entry with
ID 947 to indicate a "wet" diaper only:

```shell
curl -X PATCH \
    -H 'Authorization: Token [...]' \
    -H "Content-Type: application/json" \
    -d '{"wet":1, "solid":0}' \
    https://[...]/api/changes/947/
```

Regular sanity checks will be performed on relevant data. See the `OPTIONS`
response for a particular endpoint for details on required fields and data
formats.

### Response

Returns JSON data in the response body describing the added/updated instance or
error details keyed by either the field in error or the general string `non_field_errors`
(e.g., when validation involves multiple fields).

## `DELETE` Method

### Request

To delete an existing entry, send a `DELETE` request to the single entry
endpoint to be deleted. For example, to delete a Diaper Change entry with ID
947:

```shell
curl -X DELETE https://[...]/api/changes/947/ -H 'Authorization: Token [...]'
```

### Response

Returns an empty response with HTTP status code `204` on success, or a JSON
encoded error detail if an error occurred (e.g. `{"detail":"Not found."}` if
the requested ID does not exist).

## Dashboard API v2

The Nuxt dashboard uses Django Ninja endpoints under `/api/v2/`, in the `api-v2`
URL namespace. Existing DRF endpoints and token clients under `/api/` are unchanged.

| Method and path                | Authentication and behavior                                                                                                                                                                                         |
| ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET /api/v2/session/`         | Public; returns username or null, CSRF token, language, timezone, local sandbox flag and translated UI messages.                                                                                                    |
| `POST /api/v2/session/login/`  | Public entry point with CSRF protection; accepts JSON `username` and `password`, establishes a Django session and returns the refreshed session/CSRF token. Inactive or expired accounts are rejected.              |
| `POST /api/v2/session/logout/` | Requires session authentication and CSRF; ends the session.                                                                                                                                                         |
| `GET /api/v2/dashboard/`       | Requires an active, unexpired session and `core.view_child`; returns children, permitted activity categories and records, total, truncation flag and server timestamp. Optional integer `child_id` filters records. |

Clients first request `/session/`, retain its CSRF cookie, and send the returned
token as `X-CSRFToken` on login/logout. The legacy `Authorization: Token ...`
header is not accepted as Ninja authentication.

Dashboard activity categories require their respective `core.view_<model>`
permission. Categories advertise `can_add` based on add permission, and each
record's `edit_path` is null without change permission. Permissions remain
model-wide, not per child. A child filter not present in the child list returns
404; missing child permission returns 403; missing/expired authentication returns 401.

The response contains up to 500 latest records per permitted category. `total`
counts all matching permitted records and `truncated` identifies an incomplete
projection. Ordering uses actual timestamps; date-only measurements use noon in
the user's timezone for display. This endpoint does not modify care records.

## App Data

An application that works with Baby Buddy sometimes needs to keep something of
its own about a child: a schedule it worked out, or a setting shared between the
devices it runs on. That is not an entry, and kept as a note it would show up
wherever notes do. `/api/app-data/` is the place for it instead. App data is
reachable through the API and the admin area only; it does not appear in the
timeline, on the dashboard, in reports or on a child's page.

Each entry belongs to one child and is named by `app`, the application's own
name, and `key`. Both are slugs: letters, numbers, `-` and `_`. There is one
entry for each child, app and key. `value` can be any JSON value -- an object, a
list, a string, a number -- of up to 64 KiB, measured as compact UTF-8 JSON.
Baby Buddy stores it as it is and does not look inside.

```shell
curl -X POST https://[...]/api/app-data/ \
    -H 'Authorization: Token [...]' \
    -H 'Content-Type: application/json' \
    -d '{"child": 1, "app": "my-app", "key": "sleep-plan", "value": {"naps": 3, "bedtime": "19:30"}}'
```

```json
{
  "id": 12,
  "child": 1,
  "app": "my-app",
  "key": "sleep-plan",
  "value": { "naps": 3, "bedtime": "19:30" },
  "created": "2026-10-31T09:12:44.218041+01:00",
  "updated": "2026-10-31T09:12:44.218068+01:00"
}
```

A second `POST` for the same child, app and key is refused with `400 Bad
Request` rather than taken as an update, so two devices that both create a key
cannot overwrite each other without knowing it. To change a value, find its
entry and send a `PATCH` to it:

```shell
curl -X GET 'https://[...]/api/app-data/?child=1&app=my-app&key=sleep-plan' \
    -H 'Authorization: Token [...]'

curl -X PATCH https://[...]/api/app-data/12/ \
    -H 'Authorization: Token [...]' \
    -H 'Content-Type: application/json' \
    -d '{"value": {"naps": 2, "bedtime": "19:00"}}'
```

The list can be filtered on `child`, `app` and `key`, and on `updated_min` and
`updated_max` for an application that wants to know what changed since it last
looked. A deleted entry does not show up there; [webhooks](configuration/webhooks.md)
announce `app_data.created`, `app_data.updated` and `app_data.deleted` like any
other change.

App data uses the same model permissions as the rest of the API:
`core.view_appdata`, `core.add_appdata`, `core.change_appdata` and
`core.delete_appdata`. Read-only users and caregivers can read it and cannot
change it. Permissions apply to the model, not to an application, so anyone who
can read app data reads all of it, for every application and every child. It is
no place for passwords, tokens or anything else that has to stay secret.

## Activity chart periods (v2)

`GET /api/v2/activity-charts/?child_id=1&start_date=2026-11-23&end_date=2026-11-29`

Requires Django session authentication, an active account and `core.view_child`.
Each source also requires its respective `core.view_<model>` permission, including
`core.view_timer` for active timers. The existing model-level access policy is
preserved; this does not introduce per-child ownership rules.
Dates are inclusive and interpreted in the active session time zone, at most
31 days. Invalid dates/ranges return 422, a missing child 404, denied access 403
and unauthenticated requests 401.

The response contains `activities`, `categories`, `time_zone` and `server_now`.
Activity fields: `id`, `kind`, `label`, `start_at`, `end_at`, `date`,
`ongoing`, `point` and `notes`. Date-only measurements have null timestamps.
Intervals intersecting the requested period retain their original timestamps;
clients clip them to the selected day. Active timers must belong to the selected
child. All matching authorized records are returned, without the dashboard
history's 500-record cap.

Categories provide `kind`, localized `label` and `color`, including
`__overlap__` and `__unrecorded__`. Stable default colors may be overridden with
`ACTIVITY_CHART_COLORS = {"sleep": "#6366f1"}` in Django settings.
The endpoint is read-only and preserves all existing DRF contracts.

## Nuxt workspace (v2)

`/api/v2/workspace/` exposes the permitted resource catalog, translated UI
messages, navigation groups and user preferences for the Nuxt interface. These
endpoints use Django session authentication and CSRF protection, not DRF tokens.
Model permissions and staff checks remain enforced on the server.

- `GET resources/{kind}/?page=1&child_id=1&search=...` returns a paginated list.
- `GET forms/{kind}/?child_id=1` returns initial fields; feeding supports
  `bottle=true`, and timer conversion supports `timer_id`.
- `GET resources/{kind}/{id}/` returns the editable record and field contract.
- `POST resources/{kind}/` and `POST resources/{kind}/{id}/` accept form data:
  `values` is a JSON object encoded as a string; optional `picture` or `image`
  parts carry files. Creation also accepts `timer_id` and `bottle`.
- `POST resources/{kind}/{id}/delete/` accepts a JSON object. Only child deletion
  requires `confirmation` containing the displayed child name, matching the
  classic form. Ordinary records do not require a typed name.
- `GET history/` supports pagination, child, kind, text and tag filters.
- `POST timers/start/` accepts an optional `child_id`; `GET timers/{id}/status/`
  returns the server timestamp, elapsed seconds, owner and permitted actions.
  `POST timers/{id}/restart/` restarts an existing timer.
- `GET/POST account/{section}/` handles `profile`, `password` and `site`.
  Site settings and user management require the existing administrative rights.
- `POST users/{id}/unlock/` clears an authorized user's login lock.
- `POST credentials/` explicitly retrieves the current user's API credential and
  device QR code; `regenerate=true` rotates it. Responses use `Cache-Control: no-store`.

Fields preserve the classic form's order, radio/child-photo choices, checkbox
`group`, `advanced` placement, numeric `min`/`max`/`step`, required/disabled state,
help text, file URLs and recent tag suggestions. Labels and choices use the
active Django language; date/time values use the active time zone. Validation
still runs through the original Django forms. Invalid input returns 422 with
field errors; missing records return 404, denied access 403 and absent sessions 401. A timer is consumed only after successfully saving its resulting activity
within the same transaction.

Password-reset form/request/confirmation endpoints are deliberately public and
protect POST requests with CSRF. Email delivery depends on the configured mail
backend; exposing the Nuxt screens alone does not establish delivery in a test
environment. Existing DRF and classic routes remain available.

## Connected app management

The new interface manages independent connections through Django Ninja. These
endpoints require an active owner's Django session; POST requests also require
CSRF protection. A connection token cannot create or manage other credentials.
All successful responses use `Cache-Control: no-store`.

| Method | Path                                       | Result                                                                                                |
| ------ | ------------------------------------------ | ----------------------------------------------------------------------------------------------------- |
| GET    | `/api/v2/connected-apps/`                  | Own connections: ID, name, creation, last use and revocation dates; no secrets.                       |
| POST   | `/api/v2/connected-apps/`                  | Create with `{"name":"My phone"}`; return `app`, `key`, `device` and `qr` once.                       |
| POST   | `/api/v2/connected-apps/{app_id}/rename/`  | Update own connection name with the same name payload.                                                |
| POST   | `/api/v2/connected-apps/{app_id}/replace/` | Invalidate its previous token and return new pairing data; revoked connections cannot be reactivated. |
| POST   | `/api/v2/connected-apps/{app_id}/revoke/`  | Revoke one connection; repeated revocation is idempotent.                                             |

Names are trimmed and must contain 1–100 characters. Missing or foreign IDs
return 404. Invalid names and replacing a revoked connection return 422.
Last use is recorded at most once every five minutes, at authentication time,
including authenticated requests subsequently refused by endpoint permissions.
Replacing a token resets last use. No new per-connection expiry or permission
scopes are introduced. Token authentication is not enabled globally on v2.

## Audit trail

`GET /api/v2/audit/` requires an active, unexpired administrator (`is_staff`)
Django web session. Connected-app sessions and tokens cannot read audit history.
There are no mutation endpoints. Responses use `Cache-Control: no-store`.

Optional query parameters: `page` (one-based, 25 entries per page), `actor`
(case-insensitive historical username match), `child_id`, `action`, `resource`
(model label, such as `core.note`), `object_id`, and inclusive `since`/`until`
calendar dates (`YYYY-MM-DD`) in the active time zone. Invalid action, page or
date ranges return 422; unauthenticated requests return 401 and unauthorized
sessions return 403.

The response contains `count`, `page`, `pages`, available `actions`/`resources`
(with translated labels), and `events`. Each event includes `occurred_at`, actor,
source, app identity when present, action, resource, record/child IDs and a list
of field changes. Each change has `field`, translated `label`, Django field
`type`, `before` and `after`; choice fields may additionally have translated
`before_label`/`after_label`. Historical stored values remain unchanged.

Actions: `created`, `updated`, `deleted`, `relations.changed`, `login`, `logout`,
`login.failed`, `app.connected`, `app.token_replaced`, `app.revoked`.
See [Audit Trail](user-guide/audit-trail.md) for capture and retention limits.

### Care event stream

`GET /api/v2/care-events/` uses the existing session cookie. The session response
advertises `care_events_supported: true`. This read-only SSE endpoint invalidates
child profiles, feedings, diaper changes and timers; clients reload existing REST
resources rather than using the event as a care record.

Frames use `event: change`, an opaque `id`, and `data: {"changed": true}`.
Reconnect with `Last-Event-ID`; an unchanged revision produces `event: ready`.
No event history is retained. A new client or different revision must reconcile
its data. Heartbeats are comments; `auth-expired` closes revoked/expired sessions.
The stream rechecks access every two seconds and closes after a 20-second lease.
Clients should reconnect with bounded backoff and stop on HTTP401/403.

Migration `core.0057` adds invalidation markers; existing records are unchanged.
ORM saves/deletes invalidate after commit across classic, v1 and v2 entry points.
Direct SQL/bulk updates bypass these signals. No names, notes, cookies or care
record values are included in the stream. Markers reflect only visible resources.

The release runtime uses two Gunicorn workers with four threads each. Admission
is limited to two streams per process (HTTP429 when full), leaving REST capacity.
Retain threaded workers and honor `X-Accel-Buffering: no` and `Cache-Control:
no-store, no-transform` through proxies. This bounded WSGI implementation is for
small installations; long-lived connections consume worker threads. It does not
make an Android process immune to suspension; mobile background recovery is
independent of SSE and can be delayed by Android.
