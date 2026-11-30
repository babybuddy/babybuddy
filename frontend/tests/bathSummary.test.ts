import { afterEach, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import BathSummary from "../app/components/workspace/BathSummary.vue";
import ActivityIcon from "../app/components/ActivityIcon.vue";
let wrapper: any;
afterEach(() => {
  wrapper?.unmount();
  vi.useRealTimers();
});
it("shows all-time bath recency with server clock, refresh, empty and retry", async () => {
  vi.useFakeTimers();
  const request = vi.fn().mockResolvedValue({
    latest_at: "2026-11-30T10:00:00Z",
    server_now: "2026-11-30T12:00:00Z",
  });
  wrapper = mount(BathSummary, {
    props: {
      request,
      childId: "1",
      refreshKey: "a",
      language: "pt-BR",
      timeZone: "America/Sao_Paulo",
      t: (s: string) => s,
    },
  });
  await flushPromises();
  expect(request).toHaveBeenCalledWith("baths/summary?child_id=1");
  expect(wrapper.text()).toContain("há 2 horas");
  expect(wrapper.get("time").text()).toContain("07:00");
  expect(wrapper.get("a").attributes("href")).toBe("#/resources/baths");
  expect(wrapper.findComponent(ActivityIcon).props("kind")).toBe("baths");
  await vi.advanceTimersByTimeAsync(3600000);
  expect(wrapper.text()).toContain("há 3 horas");
  request.mockResolvedValue({
    latest_at: null,
    server_now: "2026-11-30T12:00:00Z",
  });
  await wrapper.setProps({ childId: "2" });
  await flushPromises();
  expect(wrapper.text()).toContain("No baths recorded.");
  request.mockRejectedValue(new Error("offline"));
  await wrapper.setProps({ refreshKey: "b" });
  await flushPromises();
  expect(wrapper.find("[role=alert]").exists()).toBe(true);
  request.mockResolvedValue({
    latest_at: "2026-11-28T12:00:00Z",
    server_now: "2026-11-30T12:00:00Z",
  });
  await wrapper.get("button").trigger("click");
  await flushPromises();
  expect(wrapper.text()).toContain("há 2 dias");
  for (const [at, text] of [
    ["2026-11-30T11:59:00Z", "há 1 minuto"],
    ["2026-11-30T12:00:00Z", "há 0 segundo"],
  ]) {
    request.mockResolvedValue({
      latest_at: at,
      server_now: "2026-11-30T12:00:00Z",
    });
    await wrapper.setProps({ refreshKey: at });
    await flushPromises();
    expect(wrapper.text()).toContain(text);
  }
});

import { shallowMount } from "@vue/test-utils";
import CareOverview from "../app/components/workspace/CareOverview.vue";
it("only exposes the bath summary for a selected child with permission", async () => {
  const resource = {
    kind: "baths",
    label: "Baths",
    group: "activities",
    can_view: true,
    can_add: true,
    can_change: true,
    can_delete: true,
  };
  wrapper = shallowMount(CareOverview, {
    props: {
      data: {
        children: [
          {
            id: 1,
            name: "Test",
            birth_date: "2026-01-01",
            picture: null,
            slug: "test",
          },
        ],
        records: [],
        categories: [],
        server_now: "2026-11-30T12:00:00Z",
        total: 0,
        truncated: false,
      },
      childId: "1",
      language: "en",
      timeZone: "UTC",
      t: (s: string) => s,
      resources: [resource],
      request: vi.fn(),
    },
  });
  expect(wrapper.findComponent(BathSummary).exists()).toBe(true);
  await wrapper.setProps({ resources: [{ ...resource, can_view: false }] });
  expect(wrapper.findComponent(BathSummary).exists()).toBe(false);
  await wrapper.setProps({ resources: [resource], childId: "" });
  expect(wrapper.findComponent(BathSummary).exists()).toBe(false);
});
