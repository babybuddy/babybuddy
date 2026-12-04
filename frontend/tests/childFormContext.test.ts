import { afterEach, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import DataForm from "../app/components/workspace/DataForm.vue";
import RecordEditor from "../app/components/workspace/RecordEditor.vue";
import type { FormField } from "../app/lib/workspace";
const wrappers: any[] = [];
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
  localStorage.clear();
});
const t = (s: string) => s;
function field(name: string, extra: Partial<FormField> = {}): FormField {
  return {
    name,
    label: name,
    type: "text",
    required: false,
    disabled: false,
    help: "",
    value: "",
    options: [],
    file_url: null,
    max_length: null,
    step: "any",
    ...extra,
  };
}
const child = () =>
  field("child", {
    type: "child-choice",
    required: true,
    value: "1",
    options: [
      { value: "1", label: "First child" },
      { value: "2", label: "Second child" },
    ],
  });
const form = (fields: FormField[], extra: Record<string, unknown> = {}) => {
  const w = mount(DataForm, { props: { fields, busy: false, t, ...extra } });
  wrappers.push(w);
  return w;
};
it.each([
  "baths",
  "changes",
  "feedings",
  "pumping",
  "sleep",
  "tummy-times",
  "notes",
  "incidents",
  "medication",
  "treatments",
  "events",
  "weight",
  "height",
  "temperature",
  "timers",
])("uses selected child without duplicating selector for %s", async (kind) => {
  const request = vi.fn().mockResolvedValue({
    fields: [child(), field("notes")],
    can_change: true,
    label: kind,
  });
  const w = mount(RecordEditor, {
    global: { stubs: { DiaperInventory: true } },
    props: {
      kind,
      id: "new",
      query: new URLSearchParams("child_id=1"),
      childId: "2",
      request,
      t,
      resources: [],
      language: "en",
    },
  });
  wrappers.push(w);
  await flushPromises();
  expect(w.find("#field-child").exists()).toBe(false);
  await w.get("#field-notes").setValue("Kept");
  await w.get("form").trigger("submit");
  await flushPromises();
  const sent = request.mock.calls.find((call) => call[1] instanceof FormData)!;
  expect(JSON.parse(sent[1].get("values"))).toMatchObject({
    child: "2",
    notes: "Kept",
  });
});
it("updates new child without resetting draft, blocks all-child required saves and displays server error", async () => {
  const w = form([child(), field("notes")], { childId: "1" });
  await w.get("#field-notes").setValue("Draft");
  await w.setProps({ childId: "2" });
  await w.get("form").trigger("submit");
  expect(w.emitted("submit")![0]![0]).toEqual({ child: "2", notes: "Draft" });
  await w.setProps({ childId: "" });
  expect(w.get("button[type=submit]").attributes("disabled")).toBeDefined();
  expect(w.text()).toContain("Select a child at the top");
  await w.get("form").trigger("submit");
  expect(w.emitted("submit")).toHaveLength(1);
  await w.setProps({ childId: "9", errors: { child: ["Not allowed"] } });
  expect(w.get("[role=alert]").text()).toBe("Not allowed");
  await w.setProps({ busy: true });
  await w.get("form").trigger("submit");
  expect(w.emitted("submit")).toHaveLength(1);
});
it("preserves existing association and supports optional, disabled and non-context forms", async () => {
  const w = form([child(), field("notes")], {
    childId: "2",
    preserveChild: true,
  });
  expect(w.text()).toContain("This record remains linked to First child.");
  await w.get("form").trigger("submit");
  expect(w.emitted("submit")![0]![0]).toMatchObject({ child: "1" });
  await w.setProps({ fields: [child(), field("notes", { value: "Updated" })] });
  await w.get("form").trigger("submit");
  expect(w.emitted("submit")![1]![0]).toMatchObject({
    child: "1",
    notes: "Updated",
  });
  await w.setProps({
    fields: [field("child", { value: "", required: false })],
  });
  expect(w.text()).toContain("This record is not assigned to a child.");
  await w.get("form").trigger("submit");
  await w.setProps({ preserveChild: false, childId: "" });
  expect(w.get("button[type=submit]").attributes("disabled")).toBeUndefined();
  await w.get("form").trigger("submit");
  await w.setProps({
    fields: [child(), field("notes")].map((f) =>
      f.name === "child" ? { ...f, disabled: true } : f,
    ),
  });
  await w.get("form").trigger("submit");
  expect(w.emitted("submit")!.at(-1)![0]).not.toHaveProperty("child");
  await w.setProps({ childId: undefined, fields: [child()] });
  expect(w.find("#field-child").exists()).toBe(true);
  const fallback = form([field("child", { value: "4", required: true })], {
    childId: "2",
    preserveChild: true,
  });
  expect(fallback.text()).toContain("linked to 4.");
});
it("hides child even when grouped or advanced, leaving other fields accessible", async () => {
  const w = form(
    [
      { ...child(), advanced: true, group: "Details" },
      field("wet", { type: "checkbox", group: "Contents" }),
      field("solid", { type: "checkbox", group: "Contents" }),
    ],
    { childId: "1" },
  );
  expect(w.find("#field-child").exists()).toBe(false);
  expect(w.find("details").exists()).toBe(false);
  expect(w.findAll("input[type=checkbox]")).toHaveLength(2);
});
it.each([
  ["7", ""],
  ["new", "timer_id=3"],
])(
  "syncs existing/timer child to header without reassigning %s",
  async (id, query) => {
    const request = vi.fn().mockResolvedValue({
      fields: [child(), field("notes")],
      can_change: true,
      label: "Bath",
    });
    const w = mount(RecordEditor, {
      global: { stubs: { DiaperInventory: true } },
      props: {
        kind: "baths",
        id,
        query: new URLSearchParams(query + "&edit=true"),
        childId: "2",
        request,
        t,
        resources: [],
        language: "en",
      },
    });
    wrappers.push(w);
    await flushPromises();
    expect(w.emitted("childContext")![0]).toEqual(["1"]);
    await w.get("form").trigger("submit");
    await flushPromises();
    const sent = request.mock.calls.find(
      (call) => call[1] instanceof FormData,
    )!;
    expect(JSON.parse(sent[1].get("values")).child).toBe("1");
  },
);
it("lets unassigned timer conversions use header child", async () => {
  const request = vi.fn().mockResolvedValue({
    fields: [{ ...child(), value: "" }],
    can_change: true,
    label: "Feeding",
  });
  const w = mount(RecordEditor, {
    global: { stubs: { DiaperInventory: true } },
    props: {
      kind: "feedings",
      id: "new",
      query: new URLSearchParams("timer_id=3"),
      childId: "2",
      request,
      t,
      resources: [],
      language: "en",
    },
  });
  wrappers.push(w);
  await flushPromises();
  expect(w.emitted("childContext")).toBeUndefined();
  await w.get("form").trigger("submit");
  await flushPromises();
  expect(JSON.parse(request.mock.calls.at(-1)![1].get("values")).child).toBe(
    "2",
  );
});
