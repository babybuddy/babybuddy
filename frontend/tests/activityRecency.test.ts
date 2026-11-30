import { afterEach, expect, it, vi } from "vitest";
import { mount } from "@vue/test-utils";
import ActivityRecency from "../app/components/workspace/ActivityRecency.vue";
const props = {
  activities: [{ child_id: 1, kind: "feedings", at: "2026-11-30T12:00:00Z" }],
  childId: "1",
  kind: "feedings",
  serverNow: "2026-11-30T14:00:00Z",
  language: "pt-BR",
  timeZone: "America/Sao_Paulo",
  t: (s: string) => s,
};
afterEach(() => vi.useRealTimers());
it("selects the latest matching child and activity across dates, ignoring invalid and future records", async () => {
  const wrapper = mount(ActivityRecency, {
    props: {
      ...props,
      activities: [
        ...props.activities,
        { child_id: 1, kind: "feedings", at: "2026-11-29T12:00:00Z" },
        { child_id: 2, kind: "feedings", at: "2026-11-30T13:00:00Z" },
        { child_id: 1, kind: "sleep", at: "2026-11-30T13:00:00Z" },
        { child_id: 1, kind: "feedings", at: "2026-12-01T12:00:00Z" },
        { child_id: 1, kind: "feedings", at: "invalid" },
      ],
    },
  });
  expect(wrapper.text()).toContain("há 2 horas");
  expect(wrapper.get("time").attributes("datetime")).toBe(
    props.activities[0]!.at,
  );
  expect(wrapper.get("time").text()).toContain("09:00");
  await wrapper.setProps({ childId: "" });
  expect(wrapper.text()).toContain("há 1 hora");
  await wrapper.setProps({ childId: "3" });
  expect(wrapper.text()).toBe("No activity recorded");
  wrapper.unmount();
});
it("ticks from server time, resynchronizes, localizes units and cleans up its clock", async () => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date("2030-01-01"));
  const wrapper = mount(ActivityRecency, {
    props: { ...props, serverNow: "2026-11-30T12:00:00Z" },
  });
  expect(wrapper.text()).toContain("há 0 segundo");
  await vi.advanceTimersByTimeAsync(60000);
  expect(wrapper.text()).toContain("há 1 minuto");
  await wrapper.setProps({ serverNow: "2026-12-02T12:00:00Z", language: "en" });
  expect(wrapper.text()).toContain("2 days ago");
  await wrapper.setProps({ activities: [] });
  expect(wrapper.text()).toBe("No activity recorded");
  wrapper.unmount();
  expect(vi.getTimerCount()).toBe(0);
});

import {
  intervalState,
  childInterval,
  intervalFields,
  intervalValues,
} from "../app/lib/activityRecency";
import DataForm from "../app/components/workspace/DataForm.vue";
it("matches Android boundaries and derives exact intervals from daily targets", () => {
  expect(intervalState(null, 180)).toBe("normal");
  for (const limit of [null, undefined, 0, -1, NaN, Infinity])
    expect(intervalState(999999, limit)).toBe("normal");
  expect(intervalState(NaN, 180)).toBe("normal");
  expect(intervalState(144 * 60000 - 1, 180)).toBe("normal");
  expect(intervalState(144 * 60000, 180)).toBe("warning");
  expect(intervalState(180 * 60000, 180)).toBe("warning");
  expect(intervalState(180 * 60000 + 1, 180)).toBe("overdue");
  expect(childInterval({ diaper_daily_target: 8 } as any, "changes")).toBe(180);
  expect(childInterval({ diaper_daily_target: 7 } as any, "changes")).toBe(
    1440 / 7,
  );
  expect(
    childInterval({ diaper_interval_minutes: 120 } as any, "changes"),
  ).toBe(120);
  expect(
    childInterval({ feeding_interval_minutes: 180 } as any, "feedings"),
  ).toBe(180);
  for (const kind of ["feedings", "changes", "sleep"]) {
    expect(childInterval(undefined, kind)).toBeNull();
    expect(childInterval({} as any, kind)).toBeNull();
  }
});
it("updates color and accessible status as time crosses thresholds", async () => {
  vi.useFakeTimers();
  const wrapper = mount(ActivityRecency, {
    props: {
      ...props,
      intervalMinutes: 180,
      serverNow: "2026-11-30T14:23:59Z",
    },
  });
  expect(wrapper.get(".activity-recency").attributes("data-state")).toBe(
    "normal",
  );
  expect(wrapper.text()).toContain("Within configured interval");
  await vi.advanceTimersByTimeAsync(1000);
  expect(wrapper.get(".activity-recency").attributes("data-state")).toBe(
    "warning",
  );
  expect(wrapper.text()).toContain("Approaching configured interval");
  await wrapper.setProps({ serverNow: "2026-11-30T15:00:01Z" });
  expect(wrapper.get(".activity-recency").attributes("data-state")).toBe(
    "overdue",
  );
  expect(wrapper.text()).toContain("Configured interval exceeded");
  await wrapper.setProps({ intervalMinutes: null });
  expect(wrapper.get(".activity-recency").attributes("data-state")).toBe(
    "normal",
  );
  expect(wrapper.text()).not.toContain("Configured interval exceeded");
  wrapper.unmount();
});
it("shows one profile input at a time and clears inactive values", async () => {
  const fields = [
    {
      name: "diaper_interval_mode",
      label: "Mode",
      type: "radio",
      value: "interval",
      options: [
        { value: "off", label: "Off" },
        { value: "interval", label: "Time interval" },
        { value: "target", label: "Daily target" },
      ],
    },
    {
      name: "diaper_interval_minutes",
      label: "Minutes",
      type: "number",
      value: "180",
    },
    {
      name: "diaper_daily_target",
      label: "Daily target",
      type: "number",
      value: "8",
    },
  ].map((field) => ({
    required: false,
    disabled: false,
    help: "",
    options: [],
    ...field,
  })) as any;
  expect(intervalFields(fields, {})).toBe(fields);
  expect(intervalValues({ foo: 1 })).toEqual({ foo: 1 });
  expect(
    intervalValues({
      diaper_interval_mode: "interval",
      diaper_interval_minutes: 180,
      diaper_daily_target: 8,
    }),
  ).toEqual({
    diaper_interval_mode: "interval",
    diaper_interval_minutes: 180,
    diaper_daily_target: "",
  });
  const wrapper = mount(DataForm, {
    props: { fields, busy: false, t: (s: string) => s },
  });
  expect(wrapper.findAll('input[type="number"]')).toHaveLength(1);
  await wrapper.get('input[value="target"]').setValue(true);
  expect(wrapper.text()).toContain("Daily target");
  await wrapper.get("form").trigger("submit");
  expect(wrapper.emitted("submit")![0]![0]).toMatchObject({
    diaper_daily_target: "8",
    diaper_interval_minutes: "",
  });
  await wrapper.get('input[value="off"]').setValue(true);
  expect(wrapper.findAll('input[type="number"]')).toHaveLength(0);
  wrapper.unmount();
});
