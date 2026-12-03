import { afterEach, describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import AuditWorkspace from "../app/components/workspace/AuditWorkspace.vue";
import { auditValue, auditSource } from "../app/lib/audit";

const t = (s: string) => s;
const event = {
  id: 1,
  occurred_at: "2026-12-01T12:00:00Z",
  actor_name: "Parent",
  source: "connected_app",
  app_name: "Phone",
  action_label: "Updated",
  resource_label: "Note",
  object_id: "2",
  child_id: "3",
  changes: [
    {
      field: "note",
      label: "Note",
      type: "TextField",
      before: "Before text",
      after: "After text",
    },
  ],
};
const result = {
  count: 1,
  page: 1,
  pages: 1,
  events: [event],
  actions: [{ value: "updated", label: "Updated" }],
  resources: [{ value: "core.note", label: "Note" }],
};
const wrappers: ReturnType<typeof mount>[] = [];
function render(request: any, childId = "3") {
  const wrapper = mount(AuditWorkspace, {
    props: {
      request,
      t,
      language: "en-US",
      timeZone: "UTC",
      childId,
      refreshKey: 0,
    },
  });
  wrappers.push(wrapper);
  return wrapper;
}
function button(wrapper: any, text: string) {
  return wrapper.findAll("button").find((item: any) => item.text() === text)!;
}
afterEach(() => {
  wrappers.forEach((w) => w.unmount());
  wrappers.length = 0;
});

describe("audit workspace", () => {
  it("loads all events, shows changes and applies precise filters", async () => {
    const request = vi.fn().mockResolvedValue(result);
    const wrapper = render(request);
    expect(wrapper.text()).toContain("Loading");
    await flushPromises();
    expect(request).toHaveBeenCalledWith("audit?page=1&child_id=&");
    expect(wrapper.text()).toContain("Parent · Connected app · Phone");
    expect(wrapper.get("details").text()).toContain("After text");
    request.mockResolvedValueOnce({
      ...result,
      events: [
        {
          ...event,
          changes: [
            {
              ...event.changes[0],
              before_label: "Translated before",
              after_label: "Translated after",
            },
          ],
        },
      ],
    });
    await wrapper.setProps({ refreshKey: 2 });
    await flushPromises();
    expect(wrapper.get("details").text()).toContain("Translated before");
    expect(wrapper.get("details").text()).toContain("Translated after");
    await wrapper.get("input[name=actor]").setValue("Parent");
    await wrapper.get("select[name=action]").setValue("updated");
    await wrapper.get("input[name=since]").setValue("2026-12-01");
    await wrapper.get("input[name=until]").setValue("2026-12-02");
    await wrapper.get("select[name=resource]").setValue("core.note");
    await wrapper.get("input[name=object_id]").setValue("2");
    await wrapper.get("input[type=checkbox]").setValue(true);
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(request.mock.calls.at(-1)[0]).toContain("child_id=3");
    expect(request.mock.calls.at(-1)[0]).toContain(
      "actor=Parent&action=updated&since=2026-12-01&until=2026-12-02&object_id=2&resource=core.note",
    );
    expect(button(wrapper, "Previous").attributes("disabled")).toBeDefined();
    expect(button(wrapper, "Next").attributes("disabled")).toBeDefined();
    await wrapper.setProps({ childId: "4", language: "pt-BR", refreshKey: 1 });
    await flushPromises();
    expect(request.mock.calls.at(-1)[0]).toContain("child_id=4");
  });
  it("rejects reversed dates, omits blank dates, and shows empty results", async () => {
    const request = vi
      .fn()
      .mockResolvedValue({ ...result, events: [], count: 0 });
    const wrapper = render(request, "");
    await flushPromises();
    expect(wrapper.text()).toContain("No audit events match these filters.");
    expect(
      wrapper.get("input[type=checkbox]").attributes("disabled"),
    ).toBeDefined();
    await wrapper.get("input[name=since]").setValue("2026-12-02");
    await wrapper.get("input[name=until]").setValue("2026-12-01");
    expect(wrapper.text()).toContain(
      "The end date must be on or after the start date.",
    );
    await wrapper.get("form").trigger("submit");
    expect(request).toHaveBeenCalledTimes(1);
    await wrapper.get("input[name=since]").setValue("");
    await wrapper.get("input[name=until]").setValue("");
    await wrapper.get("input[name=actor]").setValue("Nobody");
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(request.mock.calls.at(-1)[0]).toBe(
      "audit?page=1&child_id=&actor=Nobody",
    );
  });
  it("retries failures, paginates and handles events without changes or actor", async () => {
    const request = vi
      .fn()
      .mockRejectedValueOnce(new Error("offline"))
      .mockResolvedValue({
        ...result,
        pages: 2,
        events: [
          {
            ...event,
            actor_name: "",
            source: "system",
            app_name: "",
            object_id: "",
            child_id: "",
            changes: [],
          },
        ],
      });
    const wrapper = render(request);
    await flushPromises();
    expect(wrapper.text()).toContain("Unable to load data.");
    await button(wrapper, "Retry").trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("System or unauthenticated access");
    expect(wrapper.find("details").exists()).toBe(false);
    await button(wrapper, "Next").trigger("click");
    await flushPromises();
    expect(request.mock.calls.at(-1)[0]).toContain("page=2");
    await button(wrapper, "Previous").trigger("click");
    await flushPromises();
    expect(request.mock.calls.at(-1)[0]).toContain("page=1");
  });
});

describe("audit formatting", () => {
  it("formats typed values with the active locale and zone", () => {
    const format = (value: unknown, type = "TextField") =>
      auditValue(value, type, "pt-BR", "America/Sao_Paulo", t);
    for (const empty of [null, undefined, ""])
      expect(format(empty)).toBe("Not recorded");
    expect(format(true)).toBe("Yes");
    expect(format(false)).toBe("No");
    expect(format("2026-12-01T12:00:00Z", "DateTimeField")).toContain("09:00");
    expect(format("2026-12-01", "DateField")).toContain("2026");
    expect(format("08:30:00", "TimeField")).toContain("8:30");
    expect(format(60, "DurationField")).toContain("60 segundos");
    expect(format("1.25", "DecimalField")).toBe("1,25");
    expect(format(1000)).toBe("1.000");
    expect(format({ x: 2 })).toContain('"x": 2');
    expect(format("Text")).toBe("Text");
    expect(auditSource("api", t)).toBe("API");
    expect(auditSource("web", t)).toBe("Web interface");
    expect(auditSource("unknown", t)).toBe("System");
  });
});

import { shallowMount } from "@vue/test-utils";
import WorkspaceSidebar from "../app/components/workspace/WorkspaceSidebar.vue";
import WorkspaceShell from "../app/components/workspace/WorkspaceShell.vue";

describe("audit administration navigation", () => {
  const workspace = { resources: [], groups: [], can_administer: true };
  it("offers the audit link only to administrators and closes the mobile menu", async () => {
    const wrapper = mount(WorkspaceSidebar, {
      props: {
        workspace,
        active: "audit",
        username: "Admin",
        sandbox: false,
        open: true,
        busy: false,
        t,
      },
    });
    wrappers.push(wrapper);
    const link = wrapper.get('a[href="#/audit"]');
    expect(link.attributes("aria-current")).toBe("page");
    expect(link.get('[data-icon="audit"]').attributes("aria-hidden")).toBe(
      "true",
    );
    await link.trigger("click");
    expect(wrapper.emitted("close")).toHaveLength(1);
    await wrapper.setProps({
      workspace: { ...workspace, can_administer: false },
    });
    expect(wrapper.find('a[href="#/audit"]').exists()).toBe(false);
  });
  it("routes administrators to the audit component with locale and child context", async () => {
    const request = vi.fn().mockResolvedValue(workspace);
    const wrapper = shallowMount(WorkspaceShell, {
      props: {
        session: {
          username: "Admin",
          language: "pt-BR",
          time_zone: "America/Sao_Paulo",
          sandbox: false,
        } as any,
        data: null,
        request,
        t,
        busy: false,
        route: { parts: ["audit"], query: new URLSearchParams() },
      },
      global: { stubs: { AsyncState: { template: "<slot />" } } },
    });
    wrappers.push(wrapper);
    await flushPromises();
    expect(wrapper.findComponent(AuditWorkspace).exists()).toBe(true);
    expect(wrapper.findComponent(AuditWorkspace).props("language")).toBe(
      "pt-BR",
    );
    expect(wrapper.text()).toContain("Audit trail");
    request.mockResolvedValue({ ...workspace, can_administer: false });
    await wrapper.setProps({
      session: {
        username: "Admin",
        language: "en",
        time_zone: "UTC",
        sandbox: false,
      } as any,
    });
    await flushPromises();
    expect(wrapper.findComponent(AuditWorkspace).exists()).toBe(false);
  });
});
