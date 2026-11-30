import { afterEach, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import MilestoneEditor from "../app/components/workspace/MilestoneEditor.vue";
import DataForm from "../app/components/workspace/DataForm.vue";
import { ApiError, type FormField } from "../app/lib/workspace";
const t = (s: string) => s;
const fields: FormField[] = [
  "name",
  "description",
  "minimum_months",
  "maximum_months",
  "source_name",
  "source_url",
].map((name) => ({
  name,
  label: name,
  type: name.includes("months") ? "number" : "text",
  required: ["name", "minimum_months", "maximum_months"].includes(name),
  disabled: false,
  help: "",
  value: "",
  options: [],
  file_url: null,
  max_length: null,
  step: "0.1",
}));
const wrappers: ReturnType<typeof mount>[] = [];
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
  location.hash = "";
});
function setup(request = vi.fn().mockResolvedValue({ fields }), extra = {}) {
  const w = mount(MilestoneEditor, {
    props: {
      request,
      t,
      language: "en",
      childId: "1",
      timeZone: "UTC",
      serverNow: "2026-11-30T12:00:00Z",
      ...extra,
    },
  });
  wrappers.push(w);
  return { w, request };
}
it("loads the shared form and creates a reusable milestone, then returns to the page", async () => {
  const { w, request } = setup();
  await flushPromises();
  expect(request).toHaveBeenCalledWith("milestones/definitions/form");
  expect(w.text()).toContain("available for all children");
  await w.get("#field-name").setValue("First puzzle");
  await w.get("#field-minimum_months").setValue("12");
  await w.get("#field-maximum_months").setValue("18");
  await w.get("form").trigger("submit");
  await flushPromises();
  expect(request).toHaveBeenCalledWith(
    "milestones/definitions",
    expect.objectContaining({
      name: "First puzzle",
      seen_before: false,
      child_id: 1,
      achieved_on: null,
    }),
  );
  expect(location.hash).toBe("#/milestones");
});
it("supports seen-before with a date, backend validation and selected-child context", async () => {
  const { w, request } = setup(vi.fn().mockResolvedValue({ fields }), {
    childId: "",
  });
  await flushPromises();
  await w.get('input[type="checkbox"]').setValue(true);
  expect(w.text()).toContain("Select a child");
  request.mockRejectedValueOnce(
    new ApiError(422, {
      achieved_on: ["Choose a date"],
      child_id: ["Choose a child"],
    }),
  );
  w.getComponent(DataForm).vm.$emit(
    "submit",
    { name: "First puzzle", minimum_months: "12", maximum_months: "18" },
    {},
  );
  await flushPromises();
  expect(w.get("#earlier-observation-error").text()).toContain("Choose a date");
  expect(w.get("#earlier-observation-error").text()).toContain(
    "Choose a child",
  );
  await w.setProps({ childId: "2" });
  await w.get('input[type="date"]').setValue("2026-10-01");
  w.getComponent(DataForm).vm.$emit(
    "submit",
    { name: "First puzzle", minimum_months: "12", maximum_months: "18" },
    {},
  );
  await flushPromises();
  expect(request).toHaveBeenLastCalledWith(
    "milestones/definitions",
    expect.objectContaining({
      seen_before: true,
      child_id: 2,
      achieved_on: "2026-10-01",
    }),
  );
});
it("retries load errors, preserves field errors and supports cancel", async () => {
  const request = vi
    .fn()
    .mockRejectedValueOnce(Error("offline"))
    .mockResolvedValue({ fields });
  const { w } = setup(request);
  await flushPromises();
  expect(w.text()).toContain("Unable to load");
  await w.get("button").trigger("click");
  await flushPromises();
  request.mockRejectedValueOnce(
    new ApiError(422, { maximum_months: ["End before start"] }),
  );
  w.getComponent(DataForm).vm.$emit("submit", { name: "Puzzle" }, {});
  await flushPromises();
  expect(w.text()).toContain("End before start");
  w.getComponent(DataForm).vm.$emit("cancel");
  expect(location.hash).toBe("#/milestones");
  await w.setProps({ language: "pt-BR" });
  await flushPromises();
  expect(request).toHaveBeenLastCalledWith("milestones/definitions/form");
});
