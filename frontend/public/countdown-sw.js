/* No authenticated responses are cached. */
self.addEventListener("push", (event) => {
  const payload = event.data?.json();
  if (!payload) return;
  const diaper =
    /^diaper:\d+:\d+$/.test(payload.key ?? "") &&
    Number.isInteger(payload.child_id) &&
    payload.child_id > 0;
  if (
    !diaper &&
    (!Number.isInteger(payload.activity_id) || payload.activity_id <= 0)
  )
    return;
  event.waitUntil(
    self.registration.showNotification(payload.title, {
      body: payload.body,
      tag: diaper ? payload.key : "countdown:" + payload.activity_id,
      data: diaper
        ? { child_id: payload.child_id }
        : { activity_id: payload.activity_id },
    }),
  );
});
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const id = event.notification.data?.activity_id;
  const child = event.notification.data?.child_id;
  const diaper = Number.isInteger(child) && child > 0;
  if (!diaper && (!Number.isInteger(id) || id <= 0)) return;
  const url = new URL("./", self.registration.scope);
  url.hash = diaper
    ? "/resources/changes?child_id=" + child
    : "/countdowns?activity=" + id;
  event.waitUntil(self.clients.openWindow(url.href));
});
