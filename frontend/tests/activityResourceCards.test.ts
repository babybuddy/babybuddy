import { describe, it, expect, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import Cards from "../app/components/workspace/ActivityResourceCards.vue";
const t = (text: string) => text;
const resource = {
  kind: "feedings",
  label: "Feedings",
  group: "activities",
  can_view: true,
  can_add: true,
};
const props = {
  resources: [resource],
  childId: "1",
  serverNow: "2026-11-30T12:00:00Z",
  language: "en",
  timeZone: "UTC",
  t,
};
describe("activity cards", () => {
  it("shows elapsed time, breastfeeding duration and details", async () => {
    const request = vi.fn().mockResolvedValue([
      {
        kind: "feedings",
        child_id: 1,
        at: "2026-11-30T11:00:00Z",
        elapsed_at: "2026-11-30T11:15:00Z",
        is_breastfeeding: true,
        duration_seconds: 900,
        details: [{ label: "Method", value: "Left breast" }],
        notes: "Preview",
      },
    ]);
    const wrapper = mount(Cards, { props: { ...props, request } });
    await flushPromises();
    expect(request).toHaveBeenCalledWith(
      "overview/latest-activities?child_id=1",
    );
    expect(wrapper.text()).toContain("Breastfeeding duration");
    expect(wrapper.text()).toContain("45 minutes ago");
    expect(wrapper.text()).toContain("Left breast");
    expect(wrapper.text()).toContain("Preview");
    expect(wrapper.findAll("a")[1].attributes("href")).toContain("child_id=1");
    wrapper.unmount();
  });
  it("shows ordinary duration and amount with unit", async () => {
    const request = vi.fn().mockResolvedValue([
      {
        kind: "feedings",
        child_id: 1,
        at: "2026-11-30T11:00:00Z",
        elapsed_at: "2026-11-30T11:00:00Z",
        is_breastfeeding: false,
        duration_seconds: 60,
        details: [{ label: "Amount", value: "120 mL" }],
        notes: "",
      },
    ]);
    const wrapper = mount(Cards, { props: { ...props, request } });
    await flushPromises();
    expect(wrapper.text()).toContain("Duration");
    expect(wrapper.text()).toContain("120 mL");
    wrapper.unmount();
  });
  it("handles no child, empty history and denied access", async () => {
    const request = vi.fn().mockResolvedValue([]);
    const wrapper = mount(Cards, { props: { ...props, childId: "", request } });
    await flushPromises();
    expect(request).not.toHaveBeenCalled();
    await wrapper.setProps({ childId: "2" });
    await flushPromises();
    expect(wrapper.text()).toContain("No");
    await wrapper.setProps({
      resources: [{ ...resource, can_view: false, can_add: false }],
    });
    expect(wrapper.findAll("a")).toHaveLength(0);
    wrapper.unmount();
  });
});
