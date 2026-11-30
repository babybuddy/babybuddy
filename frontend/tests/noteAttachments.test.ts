import { afterEach, describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import NoteAttachments from "../app/components/workspace/NoteAttachments.vue";
import RecordEditor from "../app/components/workspace/RecordEditor.vue";
import {
  validateNoteUpload,
  MAX_NOTE_FILE_BYTES,
} from "../app/lib/noteUploads";
import DataForm from "../app/components/workspace/DataForm.vue";
const t = (s: string) => s;
const pdf = new File(["document"], "report.pdf", { type: "application/pdf" });
const photo = new File(["photo"], "photo.png", { type: "image/png" });
const existing = [
  {
    id: 1,
    name: "Stored photo",
    size: 2048,
    is_image: true,
    url: "/api/v2/notes/1/attachments/1/",
  },
  {
    id: 2,
    name: "Stored file",
    size: 1,
    is_image: false,
    url: "/api/v2/notes/1/attachments/2/",
  },
];
afterEach(() => vi.restoreAllMocks());
describe("note attachments", () => {
  it("checks file sizes and the aggregate multipart upload budget", () => {
    const body = new FormData();
    const file = new File(["fixture"], "file.pdf");
    Object.defineProperty(file, "size", { value: MAX_NOTE_FILE_BYTES });
    body.append("image", file);
    body.append("values", "é");
    expect(() => validateNoteUpload(body, t)).not.toThrow();
    for (let i = 0; i < 8; i++) body.append("attachments", file);
    expect(() => validateNoteUpload(body, t)).toThrow();
    for (const size of [0, MAX_NOTE_FILE_BYTES + 1]) {
      const invalid = new File(["fixture"], "invalid.pdf");
      Object.defineProperty(invalid, "size", { value: size });
      const invalidBody = new FormData();
      invalidBody.append("attachments", invalid);
      expect(() => validateNoteUpload(invalidBody, t)).toThrow();
    }
  });
  it("blocks oversized notes before network submission and retains pending files", async () => {
    const request = vi.fn().mockResolvedValue({
      id: 1,
      kind: "notes",
      label: "Note",
      fields: [],
      can_change: true,
      attachments: [],
    });
    const wrapper = mount(RecordEditor, {
      props: {
        kind: "notes",
        id: "1",
        query: new URLSearchParams("edit=true"),
        request,
        t,
        resources: [],
        language: "en",
      },
    });
    await flushPromises();
    const file = new File(["fixture"], "large.pdf");
    Object.defineProperty(file, "size", { value: MAX_NOTE_FILE_BYTES });
    wrapper
      .getComponent(NoteAttachments)
      .vm.$emit("update:files", Array(9).fill(file));
    wrapper
      .getComponent(DataForm)
      .vm.$emit("submit", { note: "Saved text" }, {});
    await flushPromises();
    expect(request).toHaveBeenCalledTimes(1);
    expect(wrapper.text()).toContain("The total upload exceeds 90 MB");
    expect(wrapper.getComponent(NoteAttachments).props("files")).toEqual(
      Array(9).fill(file),
    );
    wrapper.unmount();
  });
  it("selects multiple files, previews photos and releases object URLs", async () => {
    const create = vi
      .spyOn(URL, "createObjectURL")
      .mockReturnValue("blob:preview");
    const revoke = vi
      .spyOn(URL, "revokeObjectURL")
      .mockImplementation(() => {});
    const wrapper = mount(NoteAttachments, {
      props: {
        attachments: existing,
        files: [],
        removed: [],
        editing: true,
        uploadsEnabled: true,
        language: "en",
        t,
        errors: ["Upload failed"],
      },
    });
    expect(wrapper.get("img").attributes("src")).toContain("?preview=true");
    const input = wrapper.get("input");
    Object.defineProperty(input.element, "files", {
      value: [pdf, photo],
      configurable: true,
    });
    await input.trigger("change");
    expect(wrapper.emitted("update:files")?.at(-1)).toEqual([[pdf, photo]]);
    await wrapper.setProps({
      files: [
        pdf,
        photo,
        new File(["svg"], "vector.svg", { type: "image/svg+xml" }),
      ],
    });
    expect(create).toHaveBeenCalledOnce();
    expect(wrapper.text()).toContain("Pending save");
    await wrapper
      .get('[aria-label="Remove attachment: photo.png"]')
      .trigger("click");
    expect(wrapper.emitted("update:files")?.at(-1)?.[0]).toHaveLength(2);
    await wrapper
      .get('[aria-label="Remove attachment: Stored file"]')
      .trigger("click");
    expect(wrapper.emitted("update:removed")?.at(-1)).toEqual([[2]]);
    await wrapper.setProps({ removed: [2], files: [] });
    expect(wrapper.text()).not.toContain("Stored file");
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Undo removals")!
      .trigger("click");
    expect(wrapper.emitted("update:removed")?.at(-1)).toEqual([[]]);
    Object.defineProperty(input.element, "files", { value: null });
    await input.trigger("change");
    expect(wrapper.emitted("update:files")?.at(-1)).toEqual([[]]);
    expect(revoke).toHaveBeenCalledWith("blob:preview");
    await wrapper.setProps({ editing: false, uploadsEnabled: false });
    expect(wrapper.find("input").exists()).toBe(false);
    wrapper.unmount();
  });
  it("submits attachments and removal IDs with the note and clears pending edits", async () => {
    const entry = {
      id: 1,
      kind: "notes",
      label: "Note",
      fields: [],
      can_change: true,
      can_delete: true,
      can_convert: false,
      active: false,
      start_at: null,
      attachments: existing,
      uploads_enabled: true,
    };
    const request = vi.fn().mockResolvedValue(entry);
    const wrapper = mount(RecordEditor, {
      props: {
        kind: "notes",
        id: "1",
        query: new URLSearchParams("edit=true"),
        request,
        t,
        resources: [],
        language: "en",
      },
    });
    await flushPromises();
    wrapper.getComponent(NoteAttachments).vm.$emit("update:files", [pdf]);
    wrapper.getComponent(NoteAttachments).vm.$emit("update:removed", [2]);
    request.mockResolvedValueOnce({ id: 1 });
    wrapper.getComponent(DataForm).vm.$emit("submit", { note: "Changed" }, {});
    await flushPromises();
    const body = request.mock.calls.find(
      (call) => call[1] instanceof FormData,
    )![1] as FormData;
    expect(body.getAll("attachments")).toEqual([pdf]);
    expect(body.getAll("remove_attachments")).toEqual(["2"]);
    expect(wrapper.getComponent(NoteAttachments).props("editing")).toBe(false);
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Edit")!
      .trigger("click");
    wrapper.getComponent(NoteAttachments).vm.$emit("update:files", [pdf]);
    wrapper.getComponent(DataForm).vm.$emit("cancel");
    await flushPromises();
    expect(wrapper.getComponent(NoteAttachments).props("files")).toEqual([]);
    wrapper.unmount();
  });
});
