from django.urls import path
from .views import AccountEmailsView, ProfileView, account_email_redirect


urlpatterns = [
    path("profile/", ProfileView.as_view(), name="profile"),
    path("email/", account_email_redirect, name="account_email"),
    path("account/emails/", AccountEmailsView.as_view(), name="account_emails"),
]
