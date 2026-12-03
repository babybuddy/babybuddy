import { afterEach, describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import CredentialPanel from "../app/components/workspace/CredentialPanel.vue";
import { ApiError } from "../app/lib/workspace";
const app = {
  id: 1,
  name: "Phone",
  created_at: "2026-12-01T12:00:00Z",
  last_used_at: null,
  revoked_at: null,
};
const pairing = { app, key: "fixture-token", qr: "data:image/svg+xml,fixture" };
const wrappers: ReturnType<typeof mount>[] = [];
function render(request: any) {
  const wrapper = mount(CredentialPanel, {
    props: { request, t: (s: string) => s, language: "en-US", timeZone: "UTC" },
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
  vi.restoreAllMocks();
});
describe("connected apps", () => {
  it("loads, creates, copies and hides one-time credentials", async () => {
    const request = vi
      .fn()
      .mockResolvedValueOnce([])
      .mockResolvedValueOnce(pairing);
    const wrapper = render(request);
    expect(wrapper.text()).toContain("Loading");
    await flushPromises();
    expect(wrapper.text()).toContain("No connected apps yet.");
    expect(button(wrapper, "Connect app").attributes("disabled")).toBeDefined();
    await wrapper.get("input").setValue("Phone");
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(request).toHaveBeenLastCalledWith("connected-apps", {
      name: "Phone",
    });
    expect(wrapper.get("input[readonly]").element.value).toBe("fixture-token");
    expect(wrapper.get("img").attributes("src")).toBe(pairing.qr);
    const copy = vi.spyOn(navigator.clipboard, "writeText").mockResolvedValue();
    await button(wrapper, "Copy token").trigger("click");
    await flushPromises();
    expect(copy).toHaveBeenCalledWith("fixture-token");
    expect(wrapper.text()).toContain("Token copied.");
    copy.mockRejectedValueOnce(new Error("denied"));
    await button(wrapper, "Copy token").trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("Select the token");
    await button(wrapper, "Hide").trigger("click");
    expect(wrapper.find("input[readonly]").exists()).toBe(false);
    expect(wrapper.find("img").exists()).toBe(false);
    expect(wrapper.text()).toContain("Not used yet");
  });
  it("renames, confirms replacement and revokes only the selected app", async () => {
    const request = vi
      .fn()
      .mockResolvedValueOnce([
        app,
        { ...app, id: 2, name: "Tablet", last_used_at: app.created_at },
      ]);
    const wrapper = render(request);
    await flushPromises();
    await button(wrapper, "Rename").trigger("click");
    expect(wrapper.get("input").element.value).toBe("Phone");
    await button(wrapper, "Cancel").trigger("click");
    await button(wrapper, "Replace token").trigger("click");
    expect(wrapper.text()).toContain("Replace the token for Phone?");
    await button(wrapper, "Cancel").trigger("click");
    expect(request).toHaveBeenCalledTimes(1);
    await button(wrapper, "Replace token").trigger("click");
    request.mockResolvedValueOnce(pairing);
    await button(wrapper, "Confirm").trigger("click");
    await flushPromises();
    expect(request).toHaveBeenLastCalledWith("connected-apps/1/replace", {});
    await button(wrapper, "Rename").trigger("click");
    await wrapper.get("form input").setValue("New phone");
    request.mockResolvedValueOnce({ ...app, name: "New phone" });
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(request).toHaveBeenLastCalledWith("connected-apps/1/rename", {
      name: "New phone",
    });
    expect(
      wrapper.findAll("h3").filter((h) => h.text() === "New phone"),
    ).toHaveLength(2);
    await button(wrapper, "Revoke access").trigger("click");
    expect(wrapper.text()).toContain("Revoke access for New phone?");
    request.mockResolvedValueOnce({
      ...app,
      name: "New phone",
      revoked_at: app.created_at,
    });
    await button(wrapper, "Confirm").trigger("click");
    await flushPromises();
    expect(request).toHaveBeenLastCalledWith("connected-apps/1/revoke", {});
    expect(wrapper.text()).toContain("Revoked");
    expect(wrapper.text()).toContain("Tablet");
    expect(wrapper.find("img").exists()).toBe(false);
    expect(
      wrapper.findAll("button").filter((b) => b.text() === "Revoke access"),
    ).toHaveLength(1);
  });
  it("retries list failures and displays validation and mutation errors", async () => {
    const request = vi.fn().mockRejectedValueOnce(new Error("offline"));
    const wrapper = render(request);
    await flushPromises();
    expect(wrapper.text()).toContain("Unable to load data.");
    request.mockResolvedValueOnce([]);
    await button(wrapper, "Retry").trigger("click");
    await flushPromises();
    await wrapper.get("input").setValue("Phone");
    request.mockRejectedValueOnce(
      new ApiError(422, { name: ["Invalid name"] }),
    );
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(wrapper.text()).toContain("Invalid name");
    request.mockResolvedValueOnce(pairing);
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    await button(wrapper, "Revoke access").trigger("click");
    request.mockRejectedValueOnce(new Error("offline"));
    await button(wrapper, "Confirm").trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("Unable to save.");
    expect(button(wrapper, "Confirm").exists()).toBe(true);
    expect(wrapper.text()).not.toContain("Revoked");
  });
});
