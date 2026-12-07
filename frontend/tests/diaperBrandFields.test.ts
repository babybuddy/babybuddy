import { expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import DataForm from "../app/components/workspace/DataForm.vue";
import DiaperBrandFields from "../app/components/workspace/DiaperBrandFields.vue";
import { isDiaperBrandField } from "../app/lib/diaperBrandFields";
const f = (name: string, value = "", options: any[] = []) => ({
  name,
  value,
  label: name,
  type: options.length ? "radio" : name.includes("_kg") ? "number" : "text",
  options,
  required: false,
  disabled: false,
  help: "",
  advanced: false,
  group: null,
  suggestions: [],
  quick_options: [],
});
const fields = [
  f("first_name", "Preview"),
  f("diaper_limit_mode", "default", [
    { value: "default", label: "Default" },
    { value: "custom", label: "Custom" },
  ]),
  f("diaper_brand"),
  f("diaper_size_01_min_kg"),
  f("diaper_size_01_max_kg", "5"),
];
it("identifies only brand preference fields", () => {
  for (const name of [
    "diaper_limit_mode",
    "diaper_brand",
    "diaper_size_07_max_kg",
    "diaper_size_01_min_kg",
  ])
    expect(isDiaperBrandField(name)).toBe(true);
  for (const name of [
    "diaper_interval_mode",
    "first_name",
    "diaper_size_08_max_kg",
    "diaper_size_01_invalid_kg",
  ])
    expect(isDiaperBrandField(name)).toBe(false);
});
it("shows custom fields, preserves typed values, exposes errors and submits reset", async () => {
  const wrapper = mount(DataForm, {
    props: { fields: fields as any, busy: false, t: (s: string) => s },
  });
  expect(wrapper.find("#field-diaper_brand").exists()).toBe(false);
  await wrapper.get('input[value="custom"]').setValue(true);
  expect(wrapper.findComponent(DiaperBrandFields).text()).toContain(
    "diaper_brand",
  );
  await wrapper.get("#field-diaper_brand").setValue("My package");
  await wrapper.get("#field-diaper_size_01_max_kg").setValue("6.5");
  await wrapper.setProps({
    errors: { diaper_size_01_max_kg: ["Invalid maximum"] },
  });
  expect(wrapper.text()).toContain("Invalid maximum");
  await wrapper.get("form").trigger("submit");
  expect(wrapper.emitted("submit")![0]![0]).toMatchObject({
    diaper_limit_mode: "custom",
    diaper_brand: "My package",
    diaper_size_01_max_kg: "6.5",
  });
  await wrapper.get('input[value="default"]').setValue(true);
  expect(wrapper.find("#field-diaper_brand").exists()).toBe(false);
  await wrapper.get('input[value="custom"]').setValue(true);
  expect(
    (wrapper.get("#field-diaper_brand").element as HTMLInputElement).value,
  ).toBe("My package");
  await wrapper.get('input[value="default"]').setValue(true);
  await wrapper.get("form").trigger("submit");
  expect(wrapper.emitted("submit")![1]![0]).toMatchObject({
    diaper_limit_mode: "default",
  });
  await wrapper.setProps({ busy: true });
  expect(wrapper.get("fieldset").attributes()).toHaveProperty("disabled");
});
