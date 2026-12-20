"""Localized app distribution messages shared with the web client."""

from django.utils.translation import gettext as _


def messages():
    return {
        "Download for Android": _("Download for Android"),
        "Loading…": _("Loading…"),
        "Size": _("Size"),
        "App updates": _("App updates"),
        "Upload an APK, review its version and publish it for connected Android devices.": _(
            "Upload an APK, review its version and publish it for connected Android devices."
        ),
        "APK file": _("APK file"),
        "Maximum size: 200 MB. Uploads are saved as drafts.": _(
            "Maximum size: 200 MB. Uploads are saved as drafts."
        ),
        "What's new": _("What's new"),
        "Upload draft": _("Upload draft"),
        "No app releases yet.": _("No app releases yet."),
        "Published": _("Published"),
        "Withdrawn": _("Withdrawn"),
        "Draft": _("Draft"),
        "File details": _("File details"),
        "Signing certificate": _("Signing certificate"),
        "Publish": _("Publish"),
        "Withdraw": _("Withdraw"),
        "Select an APK up to 200 MB.": _("Select an APK up to 200 MB."),
        "Unable to upload APK. Check the file, version and signing certificate.": _(
            "Unable to upload APK. Check the file, version and signing certificate."
        ),
        "Unable to publish or withdraw this version. Check its version and signing certificate.": _(
            "Unable to publish or withdraw this version. Check its version and signing certificate."
        ),
        "Withdrawing a release stops new downloads. It does not revert installed apps.": _(
            "Withdrawing a release stops new downloads. It does not revert installed apps."
        ),
    }
