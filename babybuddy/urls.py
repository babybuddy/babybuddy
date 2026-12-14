# -*- coding: utf-8 -*-
from django.conf import settings
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import get_script_prefix, include, path, reverse_lazy

from . import views

app_patterns = [
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path(
        "reset/",
        auth_views.PasswordResetView.as_view(
            success_url=reverse_lazy("babybuddy:password_reset_done")
        ),
        name="password_reset",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            success_url=reverse_lazy("babybuddy:password_reset_complete")
        ),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetDoneView.as_view(),
        name="password_reset_done",
    ),
    path(
        "reset/complete/",
        auth_views.PasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
    path("", views.RootRouter.as_view(), name="root-router"),
    path("welcome/", views.Welcome.as_view(), name="welcome"),
    path("users/", views.UserList.as_view(), name="user-list"),
    path("users/add/", views.UserAdd.as_view(), name="user-add"),
    path("users/<int:pk>/edit/", views.UserUpdate.as_view(), name="user-update"),
    path("users/<int:pk>/unlock/", views.UserUnlock.as_view(), name="user-unlock"),
    path("users/<int:pk>/delete/", views.UserDelete.as_view(), name="user-delete"),
    path("user/password/", views.UserPassword.as_view(), name="user-password"),
    path("user/settings/", views.UserSettings.as_view(), name="user-settings"),
    path("user/add-device/", views.UserAddDevice.as_view(), name="user-add-device"),
    path("settings/", include("dbsettings.urls")),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("api.urls", namespace="api")),
    path("", include((app_patterns, "babybuddy"), namespace="babybuddy")),
    path("user/lang", include("django.conf.urls.i18n")),
    path("", include("core.urls", namespace="core")),
    path("", include("dashboard.urls", namespace="dashboard")),
    path("", include("reports.urls", namespace="reports")),
]

# Media files (e.g., Child pictures, Note images) are ALWAYS served through
# Baby Buddy, and only to logged-in users. There is no setting to change this
# and no debug-mode exception: the authenticated route is registered
# unconditionally, so media is never served without authentication. The web
# server must forward media requests here instead of serving them itself (see
# the deployment guide).
# Django prepends the active script prefix to settings.MEDIA_URL on access,
# but the media route is matched against the request path with that prefix (a
# subdirectory mount, stripped by the web server) and the leading slash
# (consumed by the root resolver) removed, so strip both.
media_url = settings.MEDIA_URL.removeprefix(get_script_prefix()).lstrip("/")
urlpatterns += [
    path(
        f"{media_url}<path:path>",
        views.AuthenticatedMediaView.as_view(),
        name="authenticated-media",
    ),
]
