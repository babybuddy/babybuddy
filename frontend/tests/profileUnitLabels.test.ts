import { describe, it, expect } from "vitest";
import { mount } from "@vue/test-utils";
import DataForm from "../app/components/workspace/DataForm.vue";
import FormField from "../app/components/workspace/FormField.vue";
import type { FormField as Field } from "../app/lib/workspace";
const t = (text: string) => text;
const field = (name: string, type: string, value: string): Field => ({
  name,
  type,
  value,
  label: name,
  required: true,
  disabled: false,
  help: "",
  options: [],
  file_url: null,
  max_length: null,
  step: "any",
});

describe("profile unit labels", () => {
  it("shows the unit to the right of the numeric input with accessible association", async () => {
    const wrapper = mount(FormField, {
      props: {
        field: { ...field("weight", "number", "4000"), unit: "g" },
        modelValue: "4000",
        t,
      },
    });
    expect(wrapper.find("select").exists()).toBe(false);
    expect(
      wrapper.get(".field-input-with-unit").element.children[0]!.tagName,
    ).toBe("INPUT");
    expect(wrapper.get(".field-unit").text()).toBe("g");
    expect(wrapper.get("input").attributes("aria-describedby")).toContain(
      "unit-weight",
    );
    await wrapper.get("input").setValue("4500");
    expect(wrapper.emitted("update:modelValue")![0]).toEqual(["4500"]);
    await wrapper.setProps({
      field: {
        ...field("temperature", "number", "98.6"),
        unit: "°F",
        disabled: true,
      },
      modelValue: "98.6",
      errors: ["Invalid measurement"],
    });
    expect(wrapper.get(".field-unit").text()).toBe("°F");
    expect(wrapper.get("input").attributes("disabled")).toBeDefined();
    expect(wrapper.get("input").attributes("aria-invalid")).toBe("true");
    wrapper.unmount();
  });
  it("submits hidden unit metadata without a separate label or control", async () => {
    const wrapper = mount(DataForm, {
      props: {
        fields: [
          { ...field("weight", "number", "4000"), unit: "g" },
          field("unit", "hidden", "g"),
        ],
        busy: false,
        t,
      },
    });
    expect(wrapper.findAll("input")).toHaveLength(1);
    expect(wrapper.find("select").exists()).toBe(false);
    expect(wrapper.find("#label-unit").exists()).toBe(false);
    await wrapper.get("form").trigger("submit");
    expect(wrapper.emitted("submit")![0]![0]).toEqual({
      weight: "4000",
      unit: "g",
    });
    wrapper.unmount();
  });
});
