import { describe, expect, it, vi } from "vitest";
import { useCare } from "../app/composables/useCare";

const session = {
  username: "local",
  csrf_token: "csrf-test",
  language: "pt-BR",
  time_zone: "UTC",
  sandbox: true,
  messages: { Overview: "Translated" },
};
const data = {
  children: [],
  records: [],
  categories: [],
  total: 0,
  truncated: false,
  server_now: "2026-11-29T12:00:00Z",
};
const response = (value: object) => ({
  ok: true,
  json: async () => structuredClone(value),
});

describe("dashboard session client", () => {
  it("loads session then data and translates with a safe fallback", async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(response(session))
      .mockResolvedValueOnce(response(data));
    const care = useCare(fetcher);
    expect(care.t("Unknown")).toBe("Unknown");
    await care.load();
    expect(care.data.value).toEqual(data);
    expect(care.t("Overview")).toBe("Translated");
    expect(care.t("Unknown")).toBe("Unknown");
    expect(care.busy.value).toBe(false);
    expect(fetcher.mock.calls[1]![1].headers["X-CSRFToken"]).toBe("csrf-test");
  });
  it("does not fetch protected data for an anonymous user", async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValue(response({ ...session, username: null }));
    const care = useCare(fetcher);
    await care.load();
    expect(fetcher).toHaveBeenCalledTimes(1);
    expect(care.data.value).toBeNull();
  });
  it("handles initial, server and expired-session errors", async () => {
    const fetcher = vi.fn().mockRejectedValueOnce(new Error("network"));
    const care = useCare(fetcher);
    await care.load();
    expect(care.error.value).toContain("Unable to load");
    fetcher.mockResolvedValueOnce(response(session)).mockResolvedValueOnce({
      ok: false,
      status: 401,
      json: async () => ({}),
    });
    await care.load();
    expect(care.session.value!.username).toBeNull();
    fetcher.mockResolvedValueOnce({
      ok: false,
      status: 503,
      json: async () => {
        throw new Error("invalid json");
      },
    });
    await care.load();
    expect(care.error.value).toContain("Unable to load");
  });
  it("signs in and out with CSRF and clears private data", async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(response(session))
      .mockResolvedValueOnce(response(session))
      .mockResolvedValueOnce(response(data))
      .mockResolvedValueOnce(response({ ...session, username: null }));
    const care = useCare(fetcher);
    await care.signIn("local", "password");
    expect(JSON.parse(fetcher.mock.calls[0]![1].body)).toEqual({
      username: "local",
      password: "password",
    });
    await care.signOut();
    expect(care.data.value).toBeNull();
    expect(fetcher.mock.calls[3]![1].method).toBe("POST");
    expect(fetcher.mock.calls[3]![1].headers["X-CSRFToken"]).toBe("csrf-test");
  });
  it("reports login and logout failures without leaking credentials", async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValue({ ok: false, status: 403, json: async () => ({}) });
    const care = useCare(fetcher);
    await care.signIn("private", "secret");
    expect(care.error.value).toBe("Unable to sign in. Check your credentials.");
    await care.signOut();
    expect(care.error.value).toContain("Unable to load");
    expect(care.busy.value).toBe(false);
  });
});

it("sends multipart uploads without overriding content type and retains field errors", async () => {
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce({
      ok: false,
      status: 422,
      json: async () => ({ errors: { name: ["Required"] } }),
    })
    .mockResolvedValueOnce(response({ id: 1 }));
  const care = useCare(fetcher);
  await expect(
    care.request("workspace/account/profile", {}),
  ).rejects.toMatchObject({ fields: { name: ["Required"] } });
  const body = new FormData();
  body.append("values", "{}");
  await care.request("workspace/resources/weight?child_id=1", body);
  expect(fetcher.mock.calls[1]![0]).toBe(
    "/api/v2/workspace/resources/weight/?child_id=1",
  );
  expect(fetcher.mock.calls[1]![1].headers["Content-Type"]).toBeUndefined();
  expect(fetcher.mock.calls[1]![1].body).toBe(body);
});
