import { describe, it, expect } from "vitest";
import { mount } from "@vue/test-utils";
import FoodPortions from "../app/components/workspace/FoodPortions.vue";
import { fieldDisplay } from "../app/lib/workspace";
import type { FormField } from "../app/lib/workspace";
const field = {
  quick_options: ["Apple"],
  name: "food_entries",
  label: "Foods",
  type: "foods",
  disabled: false,
  required: false,
  help: "",
  value: "[]",
  options: [
    { value: "ml", label: "mL" },
    { value: "g", label: "g" },
  ],
  suggestions: [{ name: "Apple", color: "" }],
  file_url: null,
  max_length: null,
  step: "any",
} as FormField;
const t = (s: string) => s;
describe("food portions", () => {
  it("searches substrings, limits favorites, and supports keyboard selection", async () => {
    const names = ["Maçã", "Mamão", "Banana", "Pera", "Iogurte", "Abacate"];
    const wrapper = mount(FoodPortions, {
      props: {
        field: {
          ...field,
          quick_options: names,
          suggestions: names.map((name) => ({ name, color: "" })),
        },
        modelValue: "[]",
        t,
      },
    });
    expect(wrapper.findAll(".food-suggestions button")).toHaveLength(5);
    const input = wrapper.get('input[role="combobox"]');
    await input.trigger("focus");
    await input.setValue("ma");
    expect(
      wrapper.findAll('[role="option"]').map((item) => item.text()),
    ).toEqual(["Maçã", "Mamão"]);
    expect(
      wrapper
        .findAll("button")
        .find((button) => button.text() === "Add food")!
        .attributes("disabled"),
    ).toBeDefined();
    await input.trigger("keydown", { key: "ArrowDown" });
    await input.trigger("keydown", { key: "ArrowUp" });
    await input.trigger("keydown", { key: "Enter" });
    expect(
      JSON.parse(wrapper.emitted("update:modelValue")!.at(-1)![0] as string)[0]
        .name,
    ).toBe("Maçã");
    await input.setValue("maca");
    expect(wrapper.findAll('[role="option"]')).toHaveLength(1);
    await wrapper.get('[role="option"]').trigger("click");
    await input.setValue("Caju");
    expect(wrapper.text()).toContain("No food found");
    expect(
      wrapper
        .findAll("button")
        .find((button) => button.text() === "Add food")!
        .attributes("disabled"),
    ).toBeUndefined();
    await input.trigger("keydown", { key: "Escape" });
    expect(wrapper.find('[role="listbox"]').exists()).toBe(false);
    await input.trigger("blur");
    wrapper.unmount();
  });
  it("formats saved portions without exposing serialized data", () => {
    expect(
      fieldDisplay(
        field,
        '[{"name":"Apple","amount":80,"unit":"g"},{"name":"Pear","amount":"","unit":"g"}]',
        t,
        "en",
      ),
    ).toBe("Apple: 80 g; Pear");
    expect(
      fieldDisplay(
        field,
        '[{"name":"Apple","amount":80,"unit":"g","rating":5}]',
        t,
        "en",
      ),
    ).toBe("Apple: 80 g · Rating: 5/5");
    expect(fieldDisplay(field, "bad", t, "en")).toBe("");
    expect(fieldDisplay(field, "{}", t, "en")).toBe("");
    expect(fieldDisplay(field, null, t, "en")).toBe("");
    expect(
      fieldDisplay(
        field,
        '[{"name":"Yogurt","amount":0.12,"unit":"l"}]',
        t,
        "pt-BR",
      ),
    ).toBe("Yogurt: 0,12 l");
  });
  it("adds previous foods and edits individual amount and unit", async () => {
    const wrapper = mount(FoodPortions, {
      props: { field, modelValue: "[]", t },
    });
    await wrapper
      .findAll("button")
      .find((button) => button.text().includes("Apple"))!
      .trigger("click");
    const value = wrapper.emitted("update:modelValue")!.at(-1)![0] as string;
    expect(JSON.parse(value)).toEqual([
      { name: "Apple", amount: "", unit: "g" },
    ]);
    await wrapper.setProps({ modelValue: value });
    await wrapper.get('input[type="number"]').setValue("120");
    const amount = wrapper.emitted("update:modelValue")!.at(-1)![0] as string;
    await wrapper.setProps({ modelValue: amount });
    await wrapper.get("select").setValue("ml");
    expect(
      JSON.parse(wrapper.emitted("update:modelValue")!.at(-1)![0] as string)[0],
    ).toMatchObject({ amount: "120", unit: "ml" });
    await wrapper.get('input[type="radio"][value="4"]').setValue(true);
    const rated = wrapper.emitted("update:modelValue")!.at(-1)![0] as string;
    expect(JSON.parse(rated)[0].rating).toBe(4);
    await wrapper.setProps({ modelValue: rated });
    await wrapper
      .findAll("button")
      .find((button) => button.text() === "Clear rating")!
      .trigger("click");
    expect(
      JSON.parse(wrapper.emitted("update:modelValue")!.at(-1)![0] as string)[0]
        .rating,
    ).toBeNull();
    await wrapper
      .get('button[aria-label="Remove food: Apple"]')
      .trigger("click");
    expect(wrapper.emitted("update:modelValue")!.at(-1)![0]).toBe("[]");
    wrapper.unmount();
  });
  it("handles invalid state, duplicate names, limits and available default units", async () => {
    const wrapper = mount(FoodPortions, {
      props: { field: { ...field, options: [] }, modelValue: "bad", t },
    });
    await wrapper.get("input").trigger("keydown", { key: "Enter" });
    expect(wrapper.emitted("update:modelValue")).toBeUndefined();
    await wrapper.setProps({ modelValue: "{}" });
    await wrapper.get("input").setValue("Pear");
    await wrapper.get("input").trigger("keydown", { key: "Enter" });
    expect(
      JSON.parse(wrapper.emitted("update:modelValue")!.at(-1)![0] as string)[0]
        .unit,
    ).toBe("");
    await wrapper.setProps({
      modelValue: '[{"name":"Pear","amount":"","unit":"g"}]',
    });
    await wrapper.get('input[type="text"]').setValue(" pear ");
    expect(wrapper.findAll("button")[0].attributes("disabled")).toBeDefined();
    await wrapper
      .get('input[type="text"]')
      .trigger("keydown", { key: "Enter" });
    await wrapper.setProps({
      field: { ...field, options: [{ value: "ml", label: "mL" }] },
      modelValue: "",
    });
    await wrapper.get('input[type="text"]').setValue("Milk");
    await wrapper
      .get('input[type="text"]')
      .trigger("keydown", { key: "Enter" });
    expect(
      JSON.parse(wrapper.emitted("update:modelValue")!.at(-1)![0] as string)[0]
        .unit,
    ).toBe("ml");
    await wrapper.setProps({
      modelValue: JSON.stringify(
        Array.from({ length: 50 }, (_, i) => ({
          name: String(i),
          amount: "",
          unit: "g",
        })),
      ),
    });
    await wrapper.get('input[type="text"]').setValue("Extra");
    await wrapper
      .get('input[type="text"]')
      .trigger("keydown", { key: "Enter" });
    expect(wrapper.findAll("button")[0].attributes("disabled")).toBeDefined();
    wrapper.unmount();
  });
});
