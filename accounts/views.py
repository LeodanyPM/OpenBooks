from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg, Case, When, IntegerField
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import TemplateView

from allauth.account import app_settings
from allauth.account.forms import ChangePasswordForm
from allauth.account.internal.flows import password_change as password_change_flow
from allauth.account.models import EmailAddress
from allauth.account.views import EmailView

from books.models import Book

from .forms import AccountDetailsForm, RecoveryEmailForm


def account_email_redirect(request):
    return redirect(f"{reverse('profile')}#account")


class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = "registration/profile.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        public_books = Book.objects.filter(uploaded_by=self.request.user, status=Book.Status.APPROVED).annotate(rating=Avg("ratings__score")).order_by("-created_at")
        non_public_books = self.get_non_public_books()
        context.update({ "public_books": public_books, "non_public_books": non_public_books,
            "public_count": public_books.count(), "non_public_count": non_public_books.count()})

        emailaddresses = EmailAddress.objects.filter(user=self.request.user)
        primary_email = emailaddresses.filter(primary=True).first() or emailaddresses.order_by("-verified", "pk").first()
        recovery_email_address = None
        if self.request.user.recovery_email:
            recovery_email_address = emailaddresses.filter(email__iexact=self.request.user.recovery_email).first()

        password_form = getattr(self, "password_form", ChangePasswordForm(user=self.request.user))
        password_form.fields["oldpassword"].widget.attrs["autocomplete"] = "new-password"

        context.update({
            "details_form": getattr(self, "details_form", AccountDetailsForm(instance=self.request.user)),
            "password_form": password_form,
            "recovery_form": getattr(self, "recovery_form", RecoveryEmailForm(user=self.request.user)),
            "primary_email": primary_email,
            "recovery_email_address": recovery_email_address,
            "has_recovery_email": bool(self.request.user.recovery_email),
            "active_tab": getattr(self, "active_tab", "public"),
        })
        return context

    def post(self, request, *args, **kwargs):
        action = request.POST.get("action")
        if action == "update_details":
            self.details_form = AccountDetailsForm(request.POST, instance=request.user)
            if self.details_form.is_valid():
                self.details_form.save()
                messages.success(request, "Your account details have been updated.")
                return redirect(f"{reverse('profile')}#account")
        elif action == "set_recovery_email":
            self.recovery_form = RecoveryEmailForm(request.user, data=request.POST)
            if self.recovery_form.is_valid():
                email = self.recovery_form.cleaned_data["recovery_email"]
                email_address = EmailAddress.objects.filter(user=request.user, email__iexact=email).first()
                if email_address:
                    if not email_address.verified:
                        email_address.send_confirmation(request)
                    messages.success(request, "Recovery email updated.")
                else:
                    EmailAddress.objects.add_email(request, request.user, email, confirm=True)
                    messages.success(request, "Recovery email saved. Check your inbox to verify it.")
                request.user.recovery_email = email
                request.user.save(update_fields=["recovery_email"])
                return redirect(f"{reverse('profile')}#account")
        elif action == "change_password":
            self.password_form = ChangePasswordForm(user=request.user, data=request.POST)
            if self.password_form.is_valid():
                self.password_form.save()
                password_change_flow.finalize_password_change(request, request.user)
                return redirect(f"{reverse('profile')}#account")
        else:
            messages.error(request, "That account action is not valid.")
            return redirect(f"{reverse('profile')}#account")

        self.active_tab = "account"
        return self.get(request, *args, **kwargs)

    def get_non_public_books(self):
        status_order = Case(
            When(status=Book.Status.PENDING, then=0),
            When(status=Book.Status.REPORTED, then=1),
            When(status=Book.Status.REJECTED, then=2),
            output_field=IntegerField())
        return (Book.objects.filter(uploaded_by=self.request.user).exclude(status=Book.Status.APPROVED).annotate(status_order=status_order)
            .order_by("status_order", "-created_at"))


class AccountEmailsView(EmailView):
    def get_success_url(self):
        if self._did_send_verification_email and app_settings.EMAIL_VERIFICATION_BY_CODE_ENABLED:
            return super().get_success_url()
        return f"{reverse('profile')}#account"

    def _action_primary(self, request, *args, **kwargs):
        email_address = self._get_email_address(request)
        old_primary = None
        if email_address:
            old_primary = EmailAddress.objects.filter(user=request.user, primary=True).exclude(pk=email_address.pk).first()
        response = super()._action_primary(request, *args, **kwargs)
        if response and email_address:
            request.user.recovery_email = old_primary.email if old_primary else ""
            request.user.save(update_fields=["recovery_email"])
        return response

    def _action_remove(self, request, *args, **kwargs):
        email_address = self._get_email_address(request)
        if not email_address:
            return super()._action_remove(request, *args, **kwargs)
        was_primary = email_address.primary
        was_recovery = bool(
            request.user.recovery_email
            and email_address.email.lower() == request.user.recovery_email.lower()
        )
        alternative = EmailAddress.objects.filter(user=request.user).exclude(pk=email_address.pk).first()
        response = super()._action_remove(request, *args, **kwargs)
        deleted = not EmailAddress.objects.filter(pk=email_address.pk).exists()
        if deleted:
            if was_primary and alternative:
                alternative.set_as_primary()
                request.user.recovery_email = ""
                request.user.save(update_fields=["recovery_email"])
            elif was_recovery:
                request.user.recovery_email = ""
                request.user.save(update_fields=["recovery_email"])
        return response

    def form_invalid(self, form):
        for errors in form.errors.values():
            for error in errors:
                messages.error(self.request, error)
        return redirect(f"{reverse('profile')}#account")
