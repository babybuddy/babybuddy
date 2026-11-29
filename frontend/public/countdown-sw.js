/* No authenticated responses are cached. Notifications contain no child data. */
self.addEventListener("push", (event) => {
  const payload = event.data?.json();
  if (
    !payload ||
    !Number.isInteger(payload.activity_id) ||
    payload.activity_id <= 0
  )
    return;
  event.waitUntil(
    self.registration.showNotification(payload.title, {
      body: payload.body,
      tag: "countdown:" + payload.activity_id,
      data: { activity_id: payload.activity_id },
    }),
  );
});
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const id = event.notification.data?.activity_id;
  if (!Number.isInteger(id) || id <= 0) return;
  const url = new URL("./", self.registration.scope);
  url.hash = "/countdowns?activity=" + id;
  event.waitUntil(self.clients.openWindow(url.href));
});
