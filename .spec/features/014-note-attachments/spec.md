# 014 — Note Attachments

Status: implemented locally; deployment pending. Created on 2026-11-30.

Allow multiple files and photos per note in the new interface. Preserve the
image field and existing files. Recognized photos display a preview; other files
offer a download. Add/remove attachments when saving the note.
Permissions follow the note: view for downloading, add/change for writing.
ALLOW_UPLOADS remains respected. Initial limit of 10 MB per file and 20 files
per submission, with a translated message. New attachments stay outside public media.
Do not change Nginx, the configured database or legacy API contracts.

## Cloudflare upload budget

Each note submission has an aggregate limit of 90,000,000 bytes, below the 100 MB
per-request limit on Cloudflare Free/Pro plans. The frontend checks files,
UTF-8 values and a per-part multipart allowance before transmission; the backend
revalidates the total of attachments and any legacy image submitted together.
The limits of 20 files and 10 MB per file remain. Exceeding the limit displays a
translated error and preserves the edit so the user can remove files and retry.
Do not split saving into partial writes. The actual zone configuration was not
inspected: Cloudflare allows a lower custom limit, as do other deployment proxies.
Source: https://developers.cloudflare.com/support/troubleshooting/http-status-codes/4xx-client-error/error-413/
