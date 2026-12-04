# Bath and Diaper Care

Record a bath from Activities or the quick-add menu. Select the child, confirm
when the bath happened, optionally add notes, and save. Baths do not use timers
or durations. The child's overview shows the latest bath across the full history,
even when the latest bath happened on another day. Adding an earlier bath does
not replace a more recent bath in that summary.

Diaper changes include **Used diaper rash cream?**, with direct Yes and No choices.
New forms initially select No. Historical entries without this information retain
an unknown value; upgrading does not turn them into No. Older clients that omit
the field do not erase a previously recorded answer when editing an entry.

On Android, Bath opens a native time-and-notes form with history. Drafts are scoped
to the server, account and child. If a save response is interrupted, check the
history before recording again. The app does not automatically retry that write.
When the server does not support cream tracking, a Yes selection is retained and
the app explains that the server needs the new feature instead of silently dropping
it. Existing care workflows continue to work with older servers.

## Tags in Android Today

The diaper card supports optional tags without opening a separate editor. Tap
one of the five frequent tags or use **Search tags** to find another matching
tag. Search ignores capitalization and accents. Select multiple tags and remove
them using their chips before saving. A failed save preserves your selection;
a successful save clears it for the next diaper change.

Frequency uses saved diaper changes across all children in the instance, with
ties ordered by name. Updating both the server and app enables this ranking.
Older servers still support selection and search but do not supply usage counts.

## Diaper stock and sizes

The new web interface also supports [diaper inventory](diaper-inventory.md),
current size and size history, automatic consumption/restoration and stock alerts
shared with Android. Only the child's current size contributes to the forecast.
