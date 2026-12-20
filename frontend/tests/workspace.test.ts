import { config } from "@vue/test-utils";
config.global.stubs.CountdownWorkspace = true;
import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { defineComponent, ref } from "vue";
import FormField from "../app/components/workspace/FormField.vue";
import DataForm from "../app/components/workspace/DataForm.vue";
import AsyncState from "../app/components/workspace/AsyncState.vue";
import Pagination from "../app/components/workspace/Pagination.vue";
import ConfirmDialog from "../app/components/workspace/ConfirmDialog.vue";
import RecordList from "../app/components/workspace/RecordList.vue";
import RecordEditor from "../app/components/workspace/RecordEditor.vue";
import AccountPanel from "../app/components/workspace/AccountPanel.vue";
import CredentialPanel from "../app/components/workspace/CredentialPanel.vue";
import PasswordReset from "../app/components/workspace/PasswordReset.vue";
import WorkspaceSidebar from "../app/components/workspace/WorkspaceSidebar.vue";
import WorkspaceShell from "../app/components/workspace/WorkspaceShell.vue";
import CareOverview from "../app/components/workspace/CareOverview.vue";
import LoginPanel from "../app/components/workspace/LoginPanel.vue";
import { useResource } from "../app/composables/useResource";
import { useWorkspaceRoute } from "../app/composables/useWorkspaceRoute";
import { useMutation } from "../app/composables/useMutation";
import {
  ApiError,
  entryPath,
  fieldDisplay,
  localDate,
  interpolate,
  type FormField as Field,
} from "../app/lib/workspace";
vi.mock("../app/components/charts/ActivityCharts.vue", () => ({
  default: {
    props: ["childId", "day"],
    emits: ["change"],
    template:
      "<button data-chart-day @click=\"$emit('change','2026-11-28')\">Charts</button>",
  },
}));
const t = (key: string) => key;
const field = (type = "text", name = "name", extra = {}): Field => ({
  name,
  type,
  label: name,
  required: false,
  disabled: false,
  help: "Help",
  value: "initial",
  options: [],
  file_url: null,
  max_length: null,
  step: "any",
  ...extra,
});
const resource = (kind = "weight", group = "measurements") => ({
  kind,
  group,
  label: kind,
  can_add: true,
  can_view: true,
  can_change: true,
  can_delete: true,
});
const resources = [
  resource(),
  resource("sleep", "activities"),
  resource("feedings", "activities"),
  resource("timers", "timers"),
  resource("medication", "medication"),
  resource("children", "children"),
  resource("users", "administration"),
  resource("tags", "tags"),
];
const workspace = {
  resources,
  can_administer: true,
  groups: [
    "overview",
    "measurements",
    "activities",
    "timers",
    "medication",
    "history",
    "children",
  ].map((id) => ({ id, label: id })),
};
const entry = (extra = {}) => ({
  id: 1,
  kind: "weight",
  label: "Baby · 4kg",
  fields: [
    field("number", "weight", { value: "4" }),
    field("file", "picture", { file_url: "/media/test.png" }),
    field("password", "password"),
  ],
  can_change: true,
  can_delete: true,
  can_convert: false,
  active: false,
  start_at: null,
  ...extra,
});
const session = {
  username: "local",
  language: "en",
  time_zone: "UTC",
  sandbox: true,
  csrf_token: "csrf",
  messages: {},
};
const dashboard = {
  children: [
    {
      id: 1,
      name: "Baby",
      birth_date: "2026-01-01",
      slug: "baby",
      picture: "/baby.png",
    },
  ],
  records: [
    {
      id: "weight:1",
      kind: "weight",
      label: "Weight",
      child_id: 1,
      at: "2026-11-29T12:00:00Z",
      notes: "Note",
      duration_seconds: 0,
      tags: [],
      details: [],
      edit_path: "/classic/",
    },
  ],
  categories: [],
  total: 1,
  truncated: false,
  server_now: "2026-11-29T12:00:00Z",
};
const findButton = (wrapper: any, label: string) =>
  wrapper.findAll("button").find((node: any) => node.text() === label)!;
const wrappers: any[] = [];
function render(component: any, options: any = {}) {
  const wrapper = mount(component, options);
  wrappers.push(wrapper);
  return wrapper;
}
beforeEach(() => {
  location.hash = "";
});
afterEach(() => {
  wrappers.splice(0).forEach((wrapper) => wrapper.unmount());
  vi.useRealTimers();
  vi.restoreAllMocks();
});

describe("workspace form components", () => {
  it("renders every field type, attachment, help, disabled and validation states", async () => {
    const wrapper = render(FormField, {
      props: { field: field(), modelValue: "value", t },
    });
    await wrapper.get("input").setValue("changed");
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual(["changed"]);
    await wrapper.setProps({ field: field("checkbox"), modelValue: false });
    await wrapper.get("input").setValue(true);
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual([true]);
    await wrapper.setProps({
      field: field("select", "choice", {
        options: [
          { value: "a", label: "A" },
          { value: "b", label: "B" },
        ],
      }),
      modelValue: "a",
      errors: ["Invalid"],
    });
    await wrapper.get("select").setValue("b");
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual(["b"]);
    expect(wrapper.get('[role="alert"]').text()).toBe("Invalid");
    await wrapper.setProps({ field: field("textarea"), modelValue: null });
    await wrapper.get("textarea").setValue("notes");
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual(["notes"]);
    await wrapper.setProps({
      field: field("file", "file", { file_url: "/photo.png", required: true }),
      modelValue: "",
    });
    const file = new File(["content"], "photo.png", { type: "image/png" });
    Object.defineProperty(wrapper.get("input").element, "files", {
      value: [file],
      configurable: true,
    });
    await wrapper.get("input").trigger("change");
    expect(wrapper.emitted("file")?.at(-1)).toEqual([file]);
    Object.defineProperty(wrapper.get("input").element, "files", {
      value: null,
    });
    await wrapper.get("input").trigger("change");
    expect(wrapper.emitted("file")?.at(-1)).toEqual([null]);
    await wrapper.setProps({
      field: field("tags", "tags", {
        required: true,
        disabled: true,
        help: "",
      }),
    });
    expect(wrapper.get("input").attributes("type")).toBe("text");
    await wrapper.setProps({ field: field("password") });
    expect(wrapper.get("input").attributes("autocomplete")).toBe(
      "new-password",
    );
  });
  it("submits editable values and files, resets on new fields, handles removal and cancellation", async () => {
    const fields = [
      field(),
      field("text", "locked", { disabled: true }),
      field("file", "image", { file_url: "/file.png" }),
    ];
    const wrapper = render(DataForm, {
      props: { fields, busy: false, t, errors: { __all__: ["Error"] } },
    });
    expect(wrapper.text()).toContain("Error");
    await wrapper.get("#field-name").setValue("edited");
    const attachment = wrapper.findAllComponents(FormField)[2]!;
    const file = new File(["photo"], "photo.png");
    attachment.vm.$emit("file", file);
    await flushPromises();
    await wrapper.get(".file-clear input").setValue(true);
    await wrapper.get("form").trigger("submit");
    expect(wrapper.emitted("submit")?.[0]).toEqual([
      { name: "edited", "image-clear": true },
      { image: file },
    ]);
    attachment.vm.$emit("file", null);
    await flushPromises();
    await wrapper.get("form").trigger("submit");
    expect(wrapper.emitted("submit")?.at(-1)?.[1]).toEqual({});
    await findButton(wrapper, "Cancel").trigger("click");
    expect(wrapper.emitted("cancel")).toBeTruthy();
    await wrapper.setProps({ fields: [field("text", "new")], busy: true });
    expect(wrapper.text()).toContain("Saving");
    await wrapper.setProps({ busy: false, submitLabel: "Confirm" });
    expect(wrapper.text()).toContain("Confirm");
  });
  it("renders async retry, pagination and deletion confirmation with keyboard focus", async () => {
    const state = render(AsyncState, {
      props: { busy: true, error: false, t },
      slots: { default: "Ready" },
    });
    expect(state.text()).toBe("Loading");
    await state.setProps({ busy: false, error: true });
    await state.get("button").trigger("click");
    expect(state.emitted("retry")).toBeTruthy();
    await state.setProps({ error: false });
    expect(state.text()).toBe("Ready");
    const pages = render(Pagination, {
      props: { page: 2, count: 60, pageSize: 25, t },
    });
    await findButton(pages, "Previous").trigger("click");
    await findButton(pages, "Next").trigger("click");
    expect(pages.emitted("change")).toEqual([[1], [3]]);
    const dialog = render(ConfirmDialog, {
      attachTo: document.body,
      props: {
        label: "Record",
        busy: false,
        t,
        error: "Mismatch",
        requireName: true,
      },
    });
    await dialog.get("input").setValue("Record");
    await dialog.get('[role="dialog"]').trigger("keydown", { key: "Tab" });
    await dialog
      .get('[role="dialog"]')
      .trigger("keydown", { key: "Tab", shiftKey: true });
    await findButton(dialog, "Delete").trigger("click");
    expect(dialog.emitted("confirm")).toEqual([["Record"]]);
    await findButton(dialog, "Cancel").trigger("click");
    await dialog.get('[role="dialog"]').trigger("keydown", { key: "Escape" });
    expect(dialog.emitted("cancel")).toHaveLength(2);
  });
});

describe("workspace requests and routing", () => {
  it("preserves opted-in data on refresh and failure but clears it on identity changes", async () => {
    let state: any;
    const key = ref("first");
    let resolve!: (value: string) => void;
    const loader = vi.fn().mockResolvedValue("loaded");
    render(
      defineComponent({
        setup() {
          state = useResource(() => key.value, loader, true);
          return () => null;
        },
      }),
    );
    await flushPromises();
    loader.mockImplementationOnce(
      () =>
        new Promise((done) => {
          resolve = done;
        }),
    );
    const refresh = state.reload();
    expect(state.data.value).toBe("loaded");
    expect(state.busy.value).toBe(true);
    resolve("updated");
    await refresh;
    loader.mockRejectedValueOnce(new Error("offline"));
    await state.reload();
    expect(state.data.value).toBe("updated");
    expect(state.error.value).toBe(true);
    loader.mockImplementationOnce(
      () =>
        new Promise((done) => {
          resolve = done;
        }),
    );
    key.value = "second";
    await flushPromises();
    expect(state.data.value).toBeNull();
    resolve("second");
    await flushPromises();
  });

  it("ignores stale requests and unmounted completions and exposes retry failures", async () => {
    let state: any;
    const key = ref("a");
    let resolve!: (value: string) => void;
    const loader = vi
      .fn()
      .mockImplementationOnce(() => new Promise((done) => (resolve = done)))
      .mockResolvedValueOnce("new");
    const wrapper = render(
      defineComponent({
        setup() {
          state = useResource(() => key.value, loader);
          return () => null;
        },
      }),
    );
    key.value = "b";
    await flushPromises();
    resolve("old");
    await flushPromises();
    expect(state.data.value).toBe("new");
    loader.mockRejectedValueOnce(new Error("network"));
    await state.reload();
    expect(state.error.value).toBe(true);
    loader.mockImplementationOnce(
      () => new Promise((done) => (resolve = done)),
    );
    const pending = state.reload();
    wrapper.unmount();
    resolve("late");
    await pending;
    expect(state.data.value).toBeNull();
  });
  it("tracks hash changes and preserves query, reports save failures and prevents double submission", async () => {
    let route: any, mutation: any;
    render(
      defineComponent({
        setup() {
          route = useWorkspaceRoute();
          mutation = useMutation(t);
          return () => null;
        },
      }),
    );
    expect(route.value.parts).toEqual(["overview"]);
    location.hash = "#/entries/sleep/new?timer_id=2";
    window.dispatchEvent(new Event("hashchange"));
    expect(route.value.query.get("timer_id")).toBe("2");
    let resolve!: () => void;
    const action = vi
      .fn()
      .mockImplementation(() => new Promise<void>((done) => (resolve = done)));
    const pending = mutation.run(action);
    await mutation.run(action);
    expect(action).toHaveBeenCalledTimes(1);
    resolve();
    await pending;
    expect(mutation.saved.value).toBe(true);
    await mutation.run(async () => {
      throw new ApiError(422, { name: ["Invalid"] });
    });
    expect(mutation.errors.value.name).toEqual(["Invalid"]);
    await mutation.run(async () => {
      throw new ApiError(403);
    });
    expect(mutation.errors.value.__all__).toEqual(["Permission denied."]);
    await mutation.run(async () => {
      throw new Error("offline");
    });
    expect(mutation.errors.value.__all__).toEqual([
      "Unable to save. Please try again.",
    ]);
  });
  it("formats values, paths and localized dates without links to the old interface", () => {
    expect(entryPath("sleep")).toBe("#/entries/sleep/new");
    expect(entryPath("sleep", 1, "child_id=2")).toContain("?child_id=2");
    expect(fieldDisplay(field("checkbox"), true, t)).toBe("Yes");
    expect(fieldDisplay(field("checkbox"), false, t)).toBe("No");
    expect(
      fieldDisplay(
        field("select", "a", { options: [{ value: "1", label: "One" }] }),
        1,
        t,
      ),
    ).toBe("One");
    expect(fieldDisplay(field(), null, t)).toBe("");
    expect(localDate("", "en", "UTC")).toBe("");
    expect(localDate("2026-11-29", "en", "America/Sao_Paulo")).toContain("29");
    expect(
      localDate("2026-11-29T12:00:00Z", "pt-BR", "America/Sao_Paulo"),
    ).toContain("09:00");
    expect(interpolate("{a} {b}", { a: 1 })).toBe("1 {b}");
  });
});

describe("record workflows", () => {
  it("searches, paginates, filters child and links record details internally", async () => {
    const request = vi.fn().mockResolvedValue({
      count: 30,
      page_size: 25,
      rows: [
        {
          id: 1,
          kind: "weight",
          name: "Entry",
          summary: "Note",
          child: "Baby",
          at: "2026-11-29",
          active: true,
        },
      ],
    });
    const wrapper = render(RecordList, {
      props: {
        resource: resource(),
        childId: "1",
        request,
        t,
        language: "en",
        timeZone: "UTC",
        resources,
      },
    });
    await flushPromises();
    expect(wrapper.get('a[href="#/entries/weight/1"]').exists()).toBe(true);
    await findButton(wrapper, "Next").trigger("click");
    await flushPromises();
    expect(request.mock.calls.at(-1)?.[0]).toContain("page=2");
    await findButton(wrapper, "Previous").trigger("click");
    await wrapper.get("input").setValue("find");
    await flushPromises();
    expect(request.mock.calls.at(-1)?.[0]).toContain("search=find");
    request.mockResolvedValue({
      count: 1,
      page_size: 25,
      records: [dashboard.records[0]],
    });
    await wrapper.setProps({
      history: true,
      resource: resource("feedings", "activities"),
      childId: "",
    });
    await flushPromises();
    await wrapper.get("select").setValue("weight");
    await flushPromises();
    expect(request.mock.calls.at(-1)?.[0]).toContain("kind=weight");
    request.mockResolvedValue({
      count: 1,
      page_size: 25,
      records: [
        {
          ...dashboard.records[0],
          notes: "",
          details: [{ label: "Amount", value: "4" }],
        },
      ],
    });
    await wrapper.get("input").setValue("new");
    await flushPromises();
    expect(wrapper.get(".record-facts dt").text()).toBe("Amount");
    expect(wrapper.get(".record-facts dd").text()).toBe("4");
    request.mockResolvedValue({ count: 0, page_size: 25, rows: [] });
    await wrapper.get("input").setValue("empty");
    await flushPromises();
    expect(wrapper.text()).toContain("No records found");
  });
  it("creates multipart records, displays errors and preserves timer and bottle parameters", async () => {
    const request = vi.fn().mockResolvedValue(entry({ id: null }));
    const wrapper = render(RecordEditor, {
      props: {
        kind: "sleep",
        id: "new",
        query: new URLSearchParams("timer_id=3&bottle=true"),
        request,
        t,
        resources,
        language: "en",
      },
    });
    await flushPromises();
    request.mockRejectedValueOnce(new ApiError(422, { weight: ["Invalid"] }));
    const form = wrapper.getComponent(DataForm);
    form.vm.$emit("submit", { weight: 4 }, {});
    await flushPromises();
    expect(wrapper.text()).toContain("Invalid");
    const file = new File(["x"], "photo.png");
    request.mockResolvedValueOnce({ id: 9 });
    form.vm.$emit("submit", { weight: 4 }, { picture: file });
    await flushPromises();
    const payload = request.mock.calls.at(-1)?.[1] as FormData;
    expect(payload.get("timer_id")).toBe("3");
    expect(payload.get("bottle")).toBe("true");
    expect(payload.get("picture")).toBe(file);
    expect(location.hash).toBe("#/entries/sleep/9");
    expect(wrapper.emitted("changed")).toBeTruthy();
  });
  it("edits, cancels and deletes records with confirmation", async () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-11-29T12:00:00Z"));
    const request = vi.fn().mockResolvedValue(
      entry({
        kind: "timers",
        active: true,
        can_convert: true,
        start_at: "2026-11-29T11:50:00Z",
      }),
    );
    const wrapper = render(RecordEditor, {
      props: {
        kind: "weight",
        id: "1",
        query: new URLSearchParams(),
        request,
        t,
        resources,
        language: "en",
      },
    });
    await flushPromises();

    await findButton(wrapper, "Edit").trigger("click");
    await wrapper.getComponent(DataForm).vm.$emit("cancel");
    await flushPromises();
    expect(wrapper.findComponent(DataForm).exists()).toBe(false);
    await findButton(wrapper, "Edit").trigger("click");
    wrapper.getComponent(DataForm).vm.$emit("submit", { weight: 5 }, {});
    await flushPromises();
    expect(wrapper.emitted("changed")).toBeTruthy();
    await findButton(wrapper, "Delete").trigger("click");
    wrapper.getComponent(ConfirmDialog).vm.$emit("cancel");
    await flushPromises();
    expect(wrapper.findComponent(ConfirmDialog).exists()).toBe(false);
    await findButton(wrapper, "Delete").trigger("click");
    wrapper.getComponent(ConfirmDialog).vm.$emit("confirm", "Baby · 4kg");
    await flushPromises();
    expect(request).toHaveBeenCalledWith(
      "workspace/resources/weight/1/delete",
      { confirmation: "Baby · 4kg" },
    );
    expect(location.hash).toBe("#/resources/weight");
  });
  it("supports readonly detail, user unlock and cancellation of new medication", async () => {
    const request = vi.fn().mockResolvedValue(
      entry({
        fields: [
          field("file", "image"),
          field("text", "name", { value: "Value" }),
        ],
        can_change: false,
        can_delete: false,
      }),
    );
    const wrapper = render(RecordEditor, {
      props: {
        kind: "users",
        id: "1",
        query: new URLSearchParams(),
        request,
        t,
        resources,
        language: "en",
      },
    });
    await flushPromises();
    expect(wrapper.text()).not.toContain("Edit");
    request.mockResolvedValue(entry());
    await wrapper.setProps({ id: "2" });
    await flushPromises();
    await findButton(wrapper, "Unlock user").trigger("click");
    await flushPromises();
    expect(request).toHaveBeenCalledWith("workspace/users/2/unlock", {});
    await wrapper.setProps({ id: "new", kind: "medication" });
    await flushPromises();
    await findButton(wrapper, "Edit").trigger("click");
    wrapper.getComponent(DataForm).vm.$emit("cancel");
    await flushPromises();
    expect(location.hash).toBe("#/medication/history");
    await findButton(wrapper, "Back").trigger("click");
  });
});

describe("account and authentication workflows", () => {
  it("saves account preferences and shows failures without optimistic success", async () => {
    const request = vi.fn().mockResolvedValue({ fields: [field()] });
    const wrapper = render(AccountPanel, {
      props: { section: "profile", request, t },
    });
    await flushPromises();
    wrapper.getComponent(DataForm).vm.$emit("submit", { name: "Updated" }, {});
    await flushPromises();
    expect(wrapper.text()).toContain("Changes saved.");
    expect(wrapper.emitted("changed")).toBeTruthy();
    wrapper.getComponent(DataForm).vm.$emit("cancel");
    expect(location.hash).toBe("#/overview");
  });

  it("requests reset email and confirms a new password with explicit outcomes", async () => {
    const request = vi.fn().mockResolvedValue({ fields: [field()] });
    const wrapper = render(PasswordReset, { props: { request, t } });
    await flushPromises();
    wrapper.getComponent(DataForm).vm.$emit("cancel");
    expect(location.hash).toBe("#/overview");
    wrapper
      .getComponent(DataForm)
      .vm.$emit("submit", { email: "user@example.test" });
    await flushPromises();
    expect(wrapper.text()).toContain("If an account matches");
    const confirm = render(PasswordReset, {
      props: { uid: "MQ", token: "token", request, t },
    });
    await flushPromises();
    confirm.getComponent(DataForm).vm.$emit("submit", { new_password1: "new" });
    await flushPromises();
    expect(request).toHaveBeenCalledWith("workspace/password-reset/confirm", {
      values: { new_password1: "new" },
      uid: "MQ",
      token: "token",
    });
    expect(confirm.text()).toContain("Your password has been changed.");
  });
  it("submits login and clears the password after a failed attempt", async () => {
    const signIn = vi.fn().mockResolvedValue(undefined);
    const wrapper = render(LoginPanel, {
      props: {
        busy: false,
        error: "Error",
        ready: false,
        sandbox: true,
        t,
        signIn,
      },
    });
    await findButton(wrapper, "Retry").trigger("click");
    expect(wrapper.emitted("retry")).toBeTruthy();
    expect(wrapper.find("a[download]").exists()).toBe(false);
    await wrapper.setProps({ ready: true, androidVersion: "3.7.13" });
    const apk = wrapper.get("a[download]");
    expect(apk.attributes("href")).toBe(
      "/api/v2/app-releases/latest/download/",
    );
    expect(apk.text()).toContain("Download for Android");
    expect(apk.text()).toContain("3.7.13");
    expect(wrapper.find("form a[download]").exists()).toBe(false);
    await wrapper.setProps({ androidVersion: null });
    expect(wrapper.find("a[download]").exists()).toBe(false);
    await wrapper.get('[name="username"]').setValue("user");
    await wrapper.get('[name="password"]').setValue("secret");
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(signIn).toHaveBeenCalledWith("user", "secret");
    expect(wrapper.get('[name="password"]').element.value).toBe("");
    await wrapper.setProps({ busy: true });
    expect(wrapper.text()).toContain("Loading");
  });
});

describe("workspace navigation and overview", () => {
  it("keeps the approved sidebar order and administration separate", async () => {
    const wrapper = render(WorkspaceSidebar, {
      props: {
        workspace,
        active: "activities",
        username: "local",
        sandbox: true,
        open: true,
        busy: false,
        t,
      },
    });
    expect(
      wrapper
        .findAll("[data-nav]")
        .map((node: any) => node.attributes("data-nav")),
    ).toEqual([
      "overview",
      "measurements",
      "activities",
      "timers",
      "medication",
      "history",
      "children",
    ]);
    await wrapper.get('button[aria-label="Close"]').trigger("click");
    await wrapper.get('[data-nav="children"]').trigger("click");
    await wrapper.get(".brand").trigger("click");
    await wrapper.get('a[href="#/account/profile"]').trigger("click");
    await wrapper.get('a[href="#/account/site"]').trigger("click");
    await wrapper.get('a[href="#/resources/users"]').trigger("click");
    await wrapper.get('button[aria-label="Sign out"]').trigger("click");
    expect(wrapper.emitted("signOut")).toBeTruthy();
    await wrapper.get('a[href="#/resources/tags"]').trigger("click");
    expect(wrapper.emitted("close")).toBeTruthy();
    await wrapper.setProps({
      workspace: { ...workspace, resources: [], can_administer: false },
      open: false,
    });
    expect(wrapper.find('a[href="#/resources/users"]').exists()).toBe(false);
  });
  it("renders real selected-child records and charts, including empty and truncated periods", async () => {
    const data = {
      ...dashboard,
      records: [
        ...dashboard.records,
        ...["feedings", "sleep", "changes"].map((kind) => ({
          ...dashboard.records[0]!,
          id: kind + ":2",
          kind,
        })),
      ],
    };
    const wrapper = render(CareOverview, {
      props: { data, childId: "1", language: "en", timeZone: "UTC", t },
    });
    expect(wrapper.text()).toContain("Daily overview");
    expect(wrapper.find(".selected-child-summary").exists()).toBe(false);
    await wrapper.get("[data-chart-day]").trigger("click");
    await wrapper.get('input[type="date"]').setValue("2026-11-29");
    await wrapper.setProps({
      childId: "",
      timeZone: "America/Sao_Paulo",
      data: { ...data, truncated: true },
    });
    expect(wrapper.text()).toContain("View complete history");
    await wrapper.setProps({ data: { ...data, children: [], records: [] } });
    expect(wrapper.text()).toContain("No children yet");
    expect(wrapper.text()).toContain("No records found");
  });
  it("routes resources, account, details and history through reusable panels", async () => {
    const request = vi
      .fn()
      .mockImplementation(async (path: string) =>
        path.startsWith("calendar")
          ? { server_now: dashboard.server_now, days: [] }
          : path.startsWith("upcoming")
            ? { events: [], doses: [] }
            : path === "workspace"
              ? workspace
              : path.includes("/forms/") || /resources\/\w+\/\d+/.test(path)
                ? entry()
                : path.includes("/account/")
                  ? { fields: [] }
                  : { count: 0, page_size: 25, rows: [] },
      );
    const route = (...parts: string[]) => ({
      parts,
      query: new URLSearchParams(),
    });
    const wrapper = render(WorkspaceShell, {
      props: {
        session,
        data: dashboard,
        request,
        t,
        busy: false,
        route: route("overview"),
      },
    });
    await flushPromises();
    expect(
      wrapper.getComponent({ name: "ChildSelector" }).props("modelValue"),
    ).toBe("1");
    wrapper
      .getComponent({ name: "ChildSelector" })
      .vm.$emit("update:modelValue", "");
    await flushPromises();
    expect(
      wrapper.getComponent({ name: "ChildSelector" }).props("modelValue"),
    ).toBe("1");
    wrapper
      .getComponent({ name: "ChildSelector" })
      .vm.$emit("update:modelValue", "1");
    await flushPromises();
    await wrapper.get(".mobile-menu").trigger("click");
    expect(wrapper.getComponent(WorkspaceSidebar).props("open")).toBe(true);
    wrapper.getComponent(WorkspaceSidebar).vm.$emit("close");
    wrapper.getComponent(WorkspaceSidebar).vm.$emit("signOut");
    expect(wrapper.emitted("signOut")).toBeTruthy();
    await wrapper.get('button[aria-label="Refresh"]').trigger("click");
    await flushPromises();
    expect(wrapper.emitted("refresh")).toBeTruthy();
    request.mockRejectedValueOnce(new Error("offline"));
    await wrapper.get('button[aria-label="Refresh"]').trigger("click");
    await flushPromises();
    expect(wrapper.get(".care-layout").element.children).toHaveLength(2);
    expect(wrapper.get(".care-content [role=alert]").text()).toContain(
      "Unable to load data",
    );
    await wrapper.get(".care-content [role=alert] button").trigger("click");
    await flushPromises();

    await wrapper.setProps({ route: route("calendar") });
    await flushPromises();
    expect(wrapper.findComponent({ name: "CalendarWorkspace" }).exists()).toBe(
      true,
    );
    await wrapper.setProps({ route: route("medication") });
    await flushPromises();
    expect(
      wrapper.findComponent({ name: "MedicationWorkspace" }).exists(),
    ).toBe(true);
    await wrapper.setProps({ route: route("measurements") });
    expect(wrapper.text()).toContain("View records");
    await wrapper.setProps({ route: route("resources", "weight") });
    await flushPromises();
    expect(wrapper.findComponent(RecordList).exists()).toBe(true);
    await wrapper.setProps({ route: route("history") });
    await flushPromises();
    await wrapper.setProps({ route: route("timers") });
    await flushPromises();
    await wrapper.setProps({ route: route("entries", "weight", "1") });
    await flushPromises();
    wrapper.getComponent(RecordEditor).vm.$emit("changed");
    await wrapper.setProps({ route: route("account") });
    await flushPromises();
    wrapper.getComponent(AccountPanel).vm.$emit("changed");
    await wrapper.setProps({ route: route("account", "password") });
    await flushPromises();
    await wrapper.setProps({ route: route("account", "credentials") });
    expect(wrapper.findComponent(CredentialPanel).exists()).toBe(true);
    await wrapper.setProps({ route: route("account", "site") });
    await flushPromises();
    expect(wrapper.find(".workspace-tabs").exists()).toBe(false);
    await wrapper.setProps({
      route: route("missing"),
      data: { ...dashboard, children: [] },
    });
    expect(wrapper.text()).toContain("Page not found.");
    await wrapper.setProps({ route: route() });
    await flushPromises();
  });
});

it("formats editable form dates, times and numbers in the active language", () => {
  expect(fieldDisplay(field("date"), "2026-11-29", t, "pt-BR")).toContain("29");
  expect(
    fieldDisplay(field("datetime-local"), "2026-11-29T12:30:00", t, "pt-BR"),
  ).toContain("12:30");
  expect(fieldDisplay(field("time"), "09:30:00", t, "pt-BR")).toContain(
    "09:30",
  );
  expect(fieldDisplay(field("number"), "4.5", t, "pt-BR")).toBe("4,5");
});

it("shares header child context with editors and preserves direct child links", async () => {
  const request = vi.fn().mockImplementation(async (path: string) =>
    path === "workspace"
      ? workspace
      : entry({
          fields: [
            field("child-choice", "child", {
              value: "1",
              required: true,
              options: [
                { value: "1", label: "Baby" },
                { value: "2", label: "Second" },
              ],
            }),
            field("text", "notes"),
          ],
        }),
  );
  const wrapper = render(WorkspaceShell, {
    props: {
      session,
      data: {
        ...dashboard,
        children: [
          ...dashboard.children,
          { ...dashboard.children[0]!, id: 2, name: "Second" },
        ],
      },
      request,
      t,
      busy: false,
      route: {
        parts: ["entries", "weight", "new"],
        query: new URLSearchParams("child_id=2"),
      },
    },
  });
  await flushPromises();
  expect(wrapper.getComponent(RecordEditor).props("childId")).toBe("2");
  expect(
    wrapper.getComponent({ name: "ChildSelector" }).props("modelValue"),
  ).toBe("2");
  wrapper.getComponent(RecordEditor).vm.$emit("childContext", "1");
  await flushPromises();
  expect(
    wrapper.getComponent({ name: "ChildSelector" }).props("modelValue"),
  ).toBe("1");
  wrapper
    .getComponent({ name: "ChildSelector" })
    .vm.$emit("update:modelValue", "2");
  await flushPromises();
  expect(wrapper.getComponent(DataForm).props("childId")).toBe("2");
  await wrapper.setProps({
    route: {
      parts: ["entries", "weight", "new"],
      query: new URLSearchParams("child_id=999"),
    },
  });
  await flushPromises();
  expect(wrapper.getComponent(RecordEditor).props("childId")).toBe("2");
});

it("routes developmental milestones with the selected child and shared locale", async () => {
  const request = vi
    .fn()
    .mockResolvedValue({ ...workspace, can_milestones: true });
  const wrapper = render(WorkspaceShell, {
    props: {
      session,
      data: dashboard,
      request,
      t,
      busy: false,
      route: { parts: ["milestones"], query: new URLSearchParams() },
    },
    global: { stubs: { MilestoneWorkspace: true, MilestoneEditor: true } },
  });
  await flushPromises();
  const page = wrapper.getComponent({ name: "MilestoneWorkspace" });
  expect(page.props()).toMatchObject({
    childId: "1",
    language: "en",
    timeZone: "UTC",
    serverNow: dashboard.server_now,
  });
  expect(wrapper.get(".care-header").text()).toContain(
    "Developmental milestones",
  );
  wrapper
    .getComponent({ name: "ChildSelector" })
    .vm.$emit("update:modelValue", "");
  await flushPromises();
  expect(page.props("childId")).toBe("1");
  await wrapper.setProps({
    route: { parts: ["milestones", "new"], query: new URLSearchParams() },
  });
  await flushPromises();
  expect(
    wrapper.getComponent({ name: "MilestoneEditor" }).props(),
  ).toMatchObject({ childId: "1", language: "en", timeZone: "UTC" });
});

it("exposes app publication only in the administrator workspace", async () => {
  for (const canAdminister of [true, false]) {
    const request = vi
      .fn()
      .mockImplementation(async (path: string) =>
        path === "workspace"
          ? { ...workspace, can_administer: canAdminister }
          : { releases: [] },
      );
    const wrapper = render(WorkspaceShell, {
      props: {
        session,
        data: dashboard,
        request,
        t,
        busy: false,
        route: { parts: ["app-updates"], query: new URLSearchParams() },
      },
    });
    await flushPromises();
    expect(wrapper.find('a[href="#/app-updates"]').exists()).toBe(
      canAdminister,
    );
    expect(wrapper.findComponent({ name: "AppUpdates" }).exists()).toBe(
      canAdminister,
    );
    if (canAdminister) {
      expect(wrapper.get(".care-header").text()).toContain("App updates");
      await wrapper.get('a[href="#/app-updates"]').trigger("click");
    }
    wrapper.unmount();
  }
});
