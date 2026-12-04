import { mount, flushPromises } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import AppUpdates from "../app/components/workspace/AppUpdates.vue";
const release = {
  id: 1,
  version_name: "3.2.0",
  version_code: 38,
  size: 1024,
  notes: "News",
  status: "draft",
  certificate_sha256: "a",
  sha256: "b",
};
const make = (
  request = vi.fn().mockResolvedValue({ releases: [release] }),
) => ({
  request,
  wrapper: mount(AppUpdates, { props: { request, t: (s: string) => s } }),
});
const choose = async (
  wrapper: ReturnType<typeof make>["wrapper"],
  file: File | null,
) => {
  const input = wrapper.get('input[type="file"]');
  Object.defineProperty(input.element, "files", {
    value: file ? [file] : [],
    configurable: true,
  });
  await input.trigger("change");
};
describe("app release administration", () => {
  it("loads drafts, publishes and withdraws with explicit actions", async () => {
    const { wrapper, request } = make();
    await flushPromises();
    expect(wrapper.text()).toContain("3.2.0");
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Publish")!
      .trigger("click");
    await flushPromises();
    expect(request).toHaveBeenCalledWith("app-releases/1/status", {
      status: "published",
    });
    request.mockResolvedValue({
      releases: [{ ...release, status: "published" }],
    });
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Refresh")!
      .trigger("click");
    await flushPromises();
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Withdraw")!
      .trigger("click");
    await flushPromises();
    expect(request).toHaveBeenCalledWith("app-releases/1/status", {
      status: "withdrawn",
    });
    request.mockResolvedValue({
      releases: [{ ...release, status: "withdrawn" }],
    });
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Refresh")!
      .trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("Withdrawn");
  });
  it("uploads multipart notes and resets the form", async () => {
    const { wrapper, request } = make();
    await flushPromises();
    await wrapper.get("textarea").setValue("Release notes");
    await choose(wrapper, new File(["apk"], "app.apk"));
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    const form = request.mock.calls.find(
      (c) => c[1] instanceof FormData,
    )![1] as FormData;
    expect(form.get("notes")).toBe("Release notes");
    expect((form.get("apk") as File).name).toBe("app.apk");
    expect((wrapper.get("textarea").element as HTMLTextAreaElement).value).toBe(
      "",
    );
  });
  it("rejects empty, oversized and non-APK inputs", async () => {
    const { wrapper, request } = make();
    await flushPromises();
    const large = new File(["apk"], "large.apk");
    Object.defineProperty(large, "size", { value: 201 * 1024 * 1024 });
    for (const file of [
      new File(["a"], "x.txt"),
      new File([], "x.apk"),
      large,
    ]) {
      await choose(wrapper, file);
      expect(wrapper.text()).toContain("Select an APK up to 200 MB.");
      await wrapper.get("form").trigger("submit");
    }
    await choose(wrapper, null);
    expect(wrapper.find('[role="alert"]').exists()).toBe(false);
    expect(request).toHaveBeenCalledTimes(1);
  });
  it("shows empty and request failures without retrying writes", async () => {
    const request = vi.fn().mockRejectedValue(new Error());
    const { wrapper } = make(request);
    await flushPromises();
    expect(wrapper.text()).toContain("Unable to load data");
    request.mockResolvedValue({ releases: [] });
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Refresh")!
      .trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("No app releases yet");
    request.mockRejectedValue(new Error());
    await choose(wrapper, new File(["a"], "x.apk"));
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(wrapper.text()).toContain("Unable to upload APK");
    request.mockResolvedValue({ releases: [release] });
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Refresh")!
      .trigger("click");
    await flushPromises();
    request.mockRejectedValue(new Error());
    await wrapper
      .findAll("button")
      .find((b) => b.text() === "Publish")!
      .trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("Unable to publish or withdraw");
  });
});
