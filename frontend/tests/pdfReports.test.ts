import { describe, it, expect, vi, afterEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { ApiError } from "../app/lib/workspace";
import PdfReports from "../app/components/workspace/PdfReports.vue";
const t = (key: string) => key;
const initial = {
  languages: [
    { code: "en-us", label: "English (US)" },
    { code: "pt-br", label: "Português" },
    { code: "ja", label: "Japanese" },
  ],
  enabled: true,
  today: "2026-11-30",
  reports: [],
};
const record = { id: "a", days: 7, end_date: "2026-11-30", status: "ready" };
afterEach(() => vi.useRealTimers());
function mountReport(request: any, childId = "1") {
  return mount(PdfReports, { props: { request, t, childId, language: "en" } });
}
describe("PDF reports", () => {
  it("uses header context, requests selected period and offers protected downloads", async () => {
    const request = vi.fn().mockResolvedValue(initial);
    const wrapper = mountReport(request);
    await flushPromises();
    expect(wrapper.find("input[type=date]").element.value).toBe(initial.today);
    await wrapper.find('input[value="90"]').setValue();
    await wrapper.find("input[type=date]").setValue("2026-11-29");
    request
      .mockResolvedValueOnce(record)
      .mockResolvedValueOnce({ ...initial, reports: [record] });
    await wrapper.find("form").trigger("submit");
    await flushPromises();
    expect(request).toHaveBeenCalledWith("pdf-reports", {
      child_id: 1,
      days: 90,
      end_date: "2026-11-29",
      language: "en-us",
      theme: "current",
    });
    expect(wrapper.get("a").attributes("href")).toBe(
      "/api/v2/pdf-reports/a/download/",
    );
    expect(wrapper.text()).toContain("7 days ending");
    wrapper.unmount();
  });
  it("handles no child, disabled generation, errors and changed child", async () => {
    const request = vi.fn().mockResolvedValue(initial);
    const wrapper = mountReport(request, "");
    await flushPromises();
    expect(request).not.toHaveBeenCalled();
    expect(wrapper.text()).toContain("Select a child");
    await wrapper.setProps({ childId: "2" });
    await flushPromises();
    request.mockRejectedValueOnce(
      new ApiError(400, { __all__: ["No usable records"] }),
    );
    await wrapper.find("form").trigger("submit");
    await flushPromises();
    expect(wrapper.get("[role=alert]").text()).toBe("No usable records");
    request.mockRejectedValueOnce("offline");
    await wrapper.find("form").trigger("submit");
    await flushPromises();
    expect(wrapper.text()).toContain("Unable to generate");
    request.mockResolvedValue({
      ...initial,
      enabled: false,
      reports: [record],
    });
    await wrapper.setProps({ childId: "3" });
    await flushPromises();
    expect(wrapper.find("form").exists()).toBe(false);
    expect(wrapper.find("a").exists()).toBe(true);
    wrapper.unmount();
  });
  it("polls active reports and stops polling on completion and unmount", async () => {
    vi.useFakeTimers();
    const request = vi.fn().mockResolvedValue({
      ...initial,
      reports: [{ ...record, status: "queued" }],
    });
    const wrapper = mountReport(request);
    await flushPromises();
    request.mockResolvedValue({ ...initial, reports: [record] });
    await vi.advanceTimersByTimeAsync(5000);
    await flushPromises();
    expect(request).toHaveBeenCalledTimes(2);
    await vi.advanceTimersByTimeAsync(5000);
    expect(request).toHaveBeenCalledTimes(2);
    wrapper.unmount();
  });
  it("blocks duplicate submits and ignores stale completion after changing child", async () => {
    let resolve: (value: unknown) => void = () => {};
    const request = vi.fn().mockResolvedValue(initial);
    const wrapper = mountReport(request);
    await flushPromises();
    request.mockReturnValueOnce(
      new Promise((r) => {
        resolve = r;
      }),
    );
    await wrapper.find("form").trigger("submit");
    await wrapper.find("form").trigger("submit");
    expect(request).toHaveBeenCalledTimes(2);
    await wrapper.setProps({ childId: "2" });
    await flushPromises();
    resolve(record);
    await flushPromises();
    expect(request).toHaveBeenCalledTimes(3);
    await wrapper.find("input[type=date]").setValue("");
    await wrapper.find("form").trigger("submit");
    expect(request).toHaveBeenCalledTimes(3);
    wrapper.unmount();
  });
});

it("defaults to Portuguese and lets the person request English independently", async () => {
  const request = vi.fn().mockResolvedValue(initial);
  const wrapper = mount(PdfReports, {
    props: { request, t, childId: "1", language: "pt-BR" },
  });
  await flushPromises();
  expect(wrapper.find("select").element.value).toBe("pt-br");
  await wrapper.find("select").setValue("en-us");
  await wrapper.find("form").trigger("submit");
  await flushPromises();
  expect(request).toHaveBeenCalledWith(
    "pdf-reports",
    expect.objectContaining({ language: "en-us" }),
  );
  wrapper.unmount();
});

it("selects the keepsake theme and annual period and shows the saved theme", async () => {
  const request = vi.fn().mockResolvedValue(initial);
  const wrapper = mountReport(request);
  await flushPromises();
  for (const theme of ["blue", "pink"]) {
    await wrapper.get(`input[value="${theme}"]`).setValue();
    await wrapper.get('input[value="365"]').setValue();
    request.mockResolvedValueOnce(record).mockResolvedValueOnce({
      ...initial,
      reports: [{ ...record, theme, days: 365 }],
    });
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(request).toHaveBeenCalledWith(
      "pdf-reports",
      expect.objectContaining({ theme, days: 365 }),
    );
    expect(wrapper.get(".report-theme").text()).toContain(
      theme === "blue" ? "Blue keepsake" : "Pink keepsake",
    );
  }
  expect(wrapper.find('input[value="180"]').exists()).toBe(true);
  wrapper.unmount();
});
