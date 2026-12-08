import { ref } from "vue";
import { ApiError, type Translate } from "../lib/workspace";

export function useMutation(t: Translate) {
  const saving = ref(false),
    errors = ref<Record<string, string[]>>({}),
    saved = ref(false);
  async function run(
    action: () => Promise<unknown>,
    success?: () => Promise<unknown> | void,
  ) {
    if (saving.value) return;
    saving.value = true;
    errors.value = {};
    saved.value = false;
    try {
      await action();
      saved.value = true;
      await success?.();
    } catch (error) {
      errors.value =
        error instanceof ApiError && Object.keys(error.fields).length
          ? error.fields
          : {
              __all__: [
                t(
                  error instanceof ApiError && error.status === 403
                    ? "Permission denied."
                    : "Unable to save. Please try again.",
                ),
              ],
            };
    } finally {
      saving.value = false;
    }
  }
  return { saving, errors, saved, run };
}
