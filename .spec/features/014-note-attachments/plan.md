# Note Attachments — Plan

The core.NoteAttachment model has a Note FK, a private file, original name,
size and verified MIME type. Files live in a directory alongside MEDIA_ROOT, persisted
through /config in the image. Authenticated Ninja download with nosniff; only
recognized images may be displayed inline. Note CRUD receives multipart files and
removal IDs, validating ownership before saving. File cleanup after
commit through a signal; on upload failures, remove partially created files.

A reusable Vue component receives existing attachments, pending files and removed
IDs, keeping changes until Save. Integration into RecordEditor for notes.
Unit tests isolate ORM/storage; integration covers persistence/permissions/download;
frontend tests cover selection, removal, preview, submission and validation.

The aggregate budget is validated by `noteUploads.ts` before submitting FormData,
without reading/copying file contents into memory; it uses File.size, UTF-8 field
values and a multipart header allowance. Domain validation includes attachments and
replacement of the legacy image. No Nginx or Cloudflare contract is changed.

The individual limit was adjusted at the user's request to 10,000,000 bytes
(10 decimal MB), including replacement of the legacy image. The editor blocks
empty or oversized files before calling the API; the backend repeats validation.
