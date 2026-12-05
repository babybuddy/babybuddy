import { describe, it, expect } from "vitest";
import { mount } from "@vue/test-utils";
import MultiChoice from "../app/components/workspace/MultiChoice.vue";
import FormField from "../app/components/workspace/FormField.vue";
import TagPicker from "../app/components/workspace/TagPicker.vue";
import type { FormField as Field } from "../app/lib/workspace";
const t = (s: string) => (s === "General tags" ? "Etiquetas gerais" : s);
const field: Field = {
  name: "form_types",
  label: "Use in forms",
  type: "multi-choice",
  required: false,
  disabled: false,
  help: "",
  value: "",
  options: [
    { value: "*", label: "All forms" },
    { value: "feeding", label: "Feedings" },
    { value: "note", label: "Notes" },
  ],
  file_url: null,
  max_length: null,
  step: "any",
};
describe("tag category controls", () => {
  it("selects multiple scopes, removes scopes and returns to all forms", async () => {
    const wrapper = mount(MultiChoice, { props: { field, modelValue: null } });
    expect(wrapper.get('button[aria-pressed="true"]').text()).toBe("All forms");
    await wrapper.findAll("button")[1]!.trigger("click");
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual(["feeding"]);
    await wrapper.setProps({ modelValue: "feeding" });
    await wrapper.findAll("button")[2]!.trigger("click");
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual([
      "feeding,note",
    ]);
    await wrapper.setProps({ modelValue: "feeding,note" });
    await wrapper.findAll("button")[1]!.trigger("click");
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual(["note"]);
    await wrapper.findAll("button")[0]!.trigger("click");
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual([""]);
    await wrapper.setProps({ field: { ...field, disabled: true } });
    expect(
      wrapper
        .findAll("button")
        .every((b) => b.attributes("disabled") !== undefined),
    ).toBe(true);
    wrapper.unmount();
  });
  it("passes scope edits through the reusable form field", async () => {
    const wrapper = mount(FormField, { props: { field, modelValue: "", t } });
    await wrapper.findAll("button")[1]!.trigger("click");
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual(["feeding"]);
    wrapper.unmount();
  });
  it("groups suggestions and keeps selected tags visible outside the current scope", async () => {
    const wrapper = mount(TagPicker, {
      props: {
        field: {
          ...field,
          name: "tags",
          type: "tags",
          suggestions: [
            {
              name: "Bottle",
              color: "#123456",
              category: "Feeding",
              category_id: 1,
            },
            {
              name: "Milk",
              color: "#123456",
              category: "Feeding",
              category_id: 1,
            },
            { name: "General", color: "#123456" },
          ],
        },
        modelValue: "Outside",
        t,
      },
    });
    expect(wrapper.text()).toContain("Feeding");
    expect(wrapper.text()).toContain("Etiquetas gerais");
    expect(wrapper.get('[aria-label="Remove tag: Outside"]').exists()).toBe(
      true,
    );
    await wrapper.get('[aria-label="Add tag: Milk"]').trigger("click");
    expect(wrapper.emitted("update:modelValue")?.at(-1)?.[0]).toContain("Milk");
    wrapper.unmount();
  });
});
