from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm, UserChangeForm

from allauth.account import app_settings as allauth_app_settings
from allauth.account.models import EmailAddress
from allauth.account.utils import filter_users_by_email


class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = get_user_model()
        fields = ('email', 'username')


class CustomUserChangeForm(UserChangeForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = get_user_model()
        fields = ('email', 'username',)


class AccountDetailsForm(forms.ModelForm):
    class Meta:
        model = get_user_model()
        fields = ('username', 'first_name', 'last_name')
        labels = {
            'username': 'Display name',
        }


class RecoveryEmailForm(forms.Form):
    recovery_email = forms.EmailField(label="Recovery email (optional)")

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_recovery_email(self):
        email = self.cleaned_data["recovery_email"].strip().lower()
        if email == self.user.email.lower():
            raise forms.ValidationError("This is already your primary email.")
        if EmailAddress.objects.filter(user=self.user, email__iexact=email).exists():
            return email
        other_users = [user for user in filter_users_by_email(email) if user.pk != self.user.pk]
        if other_users and not allauth_app_settings.PREVENT_ENUMERATION:
            raise forms.ValidationError("This email is already in use by another account.")
        if not EmailAddress.objects.can_add_email(self.user):
            raise forms.ValidationError("You cannot add more email addresses.")
        return email
