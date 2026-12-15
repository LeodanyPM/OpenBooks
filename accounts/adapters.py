"""django-allauth adapter for email management in accounts.

Allows deleting the primary email only if the user keeps another
address. Enabled with ACCOUNT_ADAPTER = "accounts.adapters.AccountAdapter".
"""
from allauth.account.adapter import DefaultAccountAdapter


class AccountAdapter(DefaultAccountAdapter):
    def can_delete_email(self, email_address):
        from allauth.account.models import EmailAddress

        if not email_address.pk:
            return True
        return EmailAddress.objects.filter(
            user_id=email_address.user_id
        ).exclude(pk=email_address.pk).exists()
