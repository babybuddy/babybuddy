import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import ActivityIcon from "../app/components/ActivityIcon.vue";
import WorkspaceSidebar from "../app/components/workspace/WorkspaceSidebar.vue";

describe("incident navigation", () => {
  it("uses dedicated decorative icons", () => {
    for (const kind of ["incidents", "incident-types"]) {
      const wrapper = mount(ActivityIcon, { props: { kind, size: 24 } });
      expect(wrapper.attributes("data-icon")).toBe(kind);
      expect(wrapper.attributes("aria-hidden")).toBe("true");
      expect(wrapper.attributes("style")).toContain("width: 24px");
    }
  });
  it("shows authorized incident resources in the shared navigation", async () => {
    const props = {
      workspace: {
        resources: [
          {
            kind: "incidents",
            group: "incidents",
            label: "Incidents",
            can_view: true,
            can_add: true,
            can_change: true,
            can_delete: true,
          },
        ],
        groups: [
          { id: "incidents", label: "Intercorrências" },
          { id: "reports", label: "Reports" },
          { id: "calendar", label: "Calendar" },
        ],
        can_custom_activities: true,
        can_administer: false,
      },
      active: "incidents",
      username: "preview",
      sandbox: true,
      open: false,
      busy: false,
      t: (key: string) => key,
    };
    const wrapper = mount(WorkspaceSidebar, { props });
    const link = wrapper.get('a[href="#/incidents"]');
    expect(link.text()).toBe("Intercorrências");
    expect(link.attributes("aria-current")).toBe("page");
    expect(link.find("svg").exists()).toBe(true);
    await wrapper.get('a[href="#/custom-activities"]').trigger("click");
    expect(wrapper.emitted("close")).toHaveLength(1);
    const hidden = mount(WorkspaceSidebar, {
      props: { ...props, workspace: { ...props.workspace, resources: [] } },
    });
    expect(hidden.find('a[href="#/incidents"]').exists()).toBe(false);
  });
});
