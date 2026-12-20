import { describe, it, expect, vi, afterEach, beforeEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { reactive } from "vue";
import Answers from "../app/components/custom-activities/ActivityAnswers.vue";
import FieldsEditor from "../app/components/custom-activities/ActivityFieldsEditor.vue";
import CatalogEditor from "../app/components/custom-activities/ActivityCatalogEditor.vue";
import RecordCard from "../app/components/custom-activities/ActivityRecordCard.vue";
import Workspace from "../app/components/workspace/CustomActivitiesWorkspace.vue";
import {
  definitionInput,
  emptyGuidance,
  filterDefinitions,
  pendingPayload,
  elapsedSeconds,
  type Catalog,
  type Definition,
  type Realization,
  type ActivityField,
} from "../app/lib/customActivities";
const t = (key: string) => key;
const permission = { view: true, add: true, change: true, delete: true };
const category = {
  id: 1,
  name: "Movement",
  description: "Move",
  icon: "movement",
  archived: false,
  version: 1,
};
const area = { ...category, id: 2, name: "Motor", icon: "development-areas" };
const fields: ActivityField[] = [
  { id: "text", label: "Text", kind: "text", required: true, options: [] },
  {
    id: "long",
    label: "Long",
    kind: "multiline",
    required: false,
    options: [],
  },
  {
    id: "number",
    label: "Number",
    kind: "number",
    required: false,
    options: [],
  },
  {
    id: "boolean",
    label: "Boolean",
    kind: "boolean",
    required: true,
    options: [],
  },
  {
    id: "choice",
    label: "Choice",
    kind: "choice",
    required: false,
    options: [{ id: "a", label: "Option A" }],
  },
];
const definition: Definition = {
  id: 3,
  version: 1,
  revision_id: 4,
  name: "Ball play",
  category_id: 1,
  category_name: "Movement",
  category_archived: false,
  archived: false,
  areas: [{ id: 2, name: "Motor" }],
  fields: [],
  guidance: {
    ...emptyGuidance(),
    description: "Play together",
    materials: "Ball",
    instructions: "Roll",
    precautions: "Together",
    minimum_age: 2,
    maximum_age: 20,
    suggested_minutes: 5,
  },
};
const catalog: Catalog = {
  categories: [category],
  areas: [area],
  definitions: [definition],
  permissions: {
    categories: permission,
    areas: permission,
    definitions: permission,
    entries: permission,
  },
};
const row: Realization = {
  child_name: "Demo Child",
  id: 5,
  definition_id: 3,
  revision_id: 4,
  child_id: 1,
  name: "Ball play",
  category_id: 1,
  category_name: "Movement",
  started_at: "2026-11-30T12:00:00Z",
  ended_at: null,
  duration_seconds: null,
  version: 1,
  notes: "",
  answers: {},
  fields: [],
  areas: [],
};
const records = {
  items: [row],
  page: 1,
  total: 1,
  page_size: 30,
  server_now: "2026-11-30T12:20:00Z",
};
const active: any[] = [];
function mounted(component: any, props: any) {
  const wrapper = mount(component, { props });
  active.push(wrapper);
  return wrapper;
}
function button(w: any, name: string) {
  const b = w.findAll("button").find((x: any) => x.text() === name);
  if (!b) throw new Error("Missing " + name);
  return b;
}
beforeEach(() => {
  const data = new Map<string, string>();
  vi.stubGlobal("sessionStorage", {
    getItem: (key: string) => data.get(key) ?? null,
    setItem: (key: string, value: string) => {
      data.set(key, value);
    },
    removeItem: (key: string) => {
      data.delete(key);
    },
    clear: () => data.clear(),
  });
});
afterEach(() => {
  active.forEach((w) => w.unmount());
  active.length = 0;
  sessionStorage.clear();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("custom activity presentation", () => {
  it("creates isolated drafts, filters catalog and preserves retry identity", () => {
    const input = definitionInput(reactive(definition));
    input.guidance.description = "Changed";
    expect(definition.guidance.description).toBe("Play together");
    expect(definitionInput().name).toBe("");
    expect(
      filterDefinitions([definition], "BALL", "1", "2", false),
    ).toHaveLength(1);
    expect(filterDefinitions([definition], "missing", "", "", false)).toEqual(
      [],
    );
    expect(filterDefinitions([definition], "", "9", "", false)).toEqual([]);
    expect(filterDefinitions([definition], "", "", "9", false)).toEqual([]);
    expect(
      filterDefinitions([{ ...definition, archived: true }], "", "", "", false),
    ).toEqual([]);
    expect(
      filterDefinitions(
        [{ ...definition, category_archived: true }],
        "",
        "",
        "",
        true,
      ),
    ).toHaveLength(1);
    const create = vi.fn(() => ({ id: 1 }));
    expect(pendingPayload(sessionStorage, "retry", create)).toEqual({ id: 1 });
    expect(pendingPayload(sessionStorage, "retry", create)).toEqual({ id: 1 });
    expect(create).toHaveBeenCalledOnce();
    expect(elapsedSeconds(row, Date.parse(records.server_now))).toBe(1200);
    expect(elapsedSeconds({ ...row, ended_at: records.server_now }, 0)).toBe(
      1200,
    );
    expect(elapsedSeconds(row, 0)).toBe(0);
  });
  it("renders typed answers and distinguishes false from absence", async () => {
    const w = mounted(Answers, { fields, modelValue: { boolean: false }, t });
    await w.get('input[aria-label="Text"]').setValue("Toy");
    await w.get("textarea").setValue("Details");
    await w.get("input[type=number]").setValue("0");
    await w.get("input[value=true]").setValue();
    await w.get("input[value=false]").setValue();
    await w.get("input[value=a]").setValue();
    await button(w, "Clear").trigger("click");
    expect(
      w.emitted("update:modelValue").some((e: any) => e[0].boolean === false),
    ).toBe(true);
    expect(w.emitted("update:modelValue").at(-1)[0].choice).toBeNull();
    await w.setProps({ disabled: true });
    expect(w.get("fieldset").attributes()).toHaveProperty("disabled");
  });
  it("edits field definitions with stable identities", async () => {
    const w = mounted(FieldsEditor, { modelValue: [], t });
    await button(w, "Add field").trigger("click");
    const added = w.emitted("update:modelValue")[0][0];
    expect(added[0].id).toMatch(/^field_/);
    await w.setProps({ modelValue: added });
    await w.get("input:not([type=checkbox])").setValue("Where");
    await w.get("select").setValue("choice");
    await w.setProps({ modelValue: [{ ...added[0], kind: "choice" }] });
    await button(w, "Add option").trigger("click");
    const withOptions = w.emitted("update:modelValue").at(-1)[0];
    await w.setProps({ modelValue: withOptions });
    await w.findAll("input:not([type=checkbox])")[1].setValue("Park");
    await w.get("input[type=checkbox]").setValue(true);
    await button(w, "Remove field").trigger("click");
    expect(w.emitted("update:modelValue").at(-1)[0]).toEqual([]);
  });
  it("edits categories and areas including icon and archive state", async () => {
    for (const kind of ["categories", "areas"]) {
      const w = mounted(CatalogEditor, {
        kind,
        row: category,
        catalog,
        t,
        busy: false,
      });
      await w.get('input[maxlength="120"]').setValue("New name");
      await w.get("textarea").setValue("Details");
      await w.get("input[value=music]").setValue();
      await w.get("input[type=checkbox]").setValue(true);
      await w.get("form").trigger("submit");
      expect(w.emitted("save")[0][0]).toMatchObject({
        name: "New name",
        icon: "music",
        archived: true,
      });
      await button(w, "Cancel").trigger("click");
      expect(w.emitted("cancel")).toHaveLength(1);
    }
  });
  it("creates activity with direct category and area choices, guidance and preview", async () => {
    const w = mounted(CatalogEditor, {
      kind: "definitions",
      catalog,
      t,
      busy: false,
    });
    await w.get('input[maxlength="120"]').setValue("New activity");
    await w.get("input[name=activity-category]").setValue();
    await w.findAll("input[type=checkbox]")[0].setValue(true);
    await w.findAll("textarea")[0].setValue("Description");
    for (const input of w.findAll("input[type=number]")) {
      await input.setValue("5");
      await input.setValue("");
    }
    await button(w, "Preview form").trigger("click");
    expect(w.findComponent(Answers).exists()).toBe(true);
    await button(w, "Preview form").trigger("click");
    await w.get("form").trigger("submit");
    expect(w.emitted("save")[0][0]).toMatchObject({
      name: "New activity",
      category_id: 1,
      area_ids: [2],
    });
    await w
      .findComponent(FieldsEditor)
      .vm.$emit("update:modelValue", [{ ...fields[4], options: [] }]);
    await flushPromises();
    await w.get("form").trigger("submit");
    expect(w.emitted("save")).toHaveLength(1);
  });
  it("edits archived references and supports empty category list", async () => {
    const w = mounted(CatalogEditor, {
      kind: "definitions",
      row: definition,
      catalog: {
        ...catalog,
        categories: [{ ...category, archived: true }],
        areas: [{ ...area, archived: true }],
      },
      t,
      busy: false,
    });
    expect(w.text()).toContain("Motor");
    await w.get("form").trigger("submit");
    expect(w.emitted("save")[0][0].version).toBe(1);
    const empty = mounted(CatalogEditor, {
      kind: "definitions",
      catalog: { ...catalog, categories: [], areas: [] },
      t,
      busy: false,
    });
    expect(empty.text()).toContain("Create an activity category first.");
  });
});

describe("custom activity records", () => {
  function card(item = row, request = vi.fn().mockResolvedValue({})) {
    return mounted(RecordCard, {
      item,
      serverNow: records.server_now,
      request,
      t,
      language: "en",
      timeZone: "UTC",
      canChange: true,
      storageKey: "unit",
    });
  }
  it("adds a named task without question controls and removes it", async () => {
    const w = mounted(FieldsEditor, { modelValue: [], t });
    await button(w, "Add task").trigger("click");
    const added = w.emitted("update:modelValue")[0][0];
    expect(added[0]).toMatchObject({ kind: "task", required: false });
    await w.setProps({ modelValue: added });
    expect(w.find("select").exists()).toBe(false);
    await w.get("input").setValue("Stretch");
    expect(w.emitted("update:modelValue").at(-1)[0][0].label).toBe("Stretch");
    await button(w, "Remove task").trigger("click");
    expect(w.emitted("update:modelValue").at(-1)[0]).toEqual([]);
  });
  it("checks tasks while running, restores the draft and keeps new entries independent", async () => {
    const request = vi.fn().mockResolvedValue({});
    const item = {
      ...row,
      fields: ["First", "Second"].map((id) => ({
        id,
        label: id,
        kind: "task" as const,
        required: false,
        options: [],
      })),
    };
    const w = card(item, request);
    expect(w.text()).toContain("0 / 2");
    await w.get("input").setValue(true);
    expect(w.text()).toContain("1 / 2");
    expect(w.find("form").exists()).toBe(false);
    await w.get("input").setValue(false);
    expect(w.text()).toContain("0 / 2");
    await w.get("input").setValue(true);
    const restored = card(item, request);
    expect(restored.text()).toContain("1 / 2");
    expect(card({ ...item, id: 6 }).text()).toContain("0 / 2");
    await button(restored, "Finish activity").trigger("click");
    expect(restored.findAll("input[type=checkbox]")).toHaveLength(2);
    await restored.get("form").trigger("submit");
    await flushPromises();
    expect(request).toHaveBeenCalledWith(
      "custom-activities/entries/5/finish",
      expect.objectContaining({ answers: { First: true } }),
    );
    expect(sessionStorage.getItem("unit:finish:5")).toBeNull();
    const history = card({
      ...item,
      ended_at: records.server_now,
      answers: { First: true, Second: false },
    });
    expect(history.findAll("dd").map((d: any) => d.text())).toEqual([
      "Completed",
      "Not completed",
    ]);
    expect(history.find("input").exists()).toBe(false);
    sessionStorage.setItem("unit:finish:5", "invalid");
    expect(card(item).text()).toContain("Unable to restore");
  });
  it("finishes with fixed timestamp, persists fields and clears draft on success", async () => {
    const request = vi.fn().mockResolvedValue({});
    const w = card(row, request);
    expect(w.text()).toContain("00:20:00");
    await button(w, "Finish activity").trigger("click");
    await w.get("textarea").setValue("Played");
    await w
      .findComponent(Answers)
      .vm.$emit("update:modelValue", { boolean: false });
    await flushPromises();
    expect(JSON.parse(sessionStorage.getItem("unit:finish:5")!).notes).toBe(
      "Played",
    );
    await w.get("form").trigger("submit");
    await flushPromises();
    expect(request).toHaveBeenCalledWith(
      "custom-activities/entries/5/finish",
      expect.objectContaining({
        notes: "Played",
        answers: { boolean: false },
        ended_at: new Date(records.server_now).toISOString(),
      }),
    );
    expect(w.emitted("changed")).toHaveLength(1);
    expect(sessionStorage.getItem("unit:finish:5")).toBeNull();
  });
  it("keeps failed draft, allows cancellation and resumes fixed pending finish", async () => {
    sessionStorage.setItem(
      "unit:finish:5",
      JSON.stringify({
        notes: "Restored",
        answers: {},
        ended_at: new Date(records.server_now).toISOString(),
      }),
    );
    const request = vi.fn().mockRejectedValue(new Error("offline"));
    const w = card(row, request);
    await button(w, "Finish activity").trigger("click");
    expect(w.get("textarea").element.value).toBe("Restored");
    await w.get("form").trigger("submit");
    await flushPromises();
    expect(w.text()).toContain("Unable to save. Please try again.");
    await button(w, "Cancel").trigger("click");
    expect(w.find("form").exists()).toBe(false);
  });
  it("renders historical fields and localized values without edit controls", () => {
    const w = card({
      ...row,
      ended_at: records.server_now,
      notes: "Done",
      fields,
      answers: {
        text: "Toy",
        long: "Details",
        number: "1.5",
        boolean: false,
        choice: "a",
      },
    });
    expect(w.text()).toContain("Option A");
    expect(w.text()).toContain("No");
    expect(w.text()).toContain("Completed");
    expect(w.find("form").exists()).toBe(false);
  });
  it("reports storage failures and malformed drafts", async () => {
    sessionStorage.setItem("unit:finish:5", "{bad");
    const w = card();
    await button(w, "Finish activity").trigger("click");
    expect(w.text()).toContain("Unable to restore the activity draft.");
    sessionStorage.clear();
    await button(w, "Finish activity").trigger("click");
    vi.spyOn(sessionStorage, "setItem").mockImplementation(() => {
      throw new Error("full");
    });
    await w.get("textarea").setValue("x");
    expect(w.text()).toContain("Unable to save the activity draft.");
  });
});

describe("activity workspace", () => {
  it("keeps the selected child and retries the schedule without recreating the activity", async () => {
    const { w, request } = setup();
    await flushPromises();
    await button(w, "New activity").trigger("click");
    const form = w.get("form.activity-panel");
    const toggle = form.get(".activity-weekly input");
    await toggle.setValue(true);
    expect(
      form.get("button[type=submit]").attributes("disabled"),
    ).toBeDefined();
    const inputs = form.findAll(".activity-weekly input");
    for (const i of [5, 1]) await inputs[i]!.setValue(true);
    request
      .mockResolvedValueOnce({ id: 42, version: 1 } as never)
      .mockRejectedValueOnce(new Error("offline"));
    await form.trigger("submit");
    await flushPromises();
    await form.trigger("submit");
    await flushPromises();
    expect(
      request.mock.calls.filter(
        ([url]) => url === "custom-activities/definitions",
      ),
    ).toHaveLength(1);
    expect(request).toHaveBeenCalledWith("custom-activities/schedules", {
      definition_id: 42,
      child_id: 1,
      weekdays: [0, 4],
      at: "08:00",
      zone: "UTC",
      version: 0,
      paused: false,
    });
  });
  it("keeps tasks available without selecting a child", async () => {
    const { w } = setup();
    await flushPromises();
    await w.setProps({ childId: "" });
    await flushPromises();
    await button(w, "New activity").trigger("click");
    expect(w.find(".activity-weekly").exists()).toBe(false);
    expect(w.text()).toContain("Add task");
  });
  function setup(customCatalog = catalog) {
    const request = vi.fn((path: string) =>
      Promise.resolve(
        path.startsWith("custom-activities/entries?") ? records : customCatalog,
      ),
    );
    const w = mounted(Workspace, {
      request,
      t,
      childId: "1",
      language: "en",
      timeZone: "UTC",
      username: "test",
      refreshKey: 0,
    });
    return { w, request };
  }
  it("loads, filters, displays details and creates/edit catalogs", async () => {
    const { w, request } = setup();
    await flushPromises();
    expect(w.text()).toContain("Ball play");
    await button(w, "View activity").trigger("click");
    expect(w.text()).toContain("Roll");
    await button(w, "Close").trigger("click");
    await w.get("input[type=search]").setValue("none");
    expect(w.text()).toContain("No activities found.");
    await w.get("input[type=search]").setValue("");
    await w.findAll("select")[0].setValue("1");
    await w.findAll("select")[1].setValue("2");
    await w.get("input[type=checkbox]").setValue(true);
    await button(w, "New activity").trigger("click");
    await w.findComponent(CatalogEditor).vm.$emit("save", { name: "New" });
    await flushPromises();
    expect(request).toHaveBeenCalledWith("custom-activities/definitions", {
      name: "New",
    });
    await button(w, "Edit").trigger("click");
    await w.findComponent(CatalogEditor).vm.$emit("save", { name: "Edited" });
    await flushPromises();
    expect(request).toHaveBeenCalledWith("custom-activities/definitions/3", {
      name: "Edited",
    });
    for (const tab of ["Activity categories", "Development areas"]) {
      await button(w, tab).trigger("click");
      await flushPromises();
      await button(w, "Create").trigger("click");
      await w.findComponent(CatalogEditor).vm.$emit("cancel");
      await flushPromises();
      await button(w, "Edit").trigger("click");
      await w
        .findComponent(CatalogEditor)
        .vm.$emit("save", { name: "Changed" });
      await flushPromises();
    }
  });
  it("starts one realization and switches to running/history views", async () => {
    const { w, request } = setup();
    await flushPromises();
    await button(w, "Start activity").trigger("click");
    await flushPromises();
    expect(
      request.mock.calls.some(
        ([path, payload]: any) =>
          path === "custom-activities/start" && payload.revision_id === 4,
      ),
    ).toBe(true);
    expect(w.findComponent(RecordCard).exists()).toBe(true);
    await w.findComponent(RecordCard).vm.$emit("changed");
    await flushPromises();
    await button(w, "History").trigger("click");
    await flushPromises();
    expect(
      request.mock.calls.some(([path]: any) =>
        path.includes("status=completed"),
      ),
    ).toBe(true);
    await w.setProps({ childId: "" });
    await flushPromises();
    await button(w, "Activity catalog").trigger("click");
    await flushPromises();
    expect(w.text()).toContain("Select a child");
    expect(button(w, "Start activity").attributes()).toHaveProperty("disabled");
  });
  it("handles failure, retry, empty data and missing permissions", async () => {
    const { w, request } = setup();
    await flushPromises();
    request.mockRejectedValueOnce(new Error("offline"));
    await button(w, "Refresh").trigger("click");
    await flushPromises();
    expect(w.find("[role=alert]").exists()).toBe(true);
    await button(w, "Retry").trigger("click");
    await flushPromises();
    expect(w.find("[role=alert]").exists()).toBe(false);
    const empty = setup({
      ...catalog,
      categories: [],
      areas: [],
      definitions: [],
      permissions: {
        ...catalog.permissions,
        entries: { ...permission, view: false },
      },
    });
    await flushPromises();
    await button(empty.w, "Activity categories").trigger("click");
    await flushPromises();
    expect(empty.w.text()).toContain("No records yet.");
    await button(empty.w, "History").trigger("click");
    await flushPromises();
    expect(empty.w.text()).toContain("Permission denied.");
  });
  it("ignores stale loads and refreshes without losing current screen", async () => {
    let resolve: (value: unknown) => void = () => {};
    const first = new Promise((r) => (resolve = r));
    const request = vi
      .fn()
      .mockReturnValueOnce(first)
      .mockResolvedValue(catalog);
    const w = mounted(Workspace, {
      request,
      t,
      childId: "",
      language: "en",
      timeZone: "UTC",
      username: "test",
    });
    await w.setProps({ childId: "2" });
    request.mockImplementation((path: string) =>
      Promise.resolve(path.includes("entries?") ? records : catalog),
    );
    await flushPromises();
    resolve(catalog);
    await flushPromises();
    expect(w.text()).toContain("Ball play");
  });
});

it("previews real fields, archives definition and preserves current answers", async () => {
  const w = mounted(CatalogEditor, {
    kind: "definitions",
    row: { ...definition, fields },
    catalog,
    t,
    busy: false,
  });
  await button(w, "Preview form").trigger("click");
  await w
    .findComponent(Answers)
    .get('input[aria-label="Text"]')
    .setValue("Preview only");
  await w.findAll("input[type=checkbox]").at(-1).setValue(true);
  await w.get("form").trigger("submit");
  expect(w.emitted("save")[0][0].archived).toBe(true);
});
it("paginates history and reports save failure without losing form", async () => {
  const request = vi.fn((path: string) =>
    Promise.resolve(
      path.includes("entries?") ? { ...records, total: 65 } : catalog,
    ),
  );
  const w = mounted(Workspace, {
    request,
    t,
    childId: "1",
    language: "en",
    timeZone: "UTC",
    username: "unit",
  });
  await flushPromises();
  await button(w, "History").trigger("click");
  await flushPromises();
  await button(w, "Next").trigger("click");
  await flushPromises();
  expect(request.mock.calls.at(-1)![0]).toContain("page=2");
  await button(w, "Previous").trigger("click");
  await flushPromises();
  expect(request.mock.calls.at(-1)![0]).toContain("page=1");
  await button(w, "Activity catalog").trigger("click");
  await flushPromises();
  await button(w, "New activity").trigger("click");
  request.mockRejectedValueOnce(new Error("offline"));
  await w.findComponent(CatalogEditor).vm.$emit("save", { name: "Example" });
  await flushPromises();
  expect(w.text()).toContain("Unable to save. Please try again.");
  expect(w.findComponent(CatalogEditor).exists()).toBe(true);
});
it("refreshes live data on an interval and stops after unmount", async () => {
  vi.useFakeTimers();
  try {
    const request = vi.fn((path: string) =>
      Promise.resolve(path.includes("entries?") ? records : catalog),
    );
    const w = mounted(Workspace, {
      request,
      t,
      childId: "1",
      language: "en",
      timeZone: "UTC",
      username: "unit",
    });
    await flushPromises();
    const before = request.mock.calls.length;
    await vi.advanceTimersByTimeAsync(15000);
    await flushPromises();
    expect(request.mock.calls.length).toBeGreaterThan(before);
    w.unmount();
    const count = request.mock.calls.length;
    await vi.advanceTimersByTimeAsync(15000);
    expect(request.mock.calls.length).toBe(count);
  } finally {
    vi.useRealTimers();
  }
});

it("exposes the authorized navigation and opens the custom workspace", async () => {
  const { default: Sidebar } =
    await import("../app/components/workspace/WorkspaceSidebar.vue");
  const { default: Shell } =
    await import("../app/components/workspace/WorkspaceShell.vue");
  const workspace = {
    resources: [],
    groups: [
      { id: "overview", label: "Overview" },
      { id: "history", label: "History" },
    ],
    can_administer: false,
    can_custom_activities: true,
  };
  const sidebar = mounted(Sidebar, {
    workspace,
    active: "custom-activities",
    username: "test",
    sandbox: true,
    open: false,
    busy: false,
    t,
  });
  expect(
    sidebar
      .findAll(".care-sidebar > nav a")
      .map((link) => link.attributes("href")),
  ).toEqual(["#/overview", "#/custom-activities", "#/history"]);
  expect(
    sidebar.get('a[href="#/custom-activities"]').attributes("aria-current"),
  ).toBe("page");
  await sidebar.get('a[href="#/custom-activities"]').trigger("click");
  expect(sidebar.emitted("close")).toHaveLength(1);
  await sidebar.setProps({
    workspace: { ...workspace, can_custom_activities: false },
  });
  expect(sidebar.find('a[href="#/custom-activities"]').exists()).toBe(false);
  const shell = mount(Shell, {
    props: {
      session: {
        username: "test",
        language: "en",
        time_zone: "UTC",
        messages: {},
        csrf_token: "",
        sandbox: true,
      },
      data: { children: [{ id: 1, name: "Demo" }] } as any,
      request: vi.fn().mockResolvedValue(workspace),
      t,
      busy: false,
      route: { parts: ["custom-activities"], query: new URLSearchParams() },
    },
    global: { stubs: { CustomActivitiesWorkspace: true, ChildSelector: true } },
  });
  active.push(shell);
  await flushPromises();
  expect(shell.findComponent(Workspace).props("childId")).toBe("1");
  expect(shell.text()).toContain("Custom activities");
});

it("keeps retry identity after a network failure and clears a rejected start", async () => {
  const { ApiError } = await import("../app/lib/workspace");
  let mode = "offline";
  const request = vi.fn((path: string) => {
    if (path === "custom-activities/start")
      return Promise.reject(
        mode === "offline" ? new Error("offline") : new ApiError(409),
      );
    return Promise.resolve(path.includes("entries?") ? records : catalog);
  });
  const w = mounted(Workspace, {
    request,
    t,
    childId: "1",
    language: "en",
    timeZone: "UTC",
    username: "retry",
  });
  await flushPromises();
  await button(w, "Start activity").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("Unable to save. Please try again.");
  const key = `custom-activities:${location.origin}:retry:1:start:3`;
  const stored = sessionStorage.getItem(key);
  expect(stored).not.toBeNull();
  await button(w, "Start activity").trigger("click");
  await flushPromises();
  expect(sessionStorage.getItem(key)).toBe(stored);
  mode = "conflict";
  await button(w, "Start activity").trigger("click");
  await flushPromises();
  expect(sessionStorage.getItem(key)).toBeNull();
});
it("edits time and pauses using the original weekly rule", async () => {
  const rule = {
    definition_id: 3,
    weekdays: [2],
    at: "08:00",
    version: 2,
    zone: "UTC",
    planned_at: "2026-12-23T08:00:00Z",
    today: false,
  };
  const w = mounted(CatalogEditor, {
    kind: "definitions",
    row: definition,
    catalog,
    t,
    busy: false,
    schedule: { language: "en", zone: "UTC", rule },
  });
  await w.get("input[type=time]").setValue("09:30");
  await w.get("form").trigger("submit");
  expect(w.emitted("save")[0][1]).toMatchObject({
    at: "09:30",
    paused: false,
    version: 2,
  });
  await w.get(".activity-weekly input").setValue(false);
  await w.get("form").trigger("submit");
  expect(w.emitted("save")[1][1]).toMatchObject({
    at: "08:00",
    paused: true,
    version: 2,
    weekdays: [2],
  });
});
