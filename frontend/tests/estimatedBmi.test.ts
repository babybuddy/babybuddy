import { it, expect, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import EstimatedBmi from "../app/components/workspace/EstimatedBmi.vue";
const t = (key: string) => key;
const figure = {
  data: [{ name: "BMI", x: ["2026-11-30"], y: [16] }],
  layout: {},
  reference_missing: false,
  reference_sex: "girl",
  corrected_age: true,
};
it("loads estimates and WHO curves, handles missing pairs and child context", async () => {
  const request = vi.fn().mockResolvedValue(figure);
  const wrapper = mount(EstimatedBmi, {
    props: { request, t, childId: "1", language: "en", refreshKey: 0 },
    global: { stubs: { DataSeriesReport: true } },
  });
  await flushPromises();
  expect(request).toHaveBeenCalledWith("measurements/growth/bmi?child_id=1");
  expect(
    wrapper.getComponent({ name: "DataSeriesReport" }).props("figure").data[0]
      .y,
  ).toEqual([16]);
  expect(wrapper.text()).toContain("girls, from the child profile");
  expect(wrapper.text()).toContain("corrected age");
  request.mockResolvedValue({ ...figure, data: [] });
  await wrapper.setProps({ childId: "2" });
  await flushPromises();
  expect(wrapper.text()).toContain("No records yet.");
  await wrapper.setProps({ childId: "" });
  await flushPromises();
  expect(wrapper.text()).toContain("Select a child");
  wrapper.unmount();
});
it("switches only among permitted measurement charts and explains missing profile data", async () => {
  const request = vi.fn().mockResolvedValue({
    ...figure,
    reference_missing: true,
    corrected_age: false,
  });
  const wrapper = mount(EstimatedBmi, {
    props: {
      request,
      t,
      childId: "1",
      language: "en",
      refreshKey: 0,
      kinds: ["weight", "height"],
    },
    global: { stubs: { DataSeriesReport: true } },
  });
  await flushPromises();
  expect(request).toHaveBeenCalledWith("measurements/growth/weight?child_id=1");
  expect(wrapper.text()).toContain("Choose boy or girl");
  request.mockResolvedValue({
    ...figure,
    reference_sex: "boy",
    corrected_age: false,
  });
  await wrapper.findAll("button")[1].trigger("click");
  await flushPromises();
  expect(request).toHaveBeenLastCalledWith(
    "measurements/growth/height?child_id=1",
  );
  expect(wrapper.text()).toContain("boys, from the child profile");
  request.mockResolvedValue({ ...figure, data: [] });
  await wrapper.setProps({ refreshKey: 1 });
  await flushPromises();
  expect(wrapper.text()).toContain("No records yet.");
  await wrapper.setProps({ kinds: [] });
  await flushPromises();
  expect(wrapper.text()).toBe("");
  wrapper.unmount();
});
