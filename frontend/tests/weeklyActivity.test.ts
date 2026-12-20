import { mount, flushPromises } from "@vue/test-utils";
import { it, expect, vi } from "vitest";
import Weekly from "../app/components/custom-activities/WeeklyActivity.vue";
it("schedules selected weekdays and handles today's occurrence separately", async () => {
  const request = vi.fn().mockResolvedValue(true);
  const w = mount(Weekly, {
    props: {
      definitionId: 4,
      childId: "3",
      edit: true,
      record: true,
      t: (s: string) => s,
      language: "en",
      timeZone: "UTC",
      request,
    },
  });
  async function click(label: string) {
    await w
      .findAll("button")
      .find((b) => b.text() === label)!
      .trigger("click");
    await flushPromises();
  }
  await click("Repeat weekly");
  expect(w.get("fieldset button").attributes("disabled")).toBeDefined();
  for (const i of [0, 4]) await w.findAll("input")[i]!.setValue(true);
  await click("Save");
  const rule = {
    definition_id: 4,
    version: 0,
    weekdays: [0, 4],
    at: "08:00",
    zone: "UTC",
  };
  expect(request).toHaveBeenCalledWith("custom-activities/schedules", {
    ...rule,
    child_id: 3,
  });
  await w.setProps({
    rule: {
      ...rule,
      version: 1,
      planned_at: "2026-12-21T08:00:00Z",
      today: true,
    },
  });
  expect(w.text()).toContain("Mon, Fri");
  await click("Start scheduled activity");
  expect(w.emitted("refresh")!.at(-1)).toEqual([true]);
  await click("Skip today");
  expect(request).toHaveBeenLastCalledWith(
    "custom-activities/schedules/decision",
    expect.objectContaining({ action: "skip", version: 1 }),
  );
  await click("Repeat weekly");
  await click("Cancel");
  await click("Repeat weekly");
  await click("Pause repetition");
  expect(request).toHaveBeenLastCalledWith(
    "custom-activities/schedules",
    expect.objectContaining({ paused: true, weekdays: [0, 4] }),
  );
  await w.setProps({
    rule: { ...rule, version: 2, planned_at: null, today: false },
  });
  expect(w.text()).toContain("Repetition paused");
  request.mockRejectedValueOnce(new Error());
  await click("Repeat weekly");
  await click("Save");
  expect(w.get('[role="alert"]').text()).toContain("Unable");
});
