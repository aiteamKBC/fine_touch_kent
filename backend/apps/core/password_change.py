"""
Admin password change confirmed by an emailed code.

Step 1: the staff member enters the current password and the new one (twice). Nothing is
changed yet: a 6-digit code goes to the email on their account.
Step 2: they enter the code. Only then is the new password saved and other sessions signed out.

Replaces Django's admin password_change (wired before admin.site.urls in config/urls.py), so the
"Change password" link of the user menu opens this page.
"""

import secrets
import time

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import password_validation, update_session_auth_hash
from django.contrib.auth.hashers import check_password, make_password
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.debug import sensitive_post_parameters

CODE_TTL = 10 * 60  # seconds the code stays valid
MAX_ATTEMPTS = 5  # wrong codes before the request is cancelled
RESEND_AFTER = 60  # seconds before "send the code again" works
SESSION_KEY = "kent_password_change"


class NewPasswordForm(forms.Form):
    old_password = forms.CharField(
        label=gettext_lazy("Current password"),
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password", "autofocus": True}),
    )
    new_password1 = forms.CharField(
        label=gettext_lazy("New password"),
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text=password_validation.password_validators_help_text_html(),
    )
    new_password2 = forms.CharField(
        label=gettext_lazy("New password again"),
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_old_password(self):
        value = self.cleaned_data["old_password"]
        if not self.user.check_password(value):
            raise forms.ValidationError(_("The current password is not correct."))
        return value

    def clean(self):
        data = super().clean()
        one, two = data.get("new_password1"), data.get("new_password2")
        if one and two:
            if one != two:
                self.add_error("new_password2", _("The two new passwords do not match."))
            else:
                try:
                    password_validation.validate_password(one, self.user)
                except forms.ValidationError as error:
                    self.add_error("new_password1", error)
        return data


class CodeForm(forms.Form):
    code = forms.CharField(
        label=gettext_lazy("Verification code"),
        max_length=6,
        min_length=6,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "one-time-code",
                "inputmode": "numeric",
                "pattern": "[0-9]{6}",
                "autofocus": True,
            }
        ),
    )


def _mask(email):
    name, _sep, domain = email.partition("@")
    return f"{name[:2]}{'•' * max(len(name) - 2, 1)}@{domain}"


def _send_code(request, pending):
    code = f"{secrets.randbelow(10**6):06d}"
    pending.update(
        code=make_password(code),
        expires=time.time() + CODE_TTL,
        sent=time.time(),
        attempts=0,
    )
    request.session[SESSION_KEY] = pending
    send_mail(
        subject=_("Your password change code"),
        message=_(
            "Hello %(name)s,\n\n"
            "Your code to confirm the new admin password is: %(code)s\n\n"
            "It is valid for %(minutes)s minutes. If you did not ask to change your password, "
            "ignore this email and change your password soon."
        )
        % {
            "name": request.user.get_full_name() or request.user.get_username(),
            "code": code,
            "minutes": CODE_TTL // 60,
        },
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[request.user.email],
    )


@sensitive_post_parameters()
@staff_member_required
def password_change(request):
    from django.contrib import admin

    user = request.user
    pending = request.session.get(SESSION_KEY)
    if pending and pending.get("user") != user.pk:
        pending = None
    context = {
        **admin.site.each_context(request),
        "title": _("Change password"),
        "email": _mask(user.email) if user.email else "",
        "minutes": CODE_TTL // 60,
    }

    if not user.email:
        context["no_email"] = True
        context["profile_url"] = reverse("admin:auth_user_change", args=[user.pk])
        return render(request, "admin/kent/password_change.html", context)

    action = request.POST.get("action") if request.method == "POST" else None

    if action == "cancel":
        request.session.pop(SESSION_KEY, None)
        return redirect("admin:password_change")

    if action == "resend" and pending:
        if time.time() - pending.get("sent", 0) < RESEND_AFTER:
            messages.warning(request, _("Wait a minute before asking for a new code."))
        else:
            _send_code(request, pending)
            messages.info(request, _("A new code was sent."))
        return redirect("admin:password_change")

    if action == "verify" and pending:
        form = CodeForm(request.POST)
        if form.is_valid():
            if time.time() > pending["expires"]:
                request.session.pop(SESSION_KEY, None)
                messages.error(request, _("The code expired. Start again."))
                return redirect("admin:password_change")
            if check_password(form.cleaned_data["code"], pending["code"]):
                user.password = pending["password"]
                user.save(update_fields=["password"])
                update_session_auth_hash(request, user)  # keep this session, end the others
                request.session.pop(SESSION_KEY, None)
                send_mail(
                    subject=_("Your admin password was changed"),
                    message=_(
                        "The password of your admin account was just changed. If this was not "
                        "you, contact the site owner right away."
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=True,
                )
                messages.success(request, _("Your password was changed."))
                return redirect("admin:index")
            pending["attempts"] = pending.get("attempts", 0) + 1
            if pending["attempts"] >= MAX_ATTEMPTS:
                request.session.pop(SESSION_KEY, None)
                messages.error(request, _("Too many wrong codes. Start again."))
                return redirect("admin:password_change")
            request.session[SESSION_KEY] = pending
            form.add_error(
                "code",
                _("Wrong code. %(left)s tries left.") % {"left": MAX_ATTEMPTS - pending["attempts"]},
            )
        return render(request, "admin/kent/password_change.html", {**context, "code_form": form})

    if pending:
        return render(request, "admin/kent/password_change.html", {**context, "code_form": CodeForm()})

    form = NewPasswordForm(user, request.POST if action == "start" else None)
    if action == "start" and form.is_valid():
        # Store only the hash of the new password; it is applied after the code checks out.
        pending = {"user": user.pk, "password": make_password(form.cleaned_data["new_password1"])}
        try:
            _send_code(request, pending)
        except Exception:  # noqa: BLE001 — mail provider down: say so instead of a 500
            request.session.pop(SESSION_KEY, None)
            messages.error(request, _("The code could not be sent. Try again later."))
            return redirect("admin:password_change")
        return redirect("admin:password_change")
    return render(request, "admin/kent/password_change.html", {**context, "form": form})
