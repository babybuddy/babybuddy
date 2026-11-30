import { config } from "@vue/test-utils";
config.global.stubs.CountdownWorkspace = true;
import { afterEach, describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { defineComponent, ref } from "vue";
import ChoiceButtons from "../app/components/workspace/ChoiceButtons.vue";
import FormField from "../app/components/workspace/FormField.vue";
import DataForm from "../app/components/workspace/DataForm.vue";
import DateTimeField from "../app/components/workspace/DateTimeField.vue";
import TagPicker from "../app/components/workspace/TagPicker.vue";
import QuickAddMenu from "../app/components/workspace/QuickAddMenu.vue";
import ActivityIcon from "../app/components/ActivityIcon.vue";
import RecordFacts from "../app/components/workspace/RecordFacts.vue";
import TimerClock from "../app/components/workspace/TimerClock.vue";
import TimerDetail from "../app/components/workspace/TimerDetail.vue";
import TimerWorkspace from "../app/components/workspace/TimerWorkspace.vue";
import RecordEditor from "../app/components/workspace/RecordEditor.vue";
import ConfirmDialog from "../app/components/workspace/ConfirmDialog.vue";
import { useTimer } from "../app/composables/useTimer";
import { useAutoRefresh } from "../app/composables/useAutoRefresh";
import { tagNames, tagValue } from "../app/lib/tags";
import { ApiError } from "../app/lib/workspace";
const t = (key: string) => key;
const wrappers: any[] = [];
const render = (component: any, props: any) => {
  const wrapper = mount(component, { props });
  wrappers.push(wrapper);
  return wrapper;
};
const button = (wrapper: any, text: string) =>
  wrapper.findAll("button").find((node: any) => node.text() === text)!;
const field = (type = "radio", extra = {}) => ({
  name: "method",
  type,
  label: "Method",
  required: true,
  disabled: false,
  help: "",
  value: "left",
  options: [
    { value: "", label: "Empty" },
    { value: "left", label: "Left" },
    { value: "right", label: "Right", image: "/photo.png" },
  ],
  file_url: null,
  max_length: null,
  step: "any",
  ...extra,
});
const resource = (kind: string) => ({
  kind,
  label: kind,
  group: kind,
  can_add: true,
  can_view: true,
  can_change: true,
  can_delete: true,
});
const status = {
  id: 1,
  name: "Timer",
  child: "Baby",
  owner: "Owner",
  start_at: "2026-11-29T12:00:00Z",
  server_now: "2026-11-29T12:01:01Z",
  duration_seconds: 61,
  active: true,
  can_change: true,
  can_delete: true,
  can_convert: true,
};
const resources = ["timers", "feedings", "sleep", "pumping", "tummy-times"].map(
  resource,
);
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
  vi.useRealTimers();
  vi.restoreAllMocks();
  localStorage.clear();
});

describe("direct care form interactions", () => {
  it("keeps choices visible and selects in one interaction with native keyboard semantics", async () => {
    const wrapper = render(FormField, {
      field: field(),
      modelValue: "left",
      t,
    });
    expect(wrapper.find("select").exists()).toBe(false);
    expect(wrapper.findAll("input[type=radio]")).toHaveLength(2);
    await wrapper.findAll("input")[1]!.setValue(true);
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual(["right"]);
    expect(wrapper.get("img").attributes("src")).toBe("/photo.png");
    await wrapper.setProps({
      field: field("child-choice", { disabled: true, required: false }),
    });
    expect(wrapper.findAll("input")).toHaveLength(2);
    expect(wrapper.get("input").attributes("disabled")).toBeDefined();
  });
  it("groups diaper contents as independent direct toggles and preserves numeric bounds", async () => {
    const wrapper = render(DataForm, {
      fields: [
        field("checkbox", {
          name: "wet",
          label: "Wet",
          group: "Contents",
          value: false,
          required: false,
        }),
        field("checkbox", {
          name: "solid",
          label: "Solid",
          group: "Contents",
          value: false,
          required: false,
          help: "Optional",
        }),
        field("number", {
          name: "amount",
          value: "",
          min: "0",
          max: "10",
          step: "0.5",
        }),
      ],
      busy: false,
      stickyActions: true,
      errors: { solid: ["Invalid"] },
      t,
    });
    expect(wrapper.get('[role="group"]').attributes("aria-labelledby")).toBe(
      "group-Contents",
    );
    expect(wrapper.get('[role="alert"]').text()).toBe("Invalid");
    expect(wrapper.get(".field-help").text()).toBe("Optional");
    await wrapper.get("#field-wet").setValue(true);
    await wrapper.get("#field-solid").setValue(true);
    await wrapper.get("form").trigger("submit");
    expect(wrapper.emitted("submit")?.at(-1)?.[0]).toMatchObject({
      wet: true,
      solid: true,
    });
    await wrapper.get("#field-wet").setValue(false);
    await wrapper.get("form").trigger("submit");
    expect(wrapper.emitted("submit")?.at(-1)?.[0]).toMatchObject({
      wet: false,
      solid: true,
    });
    expect(wrapper.get("#field-amount").attributes()).toMatchObject({
      min: "0",
      max: "10",
      step: "0.5",
      inputmode: "decimal",
    });
    expect(wrapper.get("form").classes()).toContain("sticky-actions");
    await wrapper.setProps({
      fields: [
        field("checkbox", {
          name: "disabled",
          group: "Contents",
          value: true,
          disabled: true,
        }),
      ],
    });
    expect(wrapper.get("input").attributes("disabled")).toBeDefined();
    expect((wrapper.get("input").element as HTMLInputElement).checked).toBe(
      true,
    );
  });
  it("remembers advanced fields and works when browser storage is unavailable", async () => {
    const fields = [
      field("textarea", { name: "notes", value: "", advanced: true }),
    ];
    localStorage.setItem("advancedForm", "open");
    const wrapper = render(DataForm, { fields, busy: false, t });
    expect(wrapper.get("details").attributes("open")).toBeDefined();
    (wrapper.get("details").element as HTMLDetailsElement).open = false;
    await wrapper.get("details").trigger("toggle");
    expect(localStorage.getItem("advancedForm")).toBe("closed");
    (wrapper.get("details").element as HTMLDetailsElement).open = true;
    await wrapper.get("details").trigger("toggle");
    expect(localStorage.getItem("advancedForm")).toBe("open");
    vi.spyOn(localStorage, "getItem").mockImplementation(() => {
      throw new Error("disabled");
    });
    vi.spyOn(localStorage, "setItem").mockImplementation(() => {
      throw new Error("disabled");
    });
    const restricted = render(DataForm, { fields, busy: false, t });
    expect(restricted.get("details").attributes("open")).toBeUndefined();
    (restricted.get("details").element as HTMLDetailsElement).open = true;
    await restricted.get("details").trigger("toggle");
    expect(restricted.get("textarea").exists()).toBe(true);
  });
  it("opens the date picker anywhere in the field and falls back to focus when unsupported", async () => {
    const wrapper = render(FormField, {
      field: field("datetime-local"),
      modelValue: "2026-11-29T12:00",
      t,
    });
    const input = wrapper.get("input");
    const picker = vi.fn();
    Object.defineProperty(input.element, "showPicker", {
      value: picker,
      configurable: true,
    });
    await input.trigger("click");
    expect(picker).toHaveBeenCalledOnce();
    await input.setValue("2026-11-29T13:00");
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual([
      "2026-11-29T13:00",
    ]);
    picker.mockImplementation(() => {
      throw new Error("unsupported");
    });
    const focus = vi.spyOn(input.element, "focus");
    await input.trigger("click");
    expect(focus).toHaveBeenCalled();
    Object.defineProperty(input.element, "showPicker", { value: undefined });
    await input.trigger("click");
  });
  it("adds recent tags directly, creates multiword tags, removes them and preserves quoted commas", async () => {
    expect(tagNames("")).toEqual([]);
    expect(tagNames('"a,b", "two words", simple')).toEqual([
      "a,b",
      "two words",
      "simple",
    ]);
    expect(tagValue(["two words", "simple"])).toBe('"two words", simple');
    const wrapper = render(FormField, {
      field: field("tags", {
        name: "tags",
        required: false,
        suggestions: [
          { name: "Recent tag", color: "#123456" },
          { name: "simple", color: "#fff" },
        ],
      }),
      modelValue: '"a,b", simple',
      t,
    });
    await wrapper.get('[aria-label="Add tag: Recent tag"]').trigger("click");
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual([
      '"a,b", simple, "Recent tag"',
    ]);
    await wrapper.get('[aria-label="Remove tag: simple"]').trigger("click");
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual(['"a,b"']);
    await wrapper.get("input").setValue("New tag");
    await button(wrapper, "Add").trigger("click");
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual([
      '"a,b", simple, "New tag"',
    ]);
    await wrapper.get("input").setValue("");
    await wrapper.get("input").trigger("keydown", { key: "Enter" });
    await wrapper.get("input").setValue("simple");
    await wrapper.get("input").trigger("keydown", { key: "Enter" });
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual([
      '"a,b", simple',
    ]);
    const empty = render(TagPicker, {
      field: field("tags", { options: [] }),
      modelValue: null,
      t,
    });
    expect(empty.find(".tag-chips").exists()).toBe(false);
  });
  it("shows every unselected tag as a quick action and restores removed tags", async () => {
    const suggestions = Array.from({ length: 12 }, (_, index) => ({
      name: `Tag ${index}`,
      color: "#123456",
    }));
    const wrapper = render(TagPicker, {
      field: field("tags", { suggestions }),
      modelValue: "Tag 0",
      t,
    });
    expect(wrapper.findAll('[aria-label^="Add tag:"]')).toHaveLength(11);
    await wrapper.get('[aria-label="Add tag: Tag 11"]').trigger("click");
    expect(wrapper.emitted("update:modelValue")?.at(-1)?.[0]).toContain(
      "Tag 11",
    );
    await wrapper.setProps({ modelValue: "" });
    expect(wrapper.findAll('[aria-label^="Add tag:"]')).toHaveLength(12);
    expect(wrapper.get('[aria-label="Add tag: Tag 0"]').exists()).toBe(true);
    await wrapper.setProps({
      field: field("tags", { suggestions, disabled: true }),
    });
    expect(
      wrapper.get('[aria-label="Add tag: Tag 11"]').attributes("disabled"),
    ).toBeDefined();
  });
  it("keeps advanced fields collapsed until needed and opens validation errors without losing values", async () => {
    const fields = [
      field("text", { name: "name" }),
      field("textarea", { name: "notes", value: "", advanced: true }),
      field("file", { name: "image", value: "", advanced: true }),
    ];
    const wrapper = render(DataForm, { fields, busy: false, t });
    expect(wrapper.get("details").attributes("open")).toBeUndefined();
    await wrapper.setProps({ errors: { notes: ["Invalid"] } });
    expect(wrapper.get("details").attributes("open")).toBeDefined();
    await wrapper.get("textarea").setValue("Note");
    wrapper
      .findAllComponents(FormField)[2]!
      .vm.$emit("file", new File(["x"], "a.png"));
    await wrapper.get("form").trigger("submit");
    expect(wrapper.emitted("submit")?.at(-1)?.[0]).toMatchObject({
      notes: "Note",
    });
    await wrapper.setProps({
      fields: [field("textarea", { advanced: true, value: "Existing" })],
    });
    expect(wrapper.get("details").attributes("open")).toBeDefined();
  });
});

describe("elapsed timer synchronization", () => {
  it("ticks using server duration, resyncs on focus and stops after another session consumes the timer", async () => {
    vi.useFakeTimers();
    vi.setSystemTime(10000);
    let timer: any;
    const request = vi.fn().mockResolvedValue(status);
    render(
      defineComponent({
        setup() {
          timer = useTimer(() => "1", request);
          return () => null;
        },
      }),
      {},
    );
    await flushPromises();
    expect(timer.elapsed.value).toBe(61);
    vi.advanceTimersByTime(2000);
    expect(timer.elapsed.value).toBe(63);
    request.mockResolvedValue({ ...status, duration_seconds: 100 });
    window.dispatchEvent(new Event("focus"));
    await flushPromises();
    expect(timer.elapsed.value).toBe(100);
    vi.spyOn(document, "hidden", "get").mockReturnValue(true);
    document.dispatchEvent(new Event("visibilitychange"));
    expect(request).toHaveBeenCalledTimes(2);
    vi.spyOn(document, "hidden", "get").mockReturnValue(false);
    request.mockRejectedValue(new ApiError(404));
    vi.advanceTimersByTime(30000);
    await flushPromises();
    expect(timer.stopped.value).toBe(true);
    const elapsed = timer.elapsed.value;
    vi.advanceTimersByTime(30000);
    expect(timer.elapsed.value).toBe(elapsed);
    expect(request).toHaveBeenCalledTimes(3);
  });
  it("ignores stale success and failure, resets identity and handles authorization and network failures", async () => {
    let timer: any;
    const id = ref("1");
    let resolve!: (value: any) => void, reject!: (value: any) => void;
    const request = vi
      .fn()
      .mockImplementationOnce(() => new Promise((done) => (resolve = done)))
      .mockResolvedValue(status);
    const wrapper = render(
      defineComponent({
        setup() {
          timer = useTimer(() => id.value, request);
          return () => null;
        },
      }),
      {},
    );
    id.value = "2";
    await flushPromises();
    resolve({ ...status, duration_seconds: 999 });
    await flushPromises();
    expect(timer.elapsed.value).toBe(61);
    request.mockRejectedValueOnce(new Error("network"));
    await timer.reload();
    expect(timer.error.value).toBe(true);
    expect(timer.data.value).not.toBeNull();
    request.mockRejectedValueOnce(new ApiError(403));
    await timer.reload();
    expect(timer.data.value).toBeNull();
    request.mockResolvedValueOnce({ ...status, active: false });
    await timer.reload();
    expect(timer.stopped.value).toBe(true);
    request.mockImplementationOnce(
      () => new Promise((_, fail) => (reject = fail)),
    );
    const pending = timer.reload();
    wrapper.unmount();
    reject(new Error("late"));
    await pending;
  });
  it("applies configurable auto-refresh only while visible and focused and clears timers on unmount", async () => {
    vi.useFakeTimers();
    const seconds = ref(1),
      refresh = vi.fn();
    vi.spyOn(document, "hasFocus").mockReturnValue(true);
    const wrapper = render(
      defineComponent({
        setup() {
          useAutoRefresh(() => seconds.value, refresh);
          return () => null;
        },
      }),
      {},
    );
    vi.advanceTimersByTime(1000);
    expect(refresh).toHaveBeenCalledOnce();
    vi.spyOn(document, "hidden", "get").mockReturnValue(true);
    vi.advanceTimersByTime(1000);
    expect(refresh).toHaveBeenCalledOnce();
    seconds.value = 0;
    await flushPromises();
    vi.advanceTimersByTime(2000);
    expect(refresh).toHaveBeenCalledOnce();
    wrapper.unmount();
  });
});

describe("dedicated timer workflow", () => {
  it("shows a prominent localized clock, direct conversions, restart, errors and deletion", async () => {
    const request = vi.fn().mockResolvedValue(status);
    const wrapper = render(TimerDetail, {
      id: "1",
      request,
      resources,
      t,
      language: "en",
      timeZone: "UTC",
    });
    await flushPromises();
    expect(wrapper.get("[role=timer]").text()).toContain("01m");
    expect(wrapper.text()).toContain("Created by Owner");
    expect(
      wrapper.get('a[href="#/entries/sleep/new?timer_id=1"]').exists(),
    ).toBe(true);
    await button(wrapper, "Restart timer").trigger("click");
    await flushPromises();
    expect(request).toHaveBeenCalledWith("workspace/timers/1/restart", {});
    request.mockRejectedValueOnce(new Error("offline"));
    await button(wrapper, "Restart timer").trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("Unable to save.");
    await button(wrapper, "Delete").trigger("click");
    wrapper.getComponent(ConfirmDialog).vm.$emit("cancel");
    await flushPromises();
    await button(wrapper, "Delete").trigger("click");
    wrapper.getComponent(ConfirmDialog).vm.$emit("confirm", "Timer");
    await flushPromises();
    expect(location.hash).toBe("#/timers");
    expect(wrapper.emitted("changed")).toBeTruthy();
    request.mockRejectedValueOnce(new Error("offline"));
    window.dispatchEvent(new Event("focus"));
    await flushPromises();
    expect(wrapper.text()).toContain("Unable to refresh");
    await button(wrapper, "Retry").trigger("click");
    await flushPromises();
    request.mockRejectedValueOnce(new ApiError(404));
    window.dispatchEvent(new Event("focus"));
    await flushPromises();
    expect(wrapper.text()).toContain("already been stopped");
    expect(wrapper.find(".timer-controls").exists()).toBe(false);
    const clock = render(TimerClock, { seconds: -1, language: "pt-BR", t });
    expect(clock.text()).toContain("00");
  });
  it("quick-starts for one or several children and reports failures", async () => {
    const request = vi
      .fn()
      .mockImplementation((path: string) =>
        Promise.resolve(
          path.includes("/start")
            ? { id: 8 }
            : { rows: [], count: 0, page_size: 25 },
        ),
      );
    const wrapper = render(TimerWorkspace, {
      resource: resource("timers"),
      resources,
      children: [],
      childId: "",
      request,
      t,
      language: "en",
      timeZone: "UTC",
    });
    await button(wrapper, "Quick Start Timer").trigger("click");
    await flushPromises();
    expect(request).toHaveBeenCalledWith("workspace/timers/start", {
      child_id: null,
    });
    expect(location.hash).toBe("#/entries/timers/8");
    await wrapper.setProps({
      children: [
        { id: 1, name: "One" },
        { id: 2, name: "Two" },
      ],
    });
    await button(wrapper, "Two").trigger("click");
    await flushPromises();
    expect(request).toHaveBeenCalledWith("workspace/timers/start", {
      child_id: 2,
    });
    request.mockRejectedValueOnce(new Error("network"));
    await button(wrapper, "One").trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("Unable to save.");
    await wrapper.setProps({ childId: "1" });
    expect(
      wrapper.get('a[href="#/entries/timers/new?child_id=1"]').exists(),
    ).toBe(true);
  });
  it("returns to timer on conversion cancellation and after timer editing, without stopping it", async () => {
    const entry = {
      id: 1,
      kind: "timers",
      label: "Timer",
      fields: [field("text")],
      can_change: true,
      can_delete: true,
      can_convert: false,
      active: true,
      start_at: status.start_at,
    };
    const request = vi.fn().mockResolvedValue(entry);
    const wrapper = render(RecordEditor, {
      id: "1",
      kind: "timers",
      query: new URLSearchParams("edit=true"),
      request,
      resources,
      t,
      language: "en",
    });
    await flushPromises();
    wrapper.getComponent(DataForm).vm.$emit("cancel");
    await flushPromises();
    expect(location.hash).toBe("#/entries/timers/1");
    wrapper.getComponent(DataForm).vm.$emit("submit", { method: "left" }, {});
    await flushPromises();
    expect(location.hash).toBe("#/entries/timers/1");
    const conversion = render(RecordEditor, {
      id: "new",
      kind: "sleep",
      query: new URLSearchParams("timer_id=1"),
      request,
      resources,
      t,
      language: "en",
    });
    await flushPromises();
    conversion.getComponent(DataForm).vm.$emit("cancel");
    await flushPromises();
    expect(location.hash).toBe("#/entries/timers/1");
    expect(request.mock.calls.some((call) => call[0].includes("/delete"))).toBe(
      false,
    );
  });
});

it("shows the activity facts and duration without opening the record", () => {
  const wrapper = render(RecordFacts, {
    details: [{ label: "Method", value: "Left breast" }],
    duration: 600,
    tags: ["Recent"],
    language: "en",
    t,
  });
  expect(wrapper.text()).toContain("Left breast");
  expect(wrapper.text()).toContain("10m");
  expect(wrapper.get("li").text()).toBe("Recent");
});

it("keeps ordinary deletion simple and reserves typed confirmation for children", async () => {
  const wrapper = render(ConfirmDialog, { label: "Timer #1", busy: false, t });
  expect(wrapper.find("input").exists()).toBe(false);
  expect(wrapper.text()).not.toContain("dependent records");
  await button(wrapper, "Delete").trigger("click");
  expect(wrapper.emitted("confirm")?.[0]).toEqual([""]);
  await wrapper.setProps({ busy: true });
  await wrapper.get("[role=dialog]").trigger("keydown", { key: "Escape" });
  expect(wrapper.emitted("cancel")).toBeUndefined();
});

it("provides explicit activity icons with stable sizes instead of unrelated fallbacks", () => {
  for (const kind of [
    "feedings",
    "sleep",
    "pumping",
    "tummy-times",
    "weight",
    "height",
    "head-circumference",
    "bmi",
    "temperature",
    "notes",
    "children",
    "tags",
    "users",
    "all",
    "unknown",
  ]) {
    const wrapper = render(ActivityIcon, { kind, size: 22 });
    expect(wrapper.get("svg").attributes("data-icon")).toBe(kind);
    expect(wrapper.get("svg").attributes("style")).toContain("width: 22px");
  }
  expect(
    render(ActivityIcon, { kind: "pumping" }).get("svg").classes(),
  ).toContain("lucide-droplet-icon");
  expect(
    render(ActivityIcon, { kind: "tummy-times" }).get("svg").classes(),
  ).toContain("lucide-smile-icon");
});
it("restores overview add shortcuts with selected child, permissions and quick timer", async () => {
  const request = vi.fn().mockResolvedValue({ id: 11 });
  const entries = [
    { ...resource("feedings"), group: "activities" },
    { ...resource("weight"), group: "measurements" },
    resource("timers"),
    { ...resource("users"), can_add: false },
  ];
  const wrapper = render(QuickAddMenu, {
    resources: entries,
    children: [],
    childId: "2",
    request,
    t,
  });
  const panel = wrapper.get("details");
  (panel.element as HTMLDetailsElement).open = true;
  expect(
    wrapper.get('a[href="#/entries/feedings/new?child_id=2"]').exists(),
  ).toBe(true);
  expect(wrapper.find('a[href*="users"]').exists()).toBe(false);
  await wrapper.get('a[href*="bottle=true"]').trigger("click");
  expect((panel.element as HTMLDetailsElement).open).toBe(false);
  (panel.element as HTMLDetailsElement).open = true;
  await wrapper.get("summary").trigger("pointerdown");
  expect((panel.element as HTMLDetailsElement).open).toBe(true);
  await panel.trigger("keydown", { key: "Escape" });
  expect((panel.element as HTMLDetailsElement).open).toBe(false);
  (panel.element as HTMLDetailsElement).open = true;
  document.dispatchEvent(new Event("pointerdown"));
  expect((panel.element as HTMLDetailsElement).open).toBe(false);
  await button(wrapper, "Quick Start Timer").trigger("click");
  await flushPromises();
  expect(request).toHaveBeenCalledWith("workspace/timers/start", {
    child_id: 2,
  });
  expect(location.hash).toBe("#/entries/timers/11");
  await wrapper.setProps({
    childId: "",
    children: [
      { id: 1, name: "One" },
      { id: 2, name: "Two" },
    ],
  });
  request.mockRejectedValueOnce(new Error("network"));
  (panel.element as HTMLDetailsElement).open = true;
  await button(wrapper, "One").trigger("click");
  await flushPromises();
  expect(wrapper.text()).toContain("Unable to save.");
  expect((panel.element as HTMLDetailsElement).open).toBe(true);
  await wrapper.setProps({ resources: [] });
  expect(wrapper.find("details").exists()).toBe(false);
});

it("keeps frequent care shortcuts before measurements and bottle feeding beside feeding", () => {
  const wrapper = render(QuickAddMenu, {
    resources: [
      { ...resource("weight"), group: "measurements" },
      { ...resource("medication"), group: "medication" },
      { ...resource("feedings"), group: "activities" },
      { ...resource("changes"), group: "activities" },
    ],
    children: [],
    childId: "",
    request: vi.fn(),
    t,
  });
  expect(wrapper.findAll("a").map((link) => link.text())).toEqual([
    "changes",
    "feedings",
    "Bottle feeding",
    "weight",
  ]);
});
