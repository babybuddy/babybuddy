import { expect, it, vi } from "vitest";
import { mount } from "@vue/test-utils";
import LanguageSelect from "../app/components/workspace/LanguageSelect.vue";
import ActivityIcon from "../app/components/ActivityIcon.vue";
import { useCare } from "../app/composables/useCare";
const session = {
  username: null,
  language: "en-us",
  csrf_token: "token",
  messages: {},
  languages: [
    { code: "en-us", label: "English" },
    { code: "pt-br", label: "Português" },
  ],
};
const response = (data: object) => ({ ok: true, json: async () => data });
it("selects a configured language and disables repeated input", async () => {
  const w = mount(LanguageSelect, {
    props: {
      language: "en-us",
      languages: session.languages,
      busy: false,
      t: (s: string) => s,
    },
  });
  expect(w.get("select").element.value).toBe("en-us");
  await w.get("select").setValue("pt-br");
  expect(w.emitted("change")).toEqual([["pt-br"]]);
  await w.setProps({ busy: true });
  expect(w.get("select").attributes("disabled")).toBeDefined();
  w.unmount();
});
it("changes translated session, preserves old language on failure and guards requests", async () => {
  const fetcher = vi.fn().mockResolvedValue(response(session));
  const care = useCare(fetcher);
  await care.changeLanguage("pt-br");
  expect(fetcher).not.toHaveBeenCalled();
  await care.load();
  care.busy.value = true;
  await care.changeLanguage("pt-br");
  expect(fetcher).toHaveBeenCalledTimes(1);
  care.busy.value = false;
  fetcher.mockResolvedValue(
    response({
      ...session,
      language: "pt-br",
      messages: { Language: "Idioma" },
    }),
  );
  await care.changeLanguage("pt-br");
  expect(care.t("Language")).toBe("Idioma");
  expect(fetcher.mock.lastCall![0]).toBe("/api/v2/session/language/");
  fetcher.mockRejectedValue(new Error("offline"));
  await care.changeLanguage("en-us");
  expect(care.session.value?.language).toBe("pt-br");
  expect(care.error.value).toContain("Unable to change");
  expect(care.busy.value).toBe(false);
  care.session.value!.username = "User";
  await care.changeLanguage("en-us");
  expect(fetcher).toHaveBeenCalledTimes(3);
});
it("keeps milestone icons visible beside long wrapping labels", () => {
  const w = mount(ActivityIcon, { props: { kind: "milestones", size: 19 } });
  expect(w.get('svg[data-icon="milestones"]').attributes("style")).toContain(
    "flex-shrink: 0",
  );
  expect(w.get("svg").attributes("aria-hidden")).toBe("true");
  expect(w.get("svg").attributes("width")).toBe("19");
  w.unmount();
});
