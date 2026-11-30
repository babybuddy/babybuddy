import { ref } from "vue";
import type { Dashboard, Session } from "../lib/types";
import { ApiError } from "../lib/workspace";

export function useCare(fetcher: typeof fetch = fetch) {
  const session = ref<Session | null>(null);
  const data = ref<Dashboard | null>(null);
  const busy = ref(false);
  const error = ref("");
  const t = (text: string) => session.value?.messages[text] ?? text;

  async function request<T>(
    path: string,
    payload?: object | FormData,
  ): Promise<T> {
    const [route, query] = path.split("?");
    const multipart = payload instanceof FormData;
    const response = await fetcher(
      `/api/v2/${route}/${query ? "?" + query : ""}`,
      {
        method: payload ? "POST" : "GET",
        credentials: "same-origin",
        headers: {
          ...(!multipart ? { "Content-Type": "application/json" } : {}),
          "Accept-Language": session.value?.language ?? navigator.language,
          "X-CSRFToken": session.value?.csrf_token ?? "",
        },
        ...(payload
          ? { body: multipart ? payload : JSON.stringify(payload) }
          : {}),
      },
    );
    if (!response.ok) {
      if (response.status === 401 && session.value) {
        session.value.username = null;
        data.value = null;
      }
      const body = await response.json().catch(() => ({}));
      throw new ApiError(response.status, body.errors ?? {});
    }
    return response.json();
  }

  async function load() {
    busy.value = true;
    error.value = "";
    try {
      session.value = await request<Session>("session");
      data.value = session.value.username
        ? await request<Dashboard>("dashboard")
        : null;
    } catch {
      error.value = "Unable to load data. Please try again.";
    } finally {
      busy.value = false;
    }
  }

  async function signIn(username: string, password: string) {
    busy.value = true;
    error.value = "";
    try {
      session.value = await request<Session>("session/login", {
        username,
        password,
      });
      session.value = await request<Session>("session");
      data.value = await request<Dashboard>("dashboard");
    } catch {
      error.value = "Unable to sign in. Check your credentials.";
    } finally {
      busy.value = false;
    }
  }

  async function changeLanguage(language: string) {
    if (busy.value || !session.value || session.value.username) return;
    busy.value = true;
    error.value = "";
    try {
      session.value = await request<Session>("session/language", { language });
    } catch {
      error.value = "Unable to change language. Please try again.";
    } finally {
      busy.value = false;
    }
  }

  async function signOut() {
    busy.value = true;
    error.value = "";
    try {
      session.value = await request<Session>("session/logout", {});
      data.value = null;
    } catch {
      error.value = "Unable to load data. Please try again.";
    } finally {
      busy.value = false;
    }
  }

  return {
    session,
    data,
    busy,
    error,
    t,
    load,
    signIn,
    signOut,
    request,
    changeLanguage,
  };
}
