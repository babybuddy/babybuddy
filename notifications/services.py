"""Opt-in device registration, outbox and bounded Web Push dispatch."""

import base64
import json
from datetime import timedelta
from urllib.parse import urlsplit
from django.conf import settings
from django.core.exceptions import ValidationError, PermissionDenied
from django.db.models import Q, F
from django.contrib.sessions.models import Session
from django.utils import timezone, translation
from django.utils.translation import gettext as _
from dashboard.workspace.catalog import require_active
from .models import PushSubscription, NotificationDelivery


def configured():
    return bool(
        settings.WEB_PUSH_PRIVATE_KEY
        and settings.WEB_PUSH_PUBLIC_KEY
        and settings.WEB_PUSH_SUBJECT
    )


def validate_subscription(endpoint, keys):
    try:
        url = urlsplit(endpoint)
        port = url.port
    except ValueError as error:
        raise ValidationError(_("Unsupported push service.")) from error
    hosts = {
        "fcm.googleapis.com",
        "updates.push.services.mozilla.com",
        "web.push.apple.com",
    }
    if (
        url.scheme != "https"
        or url.hostname not in hosts
        or port not in (None, 443)
        or url.username
        or url.password
        or url.fragment
        or len(endpoint) > 2048
    ):
        raise ValidationError(_("Unsupported push service."))
    try:
        for name, size in (("p256dh", 65), ("auth", 16)):
            raw = base64.b64decode(
                keys[name] + "=" * (-len(keys[name]) % 4), altchars=b"-_", validate=True
            )
            if len(raw) != size:
                raise ValueError
    except (KeyError, ValueError, TypeError) as error:
        raise ValidationError(_("Invalid notification subscription.")) from error


def subscribe(user, endpoint, keys, session_key):
    require_active(user)
    if (
        not (
            user.has_perm("countdowns.view_countdownactivity")
            or user.has_perm("core.view_diaperchange")
        )
        or not configured()
    ):
        raise PermissionDenied
    validate_subscription(endpoint, keys)
    subscription, _created = PushSubscription.objects.update_or_create(
        endpoint=endpoint,
        defaults={
            "user": user,
            "keys": keys,
            "active": True,
            "language": translation.get_language(),
            "session_key": session_key,
        },
    )
    return subscription


def eligible(subscription, permission="countdowns.view_countdownactivity"):
    user = subscription.user
    try:
        require_active(user)
    except PermissionDenied:
        return False
    session = Session.objects.filter(
        session_key=subscription.session_key, expire_date__gt=timezone.now()
    ).first()
    return bool(
        subscription.active
        and user.has_perm(permission)
        and user.has_perm("core.view_child")
        and session
        and session.get_decoded().get("_auth_user_id") == str(user.pk)
    )


def enqueue(activity, now):
    if not activity.created_by_id:
        return "no_channel"
    if now >= activity.due_at + timedelta(minutes=15):
        return "expired"
    count = 0
    for sub in PushSubscription.objects.filter(
        user_id=activity.created_by_id, active=True
    ).select_related("user"):
        if eligible(sub):
            NotificationDelivery.objects.get_or_create(
                event_key=f"countdown:{activity.pk}",
                subscription=sub,
                defaults={
                    "activity_id": activity.pk,
                    "expires_at": activity.due_at + timedelta(minutes=15),
                    "next_attempt_at": now,
                },
            )
            count += 1
    return "queued" if count else "no_channel"


def send(subscription, activity_id, ttl, payload=None):
    import requests
    from pywebpush import webpush

    class NoRedirectSession(requests.Session):
        def post(self, url, **kwargs):
            return super().post(url, allow_redirects=False, **kwargs)

    validate_subscription(subscription.endpoint, subscription.keys)
    with translation.override(subscription.language):
        payload = payload or {
            "title": _("Countdown finished"),
            "body": _("Your countdown has ended. Open it to add notes."),
            "activity_id": activity_id,
            "tag": f"countdown:{activity_id}",
        }
    with NoRedirectSession() as session:
        response = webpush(
            subscription_info={
                "endpoint": subscription.endpoint,
                "keys": subscription.keys,
            },
            data=json.dumps(payload),
            vapid_private_key=settings.WEB_PUSH_PRIVATE_KEY,
            vapid_claims={"sub": settings.WEB_PUSH_SUBJECT},
            ttl=ttl,
            timeout=10,
            requests_session=session,
        )
    return response.status_code


def dispatch(now=None):
    from pywebpush import WebPushException
    from requests import RequestException

    from .diaper_alerts import current_delivery

    now = now or timezone.now()
    due = NotificationDelivery.objects.filter(
        status="pending", next_attempt_at__lte=now
    ).filter(Q(lease_until__isnull=True) | Q(lease_until__lte=now))
    ids = list(due.order_by("next_attempt_at").values_list("pk", flat=True)[:100])
    for pk in ids:
        lease = now + timedelta(seconds=60)
        if not due.filter(pk=pk).update(lease_until=lease, attempts=F("attempts") + 1):
            continue
        delivery = NotificationDelivery.objects.select_related(
            "subscription__user"
        ).get(pk=pk)
        sub = delivery.subscription
        state = "expired" if now >= delivery.expires_at else "pending"
        if state == "pending" and (
            not eligible(sub, delivery.permission) or not current_delivery(delivery)
        ):
            state = "revoked"
        if state == "pending" and configured():
            try:
                code = send(
                    sub,
                    delivery.activity_id,
                    max(1, int((delivery.expires_at - now).total_seconds())),
                    **({"payload": delivery.payload} if delivery.payload else {}),
                )
            except WebPushException as error:
                code = error.response.status_code if error.response is not None else 503
            except (RequestException, ValueError, ValidationError):
                code = 503
            if code in (404, 410):
                PushSubscription.objects.filter(pk=sub.pk).update(active=False)
                state = "revoked"
            elif 200 <= code < 300:
                state = "accepted"
            elif code != 429 and code < 500:
                state = "failed"
        if state == "pending" and delivery.attempts >= 5:
            state = "failed"
        NotificationDelivery.objects.filter(pk=pk, lease_until=lease).update(
            status=state,
            lease_until=None,
            next_attempt_at=now
            + timedelta(seconds=min(300, 15 * 2**delivery.attempts)),
        )
    return len(ids)
