import { afterEach, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import UpcomingCare from "../app/components/workspace/UpcomingCare.vue";
const wrappers: any[] = [];
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
  vi.restoreAllMocks();
});
it("shows separate event and medication lists and reloads child context", async () => {
  const item = {
    id: "1",
    title: "Visit",
    child: "Baby",
    at: "2026-11-29T12:00:00Z",
    detail: "Clinic",
    href: "#/entries/events/1",
  };
  const request = vi.fn().mockResolvedValue({
    server_now: item.at,
    until: "2026-12-02T12:00:00Z",
    events: [item],
    doses: [{ ...item, id: "2", title: "Medicine", detail: "" }],
  });
  const w = mount(UpcomingCare, {
    props: {
      request,
      childId: "1",
      refreshKey: "1",
      language: "en",
      timeZone: "UTC",
      t: (s: string) => s,
    },
  });
  wrappers.push(w);
  await flushPromises();
  expect(request).toHaveBeenCalledWith("upcoming?child_id=1");
  expect(w.text()).toContain("Visit");
  expect(w.text()).toContain("Medicine");
  expect(w.get("time").attributes("datetime")).toBe(item.at);
  request.mockResolvedValue({ events: [], doses: [] });
  await w.setProps({ childId: "" });
  await flushPromises();
  expect(request).toHaveBeenCalledWith("upcoming");
  expect(w.text()).toContain("Nothing scheduled in the next 3 days.");
  request.mockRejectedValue(new Error("network"));
  await w.setProps({ refreshKey: "2" });
  await flushPromises();
  expect(w.find('[role="alert"]').exists()).toBe(true);
  request.mockResolvedValue({ events: [], doses: [] });
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("Nothing scheduled in the next 3 days.");
});
