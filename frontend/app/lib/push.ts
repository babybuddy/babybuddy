import type { Request } from "./workspace";
export interface PushSettings {
  configured: boolean;
  public_key: string;
  devices: { id: number; active: boolean }[];
}
export function pushSupported() {
  return (
    typeof window !== "undefined" &&
    window.isSecureContext &&
    "serviceWorker" in navigator &&
    "PushManager" in window &&
    "Notification" in window
  );
}
export async function enablePush(request: Request, publicKey: string) {
  if (!pushSupported()) throw new Error("Push is unavailable");
  if ((await Notification.requestPermission()) !== "granted")
    throw new Error("Notification permission denied");
  const registration = await navigator.serviceWorker.register(
    new URL("countdown-sw.js", document.baseURI).pathname,
  );
  await navigator.serviceWorker.ready;
  const existing = await registration.pushManager.getSubscription();
  const subscription =
    existing ??
    (await registration.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: publicKey,
    }));
  const json = subscription.toJSON();
  return request<{ id: number; active: boolean }>("push/subscriptions", {
    endpoint: json.endpoint,
    keys: json.keys,
  });
}
