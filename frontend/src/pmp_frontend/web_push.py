"""Web Push in the browser (#171): the service worker that shows a push even
without an open tab, and this browser's subscription. The backend's API isn't
public (ADR 0006), so the subscription goes through this server."""

import json
from contextlib import suppress
from typing import Any

from fastapi import Response
from nicegui import app, ui

from pmp_frontend import api

# Set in the browser session once this browser gets pushes (logging out then
# removes its subscription).
PUSH_KEY = "web_push"

# Shows a push; never for the Chat open in a visible tab; a click opens the
# page (or focuses a tab of the site and goes there).
SERVICE_WORKER = """
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));
self.addEventListener("push", (event) => {
  let data = {};
  try {
    data = event.data ? event.data.json() : {};
  } catch (e) {}
  event.waitUntil((async () => {
    if (data.chat) {
      const open = await self.clients.matchAll({
        type: "window",
        includeUncontrolled: true,
      });
      const looking = open.some((tab) =>
        tab.visibilityState === "visible" && new URL(tab.url).pathname === data.url);
      if (looking) return;
    }
    const title = data.title || "Project Management Platform";
    await self.registration.showNotification(title, {
      body: data.body || "",
      tag: data.tag,
      icon: "/favicon.ico",
      data: { url: data.url || "/" },
    });
  })());
});
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = (event.notification.data && event.notification.data.url) || "/";
  event.waitUntil((async () => {
    const open = await self.clients.matchAll({
      type: "window",
      includeUncontrolled: true,
    });
    for (const tab of open) {
      if ("focus" in tab) {
        await tab.focus();
        if ("navigate" in tab) await tab.navigate(url);
        return;
      }
    }
    await self.clients.openWindow(url);
  })());
});
"""

# In every page: subscribe this browser (only once notifications are allowed),
# and the endpoint to remove when logging out. A key change (new VAPID keys)
# replaces the old subscription.
PAGE_SCRIPT = """<script>
window.pmpSubscribe = async function (key) {
  if (!("serviceWorker" in navigator) || !("PushManager" in window)) return null;
  if (!("Notification" in window) || Notification.permission !== "granted") return null;
  const registration = await navigator.serviceWorker.register("/sw.js");
  await navigator.serviceWorker.ready;
  const base64 = key.replace(/-/g, "+").replace(/_/g, "/");
  const padded = base64 + "===".slice((key.length + 3) % 4);
  const raw = atob(padded);
  const serverKey = Uint8Array.from(raw, (c) => c.charCodeAt(0));
  let subscription = await registration.pushManager.getSubscription();
  const current = subscription && subscription.options.applicationServerKey;
  if (current && String.fromCharCode(...new Uint8Array(current)) !== raw) {
    await subscription.unsubscribe();
    subscription = null;
  }
  if (!subscription) {
    subscription = await registration.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: serverKey,
    });
  }
  window.pmpPush = true;
  const found = subscription.toJSON();
  return { endpoint: found.endpoint, p256dh: found.keys.p256dh, auth: found.keys.auth };
};
window.pmpEndpoint = async function () {
  if (!("serviceWorker" in navigator)) return null;
  const registration = await navigator.serviceWorker.getRegistration("/");
  if (!registration) return null;
  const subscription = await registration.pushManager.getSubscription();
  return subscription ? subscription.endpoint : null;
};
</script>"""


def register() -> None:
    @app.get("/sw.js")
    def service_worker() -> Response:
        # Cloudflare and browsers must never keep an old one.
        return Response(
            SERVICE_WORKER,
            media_type="application/javascript",
            headers={"Cache-Control": "no-store", "Service-Worker-Allowed": "/"},
        )


async def start(token: str) -> bool:
    """Subscribe this browser when the server has push and notifications are
    allowed; True when it gets pushes (its tabs then show none themselves)."""
    try:
        key = (await api.push_key(token))["public_key"]
    except api.ApiError:
        return False
    if not key:
        return False
    try:
        found: Any = await ui.run_javascript(
            "return await (window.pmpSubscribe"
            f" ? window.pmpSubscribe({json.dumps(key)}).catch(() => null) : null)",
            timeout=15,
        )
    except Exception:  # the browser didn't answer in time
        return False
    if not found:
        return False
    try:
        await api.push_subscribe(token, found)
    except api.ApiError:
        return False
    app.storage.user[PUSH_KEY] = True
    return True


async def stop(token: str) -> None:
    """Logging out: this browser no longer gets this User's pushes."""
    if not app.storage.user.pop(PUSH_KEY, False):
        return
    with suppress(Exception):
        endpoint = await ui.run_javascript(
            "return await (window.pmpEndpoint ? window.pmpEndpoint() : null)",
            timeout=5,
        )
        if endpoint:
            await api.push_unsubscribe(token, endpoint)
