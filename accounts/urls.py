from django.urls import path
from .views import AccountEmailsView, ProfileView


urlpatterns = [
    path("profile/", ProfileView.as_view(), name="profile"),
    path("account/emails/", AccountEmailsView.as_view(), name="account_emails"),
]
