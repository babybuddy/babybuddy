import { useMutation } from "./useMutation";
import { entryPath, type Request, type Translate } from "../lib/workspace";
export function useQuickTimer(request: Request, t: Translate) {
  const mutation = useMutation(t);
  async function start(childId: string) {
    await mutation.run(async () => {
      const saved = await request<{ id: number }>("workspace/timers/start", {
        child_id: childId ? Number(childId) : null,
      });
      location.hash = entryPath("timers", saved.id);
    });
  }
  return { ...mutation, start };
}
