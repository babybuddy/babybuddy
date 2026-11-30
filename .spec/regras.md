# Existing Rules and Limitations

This is an initial survey, not an exhaustive catalog. Before changing a rule,
check its validation points and the tests for the affected workflow.

## Dates and duration

In [core/models.py](../core/models.py), the `validate_date` and `validate_time`
helpers reject future values when called by models. `validate_duration`
prevents an end before the start and applies a default 24-hour limit,
comparing in UTC. `validate_unique_period` checks intersections against the
supplied set of records.

For example, `Sleep.clean()` checks the start and end, duration and overlap
with other sleep records for the same child. Other models call different
combinations of validations. Do not assume that all records apply the same
rules, or that a direct `save()` automatically runs `clean()`.

## Timers

`Timer` stores the responsible user, start time and an optional child.
`can_be_consumed_by()` allows consuming one's own timer or a timer for which
the user has `core.delete_timer`. Conversion into an activity deletes the timer.
Restarting updates its start time.

Sources: [model](../core/models.py) and [caregiver guide](../docs/user-guide/managing-users.md).

## Access

- Existing DRF API permissions map reading, creation, editing and deletion to
  Django model permissions. Also check endpoint-specific rules.
- The Ninja API at `/api/v2/` uses Django sessions by default; new features must
  define authorization explicitly. The liveness endpoint is public.
- The caregiver group has permissions restricted by record type, but not by
  child. Additional permissions may come from other groups or the user.
- Activity records do not provide general per-user authorship; a timer's
  relationship to its user is not an audit trail for all activities.
- Accounts may have an access expiration date. The guide describes blocking
  web and API access after expiration.
- According to the guide, saving the user form with neither of the two
  restricted profiles selected produces a standard account with `superuser`.
  Removing the caregiver profile is not the procedure for revoking access;
  deactivating the account is.

Sources: [API permissions](../api/permissions.py),
[user guide](../docs/user-guide/managing-users.md),
[forms](../babybuddy/forms.py) and [middleware](../babybuddy/middleware.py).

## Webhooks

Events identify the type of change and object ID; the consumer queries the API
for details. Delivery uses HMAC-SHA256 signatures and permits retries.
The consumer must handle duplicates; exactly-once delivery is not guaranteed.

Signals do not cover operations such as `QuerySet.update()`. An improvement
that introduces bulk writes must assess their effect on notifications.

Sources: [signals](../webhooks/signals.py) and [documentation](../docs/configuration/webhooks.md).

## Criteria to consider for each improvement

Record effects on existing data, permissions, interface, API, time zone,
translations and integrations where applicable. For schema changes, explain
the migration and how records will be preserved or transformed. For each changed
contract, indicate compatibility and expected validation.

These are review points for upcoming specifications, not test results or
additional guarantees about the current implementation.
