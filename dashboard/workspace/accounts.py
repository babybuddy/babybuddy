"""Account and administration use cases, without HTTP or template dependencies."""

import json
import segno
from django.contrib.auth.forms import (
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
)
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.db import transaction
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.utils.translation import gettext as _, ngettext
from rest_framework.authtoken.models import Token
from axes.utils import reset
from dbsettings import loading, forms as settings_forms
from babybuddy import forms
from .catalog import require_active, resolve
from .form_projection import project_form, form_errors
from .resources import InvalidForm


def preferences(user):
    settings = user.settings
    return {
        "refresh_seconds": (
            int(settings.dashboard_refresh_rate.total_seconds())
            if settings.dashboard_refresh_rate
            else 0
        ),
        "hide_empty": settings.dashboard_hide_empty,
        "hide_age_seconds": (
            int(settings.dashboard_hide_age.total_seconds())
            if settings.dashboard_hide_age
            else None
        ),
    }


def account_forms(user, section, values=None):
    require_active(user)
    if section == "profile":
        preferences = forms.UserSettingsForm(instance=user.settings, data=values)
        for name in (
            "dashboard_refresh_rate",
            "dashboard_hide_age",
            "pagination_count",
        ):
            options = []
            for value, label in preferences.fields[name].choices:
                if name == "pagination_count" and value:
                    label = _("%(count)d Per Page") % {"count": value}
                elif value:
                    seconds = value.total_seconds()
                    if seconds < 86400:
                        count = int(seconds / 60)
                        label = ngettext(
                            "%(minutes)d minute", "%(minutes)d minutes", count
                        ) % {"minutes": count}
                    elif seconds % 604800 == 0:
                        count = int(seconds / 604800)
                        label = ngettext("%(weeks)d week", "%(weeks)d weeks", count) % {
                            "weeks": count
                        }
                    else:
                        count = int(seconds / 86400)
                        label = ngettext("%(days)d day", "%(days)d days", count) % {
                            "days": count
                        }
                options.append((value, label))
            preferences.fields[name].choices = options
        return [
            forms.UserForm(instance=user, data=values),
            preferences,
        ]
    if section == "password":
        return [PasswordChangeForm(user, data=values)]
    if section == "site":
        if not user.is_staff:
            raise PermissionDenied
        editor = settings_forms.customized_editor(user, loading.get_all_settings())
        return [editor(data=values)]
    raise ObjectDoesNotExist


def account_fields(user, section):
    return {
        "fields": [
            field
            for form in account_forms(user, section)
            for field in project_form(form)
        ]
    }


@transaction.atomic
def save_account(user, section, values):
    bound = account_forms(user, section, values)
    errors = {}
    for form in bound:
        if not form.is_valid():
            errors.update(form_errors(form))
    if errors:
        raise InvalidForm(errors)
    for form in bound:
        if section == "site":
            for name, value in form.cleaned_data.items():
                key = settings_forms.RE_FIELD_NAME.fullmatch(name).groups()
                loading.set_setting_value(*key, value)
        else:
            form.save()
    return {"ok": True}


def unlock_user(user, pk):
    resource = resolve(user, "users", "change")
    target = resource.model.objects.get(pk=pk)
    reset(username=target.username)
    return {"ok": True}


@transaction.atomic
def api_credentials(user, base_url, regenerate=False, session_cookies=None):
    require_active(user)
    if regenerate:
        Token.objects.filter(user=user).delete()
    token = Token.objects.get_or_create(user=user)[0]
    content = "BABYBUDDY-LOGIN:" + json.dumps(
        {
            "url": base_url,
            "api_key": token.key,
            "session_cookies": session_cookies or {},
        }
    )
    return {
        "key": token.key,
        "device": content,
        "qr": segno.make(content).svg_data_uri(scale=4, light="white", dark="black"),
    }


def reset_fields():
    return {"fields": project_form(PasswordResetForm())}


def request_reset(values, domain, secure):
    form = PasswordResetForm(data=values)
    if not form.is_valid():
        raise InvalidForm(form_errors(form))
    form.save(
        domain_override=domain,
        use_https=secure,
        email_template_name="babybuddy/workspace_password_reset_email.txt",
    )
    return {"ok": True}


def reset_user(uid, token):
    try:
        user = get_user_model().objects.get(pk=force_str(urlsafe_base64_decode(uid)))
    except (
        ValueError,
        TypeError,
        OverflowError,
        UnicodeDecodeError,
        get_user_model().DoesNotExist,
    ) as error:
        raise ObjectDoesNotExist from error
    if not user.is_active or not default_token_generator.check_token(user, token):
        raise ObjectDoesNotExist
    return user


def reset_password(uid, token, values=None):
    form = SetPasswordForm(reset_user(uid, token), data=values)
    if values is None:
        return {"fields": project_form(form)}
    if not form.is_valid():
        raise InvalidForm(form_errors(form))
    form.save()
    return {"ok": True}
