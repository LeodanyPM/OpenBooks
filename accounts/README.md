# accounts

## Purpose

Handles authentication, registration and user profiles with `django-allauth`, including account editing and email address management.

## Non-trivial files
- `adapters.py` — allauth adapter that allows deleting the primary email only if another address remains.
- `templatetags/form_tags.py` — `field_class` filter to apply CSS classes and `is-invalid` to fields.

## Third-party applications

- `django-allauth` — authentication, email login, verification and account management. Requires `SITE_ID`, `AUTHENTICATION_BACKENDS`, `ACCOUNT_ADAPTER`, `ACCOUNT_LOGIN_METHODS`, `ACCOUNT_EMAIL_VERIFICATION` and `ACCOUNT_MAX_EMAIL_ADDRESSES` in `settings.py`.
