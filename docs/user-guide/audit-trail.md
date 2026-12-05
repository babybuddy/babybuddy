# Audit Trail

Administrators can open **Audit trail** in the new interface's account navigation.
The list records data changes and access events after the audit migration is
installed. It does not reconstruct earlier history.

Use the user, action, resource, record ID and date filters to narrow the list.
Dates use the active time zone. **Only the selected child** limits results to the
child selected in the header; leave it unchecked to include account events.
**View changes** shows previous and new values. Results are newest first, with
25 events per page.

## Recorded information

Events contain the time, actor's historical ID/name, source, target record,
child ID when applicable, and changed fields. Requests made with a connected
app credential or paired session also identify that connection. A background
operation without an explicit user context is identified as system activity.
Deleting a user, child or original record does not delete existing audit events.

Captured events include creation, modification, deletion, supported relationship
changes, successful login/logout, password-login failures, and the connected-app
lifecycle (creation, renaming, token replacement and revocation).

Care records, children, users/groups, preferences, tags, treatments, countdowns
and custom activities use an explicit field registry in `audit/registry.py`.
File metadata may appear; attachment contents are not copied. Passwords, token
hashes, raw credentials, cookies and authentication bodies are never copied.
Opaque application/configuration values record only that they changed.
Periodic connection last-use updates are not audit events.

## Access and limits

Only active administrators with an unexpired web session may read the audit API.
Ordinary users, legacy tokens and paired app sessions cannot read it. There is no
application endpoint to edit or delete audit events and no automatic retention
purge in this release. This is not a tamper-proof archive against a database
administrator, and it does not restore previous record versions.

The audit table is created by the normal additive Django migration. Existing
SQLite/PostgreSQL database configuration is retained. Back up this table with the
rest of the database.

## Integration contract for maintainers

Model signals capture normal ORM saves/deletes; relationship signals capture
supported many-to-many operations. Mutating HTTP requests and explicitly
transactional services persist data and audit entries in the same transaction.
An audit write failure propagates rather than silently losing an event.

Use `audit.recording.audited_update(queryset, **values)` for conditional bulk
updates: it preserves their predicates/F expressions and records persisted
before/after values. Use `audit.context.audit_context(user=..., source=...)` to
attribute background/import operations, and wrap isolated writes in
`transaction.atomic()` when data/audit atomicity is required outside HTTP.

Direct SQL, arbitrary `QuerySet.update`, `bulk_create`/`bulk_update`, and raw
fixture loading are not automatically captured. Audited bulk adapters are already
used by countdown/custom-activity services and measurement conversion. Import
restoration of maintenance timestamps, derived percentile tables, session/cache
infrastructure and notification delivery metadata are outside the field registry.
New models/fields and write paths must explicitly extend this contract and tests.
