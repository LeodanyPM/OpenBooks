import re
import tempfile
from urllib.parse import urlparse

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sites.models import Site
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from allauth.account.models import EmailAddress
from books.models import Book

User = get_user_model()
TEST_MEDIA_ROOT = tempfile.mkdtemp()

def create_test_file():
    return SimpleUploadedFile("test.pdf", b"pdf_content", content_type="application/pdf")

def create_verified_email(user):
    EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)

def ensure_site():
    Site.objects.update_or_create(
        id=settings.SITE_ID,
        defaults={"domain": "testserver", "name": "OpenBooks"},
    )

def extract_path(body, pattern):
    match = re.search(pattern, body)
    return urlparse(match.group(0)).path if match else None


class CustomUserTests(TestCase):
    def test_create_user_defaults(self):
        user = User.objects.create_user(username="l", email="l@email.com", password="testpass123")
        self.assertEqual(user.username, "l")
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertEqual(user.role, "reader")

    def test_is_reviewer_logic(self):
        reader = User.objects.create_user(username="reader", password="pass", role="reader")
        reviewer = User.objects.create_user(username="reviewer", password="pass", role="reviewer")
        staff = User.objects.create_user(username="staff", password="pass", is_staff=True)

        self.assertFalse(reader.is_reviewer())
        self.assertTrue(reviewer.is_reviewer())
        self.assertTrue(staff.is_reviewer()) 


class RegisterViewTests(TestCase):
    def test_register_view_get(self):
        response = self.client.get(reverse("account_signup"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "account/signup.html")

    def test_register_view_post_success(self):
        response = self.client.post(reverse("account_signup"), {
            "username": "testuser", "email": "test@email.com",
            "password1": "testpass123", "password2": "testpass123"})
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("account_email_verification_sent"))

        user = User.objects.get(username="testuser")
        self.assertEqual(user.email, "test@email.com")
        self.assertEqual(user.role, "reader")
        email_address = EmailAddress.objects.filter(user=user, primary=True).first()
        self.assertIsNotNone(email_address)
        self.assertFalse(email_address.verified)

    def test_register_view_post_invalid(self):
        initial_count = User.objects.count()
        response = self.client.post(reverse("account_signup"), {
            "username": "testuser2", "email": "test2@email.com",
            "password1": "testpass123", "password2": "differentpass"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "same password each time")
        self.assertEqual(User.objects.count(), initial_count)


class LoginLogoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", email="test@email.com", password="testpass123")
        create_verified_email(self.user)
        self.login_url = reverse("account_login")
        self.logout_url = reverse("account_logout")
        self.home_url = reverse("home")

    def test_login_view_get(self):
        response = self.client.get(self.login_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "account/login.html")

    def test_login_success(self):
        response = self.client.post(self.login_url, {"login": "test@email.com", "password": "testpass123"})
        self.assertRedirects(response, self.home_url)
        self.assertTrue(self.client.session.get('_auth_user_id'))

    def test_login_fail(self):
        response = self.client.post(self.login_url, {"login": "test@email.com", "password": "wrongpassword"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.client.session.get('_auth_user_id'))

    def test_logout_view(self):
        self.client.login(username="testuser", password="testpass123")
        self.assertTrue(self.client.session.get('_auth_user_id'))
        response = self.client.post(self.logout_url)
        self.assertRedirects(response, self.home_url)
        self.assertFalse(self.client.session.get('_auth_user_id'))


class EmailVerificationTests(TestCase):
    def setUp(self):
        cache.clear()
        ensure_site()

    def signup(self, email="verify@email.com", username="verifyuser"):
        return self.client.post(reverse("account_signup"), {
            "username": username,
            "email": email,
            "password1": "StrongPass!234",
            "password2": "StrongPass!234",
        })

    def test_signup_sends_verification_email(self):
        response = self.signup()
        self.assertRedirects(response, reverse("account_email_verification_sent"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("verify@email.com", mail.outbox[0].to)
        email_address = EmailAddress.objects.get(email="verify@email.com")
        self.assertFalse(email_address.verified)
        self.assertTrue(email_address.primary)

    def test_unverified_user_cannot_login(self):
        self.signup()
        mail.outbox.clear()
        response = self.client.post(reverse("account_login"), {
            "login": "verify@email.com",
            "password": "StrongPass!234",
        })
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_confirm_email_marks_address_verified(self):
        self.signup()
        confirm_path = extract_path(
            mail.outbox[0].body,
            r"https?://[^\s]*?/accounts/confirm-email/[^\s]+",
        )
        self.assertIsNotNone(confirm_path)
        response = self.client.get(confirm_path)
        self.assertEqual(response.status_code, 200)
        response = self.client.post(confirm_path)
        self.assertIn(response.status_code, (200, 302))
        email_address = EmailAddress.objects.get(email="verify@email.com")
        self.assertTrue(email_address.verified)


class PasswordResetTests(TestCase):
    def setUp(self):
        cache.clear()
        ensure_site()
        self.user = User.objects.create_user(
            username="resetuser", email="reset@email.com", password="OldPass!234"
        )
        create_verified_email(self.user)

    def request_reset(self):
        return self.client.post(
            reverse("account_reset_password"), {"email": self.user.email}
        )

    def test_password_reset_sends_email(self):
        response = self.request_reset()
        self.assertRedirects(response, reverse("account_reset_password_done"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.user.email, mail.outbox[0].to)

    def test_password_reset_changes_password(self):
        self.request_reset()
        reset_path = extract_path(
            mail.outbox[0].body,
            r"https?://[^\s]*?/accounts/password/reset/key/[^\s]+",
        )
        self.assertIsNotNone(reset_path)
        response = self.client.get(reset_path, follow=True)
        self.assertEqual(response.status_code, 200)
        reset_form_path = response.request["PATH_INFO"]

        new_password = "NewStrongPass!234"
        response = self.client.post(reset_form_path, {
            "password1": new_password,
            "password2": new_password,
        })
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(new_password))
        self.assertIn("_auth_user_id", self.client.session)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ProfileViewTests(TestCase):    
    def setUp(self):
        self.user = User.objects.create_user(username="profileuser", password="testpass123")
        self.profile_url = reverse("profile")

    def test_profile_requires_login(self):
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_profile_context_data_separation(self):
        self.client.login(username="profileuser", password="testpass123")
        Book.objects.create(title="Public Book", author="Author A", description="Desc",
            file=create_test_file(), license_type=Book.License.PUBLIC_DOMAIN,
            status=Book.Status.APPROVED, uploaded_by=self.user)
        Book.objects.create(title="Pending Book", author="Author B", description="Desc",
            file=create_test_file(), license_type=Book.License.PUBLIC_DOMAIN,
            status=Book.Status.PENDING, uploaded_by=self.user)
        
        other_user = User.objects.create_user(username="other", password="pass")
        Book.objects.create(title="Other Public Book", author="Author C", description="Desc",
            file=create_test_file(), license_type=Book.License.PUBLIC_DOMAIN,
            status=Book.Status.APPROVED, uploaded_by=other_user)

        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.context["public_count"], 1)
        self.assertEqual(response.context["non_public_count"], 1)

        public_titles = [b.title for b in response.context["public_books"]]
        non_public_titles = [b.title for b in response.context["non_public_books"]]

        self.assertIn("Public Book", public_titles)
        self.assertNotIn("Other Public Book", public_titles)
        self.assertIn("Pending Book", non_public_titles)


class AccountSettingsTests(TestCase):
    def setUp(self):
        cache.clear()
        ensure_site()
        self.user = User.objects.create_user(
            username="accountuser", email="account@email.com", password="OldPass!234"
        )
        create_verified_email(self.user)
        self.client.login(username="accountuser", password="OldPass!234")

    def test_profile_shows_account_section(self):
        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="account-panel"')
        self.assertContains(response, "Account details")
        self.assertContains(response, "Change password")
        self.assertContains(response, self.user.email)
        self.assertContains(response, "Recovery email (optional)")

    def test_update_account_details(self):
        response = self.client.post(reverse("profile"), {
            "action": "update_details",
            "username": "renameduser",
            "first_name": "Renamed",
            "last_name": "User",
        })
        self.assertRedirects(
            response, f"{reverse('profile')}#account", fetch_redirect_response=False
        )
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "renameduser")
        self.assertEqual(self.user.first_name, "Renamed")
        self.assertEqual(self.user.last_name, "User")

    def test_update_account_details_invalid_keeps_account_tab(self):
        response = self.client.post(reverse("profile"), {
            "action": "update_details",
            "username": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_tab"], "account")
        self.assertTrue(response.context["details_form"].errors)

    def test_set_recovery_email_sends_verification(self):
        mail.outbox.clear()
        response = self.client.post(reverse("profile"), {
            "action": "set_recovery_email",
            "recovery_email": "second@email.com",
        })
        self.assertRedirects(
            response, f"{reverse('profile')}#account", fetch_redirect_response=False
        )
        self.user.refresh_from_db()
        self.assertEqual(self.user.recovery_email, "second@email.com")
        self.assertTrue(
            EmailAddress.objects.filter(user=self.user, email="second@email.com").exists()
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("second@email.com", mail.outbox[0].to)

    def test_recovery_form_hidden_when_recovery_email_set(self):
        EmailAddress.objects.create(
            user=self.user, email="second@email.com", verified=False, primary=False
        )
        self.user.recovery_email = "second@email.com"
        self.user.save(update_fields=["recovery_email"])
        response = self.client.get(reverse("profile"))
        self.assertNotContains(response, "Recovery email (optional)")
        self.assertContains(response, "second@email.com")

    def test_change_password_keeps_session(self):
        response = self.client.post(reverse("profile"), {
            "action": "change_password",
            "oldpassword": "OldPass!234",
            "password1": "NewPass!234",
            "password2": "NewPass!234",
        })
        self.assertRedirects(
            response, f"{reverse('profile')}#account", fetch_redirect_response=False
        )
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewPass!234"))
        self.assertEqual(self.client.get(reverse("profile")).status_code, 200)

    def test_make_email_primary_swaps_recovery_email(self):
        secondary = EmailAddress.objects.create(
            user=self.user, email="second@email.com", verified=True, primary=False
        )
        self.user.recovery_email = "second@email.com"
        self.user.save(update_fields=["recovery_email"])
        response = self.client.post(reverse("account_emails"), {
            "email": "second@email.com",
            "action_primary": "",
        })
        self.assertRedirects(
            response, f"{reverse('profile')}#account", fetch_redirect_response=False
        )
        secondary.refresh_from_db()
        self.user.refresh_from_db()
        self.assertTrue(secondary.primary)
        self.assertEqual(self.user.email, "second@email.com")
        self.assertEqual(self.user.recovery_email, "account@email.com")

    def test_remove_email_clears_recovery_email(self):
        secondary = EmailAddress.objects.create(
            user=self.user, email="remove@email.com", verified=False, primary=False
        )
        self.user.recovery_email = "remove@email.com"
        self.user.save(update_fields=["recovery_email"])
        response = self.client.post(reverse("account_emails"), {
            "email": "remove@email.com",
            "action_remove": "",
        })
        self.assertRedirects(
            response, f"{reverse('profile')}#account", fetch_redirect_response=False
        )
        self.assertFalse(EmailAddress.objects.filter(pk=secondary.pk).exists())
        self.user.refresh_from_db()
        self.assertEqual(self.user.recovery_email, "")

    def test_navbar_does_not_link_change_password(self):
        response = self.client.get(reverse("home"))
        self.assertNotContains(response, reverse("account_change_password"))

    def test_account_email_page_redirects_to_profile(self):
        response = self.client.get(reverse("account_email"))
        self.assertRedirects(
            response, f"{reverse('profile')}#account", fetch_redirect_response=False
        )
