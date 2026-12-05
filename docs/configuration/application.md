# Application

## `DEBUG`

_Default:_ `False`

When in debug mode, Baby Buddy will print much more detailed error information
for exceptions. This setting should be _False_ in production deployments.

See also [Django's documentation on the DEBUG setting](https://docs.djangoproject.com/en/5.0/ref/settings/#debug).

## `SUB_PATH`

_Default:_ `None`

If Baby Buddy is hosted in a subdirectory of another server (e.g., `http://www.example.com/babybuddy`)
this must be set to the subdirectory path (e.g., `/babybuddy`) for correct handling of
application configuration.

Additional steps are required! See [Subdirectory configuration](../setup/subdirectory.md) for
details.

## `USE_24_HOUR_TIME_FORMAT`

_Default:_ `False`

Force 24-hour time display and input formats for locales that default to a
12-hour clock (the English locale family: English (US) and English (UK)).
Other supported locales already use 24-hour time formats natively, so this
setting has no effect on them.

## PDF background tasks and Valkey

The release image contains Nginx, Django, a Celery worker, a durable dispatcher,
and optional internal Valkey. Its runtime remains distroless. The existing
SQLite/PostgreSQL database and `/config` volume are preserved.

| Variable            | Default               | Behavior                                                                                                                                                                           |
| ------------------- | --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `CELERY_ENABLED`    | `true`                | `false` (or `0`) disables the worker, dispatcher and new PDF requests; existing downloads remain available.                                                                        |
| `VALKEY_URL`        | empty                 | Empty starts internal loopback Valkey. A URL selects an external instance and disables internal Valkey. Use a `redis://` or `rediss://` URL supported by Celery's Redis transport. |
| `CELERY_BROKER_URL` | resolved `VALKEY_URL` | Optional broker override. If neither URL is supplied, uses `redis://127.0.0.1:6379/0`. Setting only this override does not disable internal Valkey.                                |

`CELERY_ENABLED=false` does not disable Valkey: other application features may
use it. External connection failures never silently switch to internal Valkey.
Internal Valkey binds only to loopback, persists AOF under `/config/valkey`, and
uses no eviction. PDFs are stored under `/config/reports`, outside public media.
Back up these directories with the database. Report state is stored in the
application database; queued deliveries are retried and abandoned attempts are
reclaimed after 15 minutes. The worker runs one PDF at a time with a 10-minute
hard limit. No Celery result backend is required.

For local development, run `uv run celery -A babybuddy.celery:app worker
--concurrency=1` and `uv run manage.py process_pdf_reports` with a reachable
configured Valkey. The integrated service supervisor is specific to the release
container. CJK and Hebrew PDF rendering require the Noto fonts bundled in that image.
