import { ApiError, type Translate } from "./workspace";

// Decimal bytes leave room below Cloudflare Free/Pro's 100 MB request limit.
export const MAX_NOTE_FILE_BYTES = 10_000_000;
export const MAX_NOTE_UPLOAD_BYTES = 90_000_000;
export function validateNoteUpload(body: FormData, t: Translate) {
  let size = 0;
  for (const [name, value] of body.entries()) {
    if (
      typeof value !== "string" &&
      (!value.size || value.size > MAX_NOTE_FILE_BYTES)
    ) {
      throw new ApiError(413, {
        attachments: [
          t("Each file must be nonempty and no larger than 10 MB."),
        ],
      });
    }
    // Reserve multipart headers/boundaries as well as UTF-8 field values.
    size += 1024 + new TextEncoder().encode(name).length;
    size +=
      typeof value === "string"
        ? new TextEncoder().encode(value).length
        : value.size;
  }
  if (size > MAX_NOTE_UPLOAD_BYTES) {
    throw new ApiError(413, {
      attachments: [
        t("The total upload exceeds 90 MB. Send fewer files at a time."),
      ],
    });
  }
}
