import { afterEach, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import MilestoneWorkspace from "../app/components/workspace/MilestoneWorkspace.vue";
import WorkspaceSidebar from "../app/components/workspace/WorkspaceSidebar.vue";
import ActivityIcon from "../app/components/ActivityIcon.vue";
import type { MilestonePage, MilestoneRow } from "../app/lib/milestones";
const t = (key: string) => key;
const row: MilestoneRow = {
  code: "br_watches_face",
  text: "Watches a face.",
  source: "Brazil",
  source_url: "https://www.gov.br/",
  reference_type: "assessment_band",
  starts_on: "2026-09-01",
  expected_on: "2026-10-01",
  achieved_on: null,
  status: "overdue",
};
const page: MilestonePage = {
  items: [row],
  window_start: "2026-10-01",
  window_end: "2026-12-31",
  birth_date: "2026-09-01",
  selected_day: "2026-11-30",
  can_mark: true,
  can_clear: true,
};
const wrappers: ReturnType<typeof mount>[] = [];
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
});
function render(request = vi.fn().mockResolvedValue(page), extra = {}) {
  const w = mount(MilestoneWorkspace, {
    props: {
      childId: "1",
      request,
      t,
      language: "en",
      timeZone: "America/Sao_Paulo",
      serverNow: "2026-12-01T01:00:00Z",
      refreshKey: 0,
      ...extra,
    },
  });
  wrappers.push(w);
  return { w, request };
}
it("loads the local day, displays overdue cards and records/undoes with child and selected date", async () => {
  const { w, request } = render();
  await flushPromises();
  expect(request).toHaveBeenCalledWith("milestones?child_id=1&day=2026-11-30");
  expect(w.get("label").text()).toContain("Tracking date");
  expect(w.get("#milestone-date-help").text()).toContain(
    "date saved when you mark an achievement",
  );
  expect(w.get("input").attributes("aria-describedby")).toBe(
    "milestone-date-help",
  );
  expect(w.get(".milestone-overdue").text()).toContain("Past reference period");
  expect(w.get("a").attributes("rel")).toContain("noopener");
  request.mockResolvedValue({
    ...page,
    items: [{ ...row, achieved_on: "2026-11-30", status: "achieved" }],
  });
  await w
    .get('[aria-label="Mark as achieved: Watches a face."]')
    .trigger("click");
  await flushPromises();
  expect(request).toHaveBeenCalledWith("milestones/observation", {
    child_id: 1,
    code: row.code,
    day: "2026-11-30",
    achieved: true,
  });
  expect(w.find(".milestone-overdue").exists()).toBe(false);
  await w
    .get('[aria-label="Undo achievement: Watches a face."]')
    .trigger("click");
  await flushPromises();
  expect(request).toHaveBeenCalledWith(
    "milestones/observation",
    expect.objectContaining({ achieved: false }),
  );
});
it("supports no child, missing day, empty window, before birth and planning", async () => {
  const { w, request } = render(
    vi.fn().mockResolvedValue({ ...page, items: [] }),
    { childId: "" },
  );
  await flushPromises();
  expect(request).not.toHaveBeenCalled();
  expect(w.text()).toContain("Select a child");
  await w.setProps({ childId: "2" });
  await flushPromises();
  expect(w.text()).toContain("No milestones");
  await w.get("input").setValue("");
  await flushPromises();
  expect(w.text()).toContain("Choose an observation date");
  await w.get("input").setValue("2026-08-01");
  await flushPromises();
  expect(w.text()).toContain("before this child was born");
  request.mockResolvedValue(page);
  await w.get("input").setValue("2026-12-02");
  await flushPromises();
  expect(w.text()).toContain("Future dates");
  expect(w.get('[aria-label^="Mark"]').attributes("disabled")).toBeDefined();
  await w
    .findAll("button")
    .find((b) => b.text() === "Today")!
    .trigger("click");
  await flushPromises();
  expect((w.get("input").element as HTMLInputElement).value).toBe("2026-11-30");
});
it("handles read-only, point references, later observations and refresh/language changes", async () => {
  const { w, request } = render(
    vi.fn().mockResolvedValue({
      ...page,
      can_mark: false,
      can_clear: false,
      items: [
        {
          ...row,
          starts_on: null,
          reference_type: "by_age",
          status: "expected",
        },
      ],
    }),
  );
  await flushPromises();
  expect(w.find('[aria-label^="Mark"]').exists()).toBe(false);
  expect(w.text()).toContain("Expected by");
  request.mockResolvedValue({
    ...page,
    items: [{ ...row, achieved_on: "2026-12-01" }],
  });
  await w.setProps({ refreshKey: 1, language: "pt-BR" });
  await flushPromises();
  expect(w.text()).toContain("after the selected date");
  expect(w.find('[aria-label^="Mark"]').exists()).toBe(false);
});
it("handles load and save failures, retry and avoids stale child mutations", async () => {
  const request = vi
    .fn()
    .mockRejectedValueOnce(Error("load"))
    .mockResolvedValue(page);
  const { w } = render(request);
  await flushPromises();
  expect(w.text()).toContain("Unable to load");
  await w
    .findAll("button")
    .find((b) => b.text() === "Retry")!
    .trigger("click");
  await flushPromises();
  request.mockRejectedValueOnce(Error("save"));
  await w.get('[aria-label^="Mark"]').trigger("click");
  await flushPromises();
  expect(w.text()).toContain("Unable to save");
  let finish: (value: unknown) => void = () => {};
  request.mockImplementationOnce(
    () =>
      new Promise((resolve) => {
        finish = resolve;
      }),
  );
  await w.get('[aria-label^="Mark"]').trigger("click");
  expect(w.get("input").attributes("disabled")).toBeDefined();
  await w.setProps({ childId: "2" });
  await flushPromises();
  expect(w.text()).not.toContain("Unable to save");
  const count = request.mock.calls.length;
  finish({ saved: true });
  await flushPromises();
  expect(request).toHaveBeenCalledTimes(count);
  let reject: (error: Error) => void = () => {};
  request.mockImplementationOnce(
    () =>
      new Promise((_resolve, failed) => {
        reject = failed;
      }),
  );
  await w.get('[aria-label^="Mark"]').trigger("click");
  await w.setProps({ childId: "3" });
  await flushPromises();
  reject(Error("late"));
  await flushPromises();
  expect(w.text()).not.toContain("Unable to save");
});
it("shows a permission-gated active sidebar link with a dedicated icon", async () => {
  const workspace = {
    resources: [],
    groups: [{ id: "overview", label: "Overview" }],
    can_administer: false,
    can_milestones: true,
  };
  const w = mount(WorkspaceSidebar, {
    props: {
      workspace,
      active: "milestones",
      username: "User",
      sandbox: false,
      open: false,
      busy: false,
      t,
    },
  });
  wrappers.push(w);
  const link = w.get('a[href="#/milestones"]');
  expect(link.attributes("aria-current")).toBe("page");
  expect(link.find('[data-icon="milestones"]').exists()).toBe(true);
  await link.trigger("click");
  expect(w.emitted("close")).toBeTruthy();
  await w.setProps({ workspace: { ...workspace, can_milestones: false } });
  expect(w.find('a[href="#/milestones"]').exists()).toBe(false);
  const icon = mount(ActivityIcon, { props: { kind: "milestones" } });
  wrappers.push(icon);
  expect(icon.attributes("aria-hidden")).toBe("true");
});
it("offers creation and earlier observations without changing the tracking day", async () => {
  const { w, request } = render(
    vi.fn().mockResolvedValue({
      ...page,
      items: [{ ...row, source_url: "", description: "Family note" }],
    }),
    { canCreate: true },
  );
  await flushPromises();
  expect(w.get('a[href="#/milestones/new"]').text()).toBe("New milestone");
  expect(w.text()).toContain("Family note");
  await w.get('[aria-label="Seen before: Watches a face."]').trigger("click");
  let dates = w.findAll('input[type="date"]');
  expect(dates).toHaveLength(2);
  await dates[1]!.setValue("2026-10-01");
  await w
    .findAll("button")
    .find((b) => b.text() === "Save earlier observation")!
    .trigger("click");
  await flushPromises();
  expect(request).toHaveBeenCalledWith("milestones/observation", {
    child_id: 1,
    code: row.code,
    day: "2026-10-01",
    achieved: true,
  });
  expect((w.get('input[type="date"]').element as HTMLInputElement).value).toBe(
    "2026-11-30",
  );
  await w.get('[aria-label^="Seen before:"]').trigger("click");
  await w
    .findAll("button")
    .find((b) => b.text() === "Cancel")!
    .trigger("click");
  expect(w.findAll('input[type="date"]')).toHaveLength(1);
});
