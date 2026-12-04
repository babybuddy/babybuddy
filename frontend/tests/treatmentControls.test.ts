import { it, expect, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import TreatmentControls from "../app/components/workspace/TreatmentControls.vue";
import DoseConfirmation from "../app/components/workspace/DoseConfirmation.vue";
import AgendaEntry from "../app/components/workspace/AgendaEntry.vue";
import { treatmentFields, treatmentValues } from "../app/lib/treatmentFields";
const t = (value: string) => value;
const common = { t, childId: "1", language: "en", timeZone: "UTC" };
const item = {
  id: 1,
  name: "Test medicine",
  detail: "User instructions",
  mode: "manual",
  active: true,
  end: null,
  signature: "v",
  can_change: true,
  can_record: true,
};
it("keeps ordinary forms and hides schedule controls only for the chosen mode", () => {
  const fields = ["start", "daily_times", "interval_value", "name"].map(
    (name) => ({ name }),
  ) as any;
  expect(treatmentFields(fields, {})).toEqual(fields);
  expect(treatmentFields(fields, { schedule_mode: "scheduled" })).toEqual(
    fields,
  );
  expect(
    treatmentFields(fields, { schedule_mode: "manual" }).map((f) => f.name),
  ).toEqual(["name"]);
  expect(
    treatmentFields(fields, { schedule_mode: "when_needed" }).map(
      (f) => f.name,
    ),
  ).not.toContain("daily_times");
  expect(
    treatmentValues({
      schedule_mode: "manual",
      interval_value: 6,
      daily_times: "08:00",
    }),
  ).toMatchObject({
    interval_minutes: null,
    interval_value: "",
    daily_times: "",
  });
  expect(
    treatmentValues({ schedule_mode: "when_needed", daily_times: "08:00" })
      .daily_times,
  ).toBe("");
  expect(treatmentValues({ name: "unchanged" })).toEqual({ name: "unchanged" });
});
it("lists open-ended manual treatments, changes activation and reports failures", async () => {
  const request = vi.fn().mockResolvedValue({ items: [item] });
  const wrapper = mount(TreatmentControls, { props: { ...common, request } });
  await flushPromises();
  expect(wrapper.text()).toContain("No end date");
  expect(wrapper.text()).toContain("Record only, without reminders");
  await wrapper
    .findAll("button")
    .find((b) => b.text() === "Deactivate")!
    .trigger("click");
  await flushPromises();
  expect(request).toHaveBeenCalledWith("treatments/1/activation", {
    active: false,
    expected_signature: "v",
  });
  expect(wrapper.emitted("changed")).toHaveLength(1);
  request.mockRejectedValueOnce(new Error("offline"));
  await wrapper
    .findAll("button")
    .find((b) => b.text() === "Deactivate")!
    .trigger("click");
  await flushPromises();
  expect(wrapper.find('[role="alert"]').exists()).toBe(true);
  wrapper.unmount();
});
it("handles empty, failed reads and inactive scheduled or conditional rows", async () => {
  const request = vi
    .fn()
    .mockRejectedValueOnce(new Error("offline"))
    .mockResolvedValueOnce({ items: [] })
    .mockResolvedValue({
      items: [
        {
          ...item,
          active: false,
          mode: "when_needed",
          end: "2027-01-01T00:00:00Z",
        },
        {
          ...item,
          id: 2,
          mode: "scheduled",
          can_change: false,
          can_record: false,
        },
      ],
    });
  const wrapper = mount(TreatmentControls, {
    props: { ...common, childId: "", request },
  });
  await flushPromises();
  await wrapper.find("button").trigger("click");
  await flushPromises();
  expect(wrapper.text()).toContain("No treatments.");
  await wrapper.setProps({ childId: "2" });
  await flushPromises();
  expect(wrapper.text()).toContain("As needed with reminders");
  expect(wrapper.text()).toContain("Scheduled");
  await wrapper
    .findAll("button")
    .find((b) => b.text() === "Activate")!
    .trigger("click");
  await flushPromises();
  expect(request).toHaveBeenCalledWith("treatments/1/activation", {
    active: true,
    expected_signature: "v",
  });
  wrapper.unmount();
});
it("records a manual administration without inventing a scheduled timestamp", async () => {
  const request = vi.fn().mockResolvedValue({});
  const dose = {
    id: "manual:1",
    title: "Test",
    child: "",
    at: "",
    detail: "",
    href: "",
    treatment_id: 1,
    signature: "v",
    can_confirm: true,
    unscheduled: true,
  };
  const wrapper = mount(DoseConfirmation, {
    props: { ...common, request, item: dose },
  });
  await wrapper
    .findAll("button")
    .find((b) => b.text() === "Given now")!
    .trigger("click");
  await wrapper.find("form").trigger("submit");
  await flushPromises();
  expect(request.mock.calls[0][0]).toBe("treatments/1/record");
  expect(request.mock.calls[0][1]).not.toHaveProperty("scheduled_at");
  expect(wrapper.emitted("changed")).toHaveLength(1);
  wrapper.unmount();
  for (const flags of [{ as_needed: true }, { unscheduled: true }, {}]) {
    const view = mount(AgendaEntry, {
      props: {
        ...common,
        request,
        kind: "doses",
        item: {
          ...dose,
          unscheduled: false,
          at: "2026-12-04T12:00:00Z",
          ...flags,
        },
      },
    });
    expect(view.text()).toContain(
      "unscheduled" in flags
        ? "Time Taken"
        : "as_needed" in flags
          ? "As-needed reminder"
          : "Scheduled time",
    );
    view.unmount();
  }
});
