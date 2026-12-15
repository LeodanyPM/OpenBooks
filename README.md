# OpenBooks

**A collaborative platform for publishing, discovering, and reading books legally.**

OpenBooks allows users to share public domain works, publications under Creative Commons licenses, and original works whose authors have the necessary distribution rights.

The platform includes a moderated publishing system, online reading, book ratings, reports, and user account management. Its goal is to make culture more accessible while providing a space where readers and authors can participate in sharing literary works.

> **Want to try OpenBooks?** The easiest way is to use GitHub Codespaces. The environment is configured to automatically install dependencies, set up the database, apply migrations, and load demonstration data. You do not need to install Python, PostgreSQL, or manually configure environment variables on your computer.

---

## Trying OpenBooks

There are two ways to run the project. I recommend the first option if you simply want to explore its features.

### Option 1. GitHub Codespaces (recommended)

GitHub Codespaces allows you to run the project in a remote development environment based on the configuration included in the repository.

1. Open the [OpenBooks repository](https://github.com/LeodanyPM/OpenBooks).
2. Click the **Code** button.
3. Select the **Codespaces** tab.
4. Click **Create codespace on main**.
5. Wait for GitHub to prepare the environment and complete the initialization process.

You do not need to run installation commands or start the server manually. The development configuration prepares the environment, applies database migrations, loads demonstration data, and starts the application.

Once the process is complete, open port **8000** from the VS Code **Ports** section. Select the option to open the application in your browser.

The application will be available through the HTTPS URL provided by GitHub Codespaces.

**What is configured automatically?**

- Python container with the project's dependencies.
- PostgreSQL service through Docker Compose.
- Django database migrations.
- Initial data included in `data.json`.
- Django development server.
- Port forwarding for accessing the application through your browser.

The Codespaces configuration is defined in `.devcontainer/devcontainer.json`, while Docker Compose manages the application and database services.

### Option 2. Local execution with Docker

You can also run OpenBooks on your own computer.

**Requirements:**

- Git.
- Docker Engine or Docker Desktop.
- Docker Compose v2.

You do not need to install Python or PostgreSQL directly on your system: both run inside containers.

#### 1. Clone the repository

```bash
git clone https://github.com/LeodanyPM/OpenBooks.git
cd OpenBooks
```

#### 2. Start the containers

```bash
docker compose up --build -d
```

Docker will build the Django image and start the application and PostgreSQL services.

#### 3. Apply database migrations

```bash
docker compose exec web python manage.py migrate
```

#### 4. Load demonstration data

```bash
docker compose exec web python manage.py loaddata data.json
```

This step loads the initial records for users, books, email addresses, ratings, and other data needed to explore the platform.

**Important:** Load the fixture when initializing a new database. You do not need to run this command every time you start the containers.

#### 5. Access the application

Open the following address in your browser:

```text
http://localhost:8000
```

#### Stopping the containers

```bash
docker compose down
```

This command stops the services but preserves the data stored in the PostgreSQL volume.

If you also want to delete the database data and start from scratch:

```bash
docker compose down -v
```

This removes the PostgreSQL volume. You can load the demonstration data again by following the previous steps.

---

## Main Features

### Book Publishing

Users can submit books for publication by providing information such as:

- Title and author.
- Description.
- Cover image.
- PDF or EPUB file.
- License type.
- Information about distribution rights.

The application validates uploaded files and records the user responsible for each submission.

### Licenses and Copyright

OpenBooks supports three main categories:

- **Public Domain:** works that can be freely shared.
- **Creative Commons:** works distributed under a Creative Commons license.
- **Original Works:** publications whose authors declare that they hold the necessary rights to share them.

Each category has specific requirements to ensure that publications include the appropriate information about their distribution rights.

### Publication Moderation

Books are not published immediately after submission. Instead, they go through a review process.

The general workflow is:

```text
        PENDING
           |
     +-----+-----+
     |           |
  APPROVED    REJECTED
     |
   Public
```

Reviewers can approve or reject submissions and provide comments explaining their decisions.

Users can also report books that are already published. When a report is submitted, the book becomes unavailable to the public until a reviewer resolves the case.

### Online Reading

Readers can access books directly through the platform:

- PDF files are displayed in the browser.
- EPUB files are rendered using `epub.js`.

### Ratings

Users can rate books and leave comments.

The application allows one rating per user per book, and the database enforces this restriction.

The current version does not include rating editing or deletion.

### Search and Navigation

The platform allows users to search for books by title and author.

Lists use Django pagination and progressive loading through JavaScript, avoiding the need to reload the entire page to retrieve additional results.

### Notifications

Users receive notifications related to moderation activity, including decisions about publications and reports.

They can view their notifications, mark them as read, and delete them.

### User Accounts and Authentication

Authentication is implemented using `django-allauth` and a custom user model.

Features include:

- Email-based login.
- A username independent of the email address, used as the public display name.
- Registration with mandatory email verification.
- Password recovery and password changes.
- Management of email addresses associated with an account.
- Recovery email address.
- Google sign-in, when the required credentials are configured.

---

## Roles and Permissions

OpenBooks primarily distinguishes between readers and reviewers.

| Role | Features |
|---|---|
| Reader | Explore and read books, submit ratings, report books, and submit publications. |
| Reviewer | Review pending publications and resolve reports. |
| Administrator | Access Django administration and perform review-related tasks. |

Book visibility depends on its current status and the permissions of the user attempting to access it.

---

## Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.12 | Main backend programming language. |
| Django 6 | Main application framework. |
| Django REST Framework | API endpoints and operations requiring an API. |
| django-allauth | Authentication, registration, and account management. |
| PostgreSQL 17 | Relational database. |
| JavaScript | Interactivity and asynchronous operations. |
| HTML and CSS | Structure and presentation. |
| Bootstrap | UI components and styling. |
| Pillow | Image processing and cover generation. |
| epub.js | EPUB book rendering. |
| Docker | Application and database containers. |
| GitHub Codespaces | Development environment and quick evaluation. |

---

## Architecture and Development Decisions

### Django as the Core of the Application

OpenBooks uses Django as the core of its architecture.

The framework handles authentication, authorization, forms, template rendering, file management, permissions, and the main business logic.

The interface uses server-rendered templates and JavaScript for features that benefit from asynchronous interactions.

This approach keeps the architecture relatively simple without sacrificing an interactive user experience.

### Class-Based Views

Class-Based Views are used primarily for conventional operations such as lists, details, object creation, and template rendering.

Function-Based Views are retained when a sequence of operations is clearer through a procedural structure, particularly in some moderation workflows.

### Django REST Framework

DRF is used selectively for operations related to ratings, reports, and certain moderation data.

Using Django REST Framework was not strictly necessary to develop OpenBooks. Its inclusion was a deliberate learning decision to practice API development and integrate this technology into a broader Django application.

### JavaScript

JavaScript improves the user experience in features such as:

- Progressive book loading.
- Rating submissions.
- Reports.
- Notifications.
- Moderation tabs.
- Conditional form fields.

The project does not use a SPA architecture: most of the interface is still rendered by Django.

---

## Demonstration Data

The repository includes `data.json`, a Django fixture containing demonstration records.

Its purpose is to allow anyone to explore the main features without having to manually create all the required data.

It includes records for users, books, email addresses, ratings, reports, and other related objects.

Demonstration files are also included in `media/`, allowing books loaded into the database to be displayed correctly.

This data is exclusively for demonstration purposes and must not be used as real user information.

---

## Environment Variables and Configuration

OpenBooks is designed to make evaluation as straightforward as possible. For this reason, the repository includes a `.env` file containing development and demonstration values.

You do not need to create a `.env` file or manually enter the variables to run the project using the provided configuration.

The main environment variables used are:

| Variable | Description |
|---|---|
| `DJANGO_SECRET_KEY` | Secret key used by Django for cryptographic and security-related operations. |
| `DJANGO_DEBUG` | Enables or disables debug mode. |
| `DJANGO_SECURE_SSL_REDIRECT` | Controls HTTPS redirection. |
| `DJANGO_SECURE_HSTS_SECONDS` | Duration of the HSTS policy. |
| `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS` | Includes subdomains in the HSTS policy. |
| `DJANGO_SECURE_HSTS_PRELOAD` | Controls the HSTS preload option. |
| `DJANGO_SESSION_COOKIE_SECURE` | Controls the Secure attribute of the session cookie. |
| `DJANGO_CSRF_COOKIE_SECURE` | Controls the Secure attribute of the CSRF cookie. |
| `GOOGLE_CLIENT_ID` | Google OAuth application identifier. |
| `GOOGLE_CLIENT_SECRET` | Google OAuth application secret. |
| `DJANGO_EMAIL_BACKEND` | Backend used to send emails. |
| `DEFAULT_FROM_EMAIL` | Default sender email address. |
| `DJANGO_ACCOUNT_DEFAULT_HTTP_PROTOCOL` | Protocol used in account-related links. |

SMTP configuration can also use the following variables:

- `DJANGO_EMAIL_HOST`
- `DJANGO_EMAIL_PORT`
- `DJANGO_EMAIL_HOST_USER`
- `DJANGO_EMAIL_HOST_PASSWORD`
- `DJANGO_EMAIL_USE_TLS`

Google Sign-In is optional. Enabling it requires valid OAuth credentials and the corresponding configuration in Google Cloud.

By default, the email backend uses Django's console backend. This makes it possible to test email-related workflows during development without configuring an actual SMTP service.

**Security note:** The values included in `.env` are intended exclusively for development and evaluation. They must not be reused in a production deployment. In particular, any key or credential published in a public repository must be considered known to third parties. A real deployment must use new secret keys, private credentials, and an appropriate security configuration.

---

## Tests

The project includes automated tests covering different application rules and behaviors.

Some of the areas covered include:

- Book statuses and visibility.
- User permissions and access control.
- License validation.
- File validation.
- Rating restrictions.
- Reports and moderation.
- View access.
- Registration and email verification.
- Email-based login and logout.
- Password recovery and changes.
- Account management.

To run the tests inside the container:

```bash
docker compose exec web python manage.py test
```

---

## Project Structure

The main structure is organized into Django applications with separate responsibilities.

```text
OpenBooks/
│
├── accounts/          # Users, authentication, and profiles
├── books/             # Books, ratings, reports, and moderation
├── home/              # Homepage and statistics
├── notifications/     # Notification system
│
├── final_project/     # Main Django configuration
├── templates/         # HTML templates
├── static/            # CSS and JavaScript
├── media/             # Books, covers, and media files
│
├── .devcontainer/     # GitHub Codespaces configuration
├── Dockerfile         # Application image
├── docker-compose.yml # Docker services
├── requirements.txt   # Python dependencies
├── data.json          # Demonstration data
└── manage.py
```

Each application contains its own models, views, routes, and components related to its responsibilities.

---

## Project Background and Evolution

OpenBooks started as the final project for **CS50's Web Programming with Python and JavaScript**, offered by Harvard.

The original version was developed to meet the course requirements. However, development continued after the project was submitted.

Subsequent improvements include an expanded account and authentication system, the integration of `django-allauth`, the use of PostgreSQL, and the addition of Docker and GitHub Codespaces to make the project easier to run and evaluate.

Development was also supported by independent study of:

- *Django for Professionals*, by William S. Vincent.
- *Django for APIs*, by William S. Vincent.

These resources particularly influenced decisions related to Class-Based Views, Django's ORM, authentication, and the use of Django REST Framework.

The intention was not to introduce technologies simply to increase complexity, but to use them when they added value to the design and provided an opportunity to explore tools commonly used in Django web development.

---

## Current Scope and Possible Improvements

The current version focuses on the main workflows for publishing, reading, rating, reporting, moderating books, and managing accounts.

Possible future improvements include:

- Editing and deleting ratings.
- Allowing authors to reply to comments.
- A more detailed report history.
- Additional report categories.
- New tools for reviewers.

The current model structure leaves room for these features to be expanded without unnecessarily complicating the existing implementation.

---

## Deployment Notice

OpenBooks is configured to facilitate demonstration and development. The included configuration is not intended to be a production-ready deployment.

Before making the application publicly available, several aspects would need to be reviewed, including secret keys and credentials, DEBUG mode, permissions, HTTPS configuration, email services, allowed domains, and security policies.

The purpose of this configuration is to allow anyone interested in the project to run it, explore its features, and review its implementation with as little effort as possible.

---

**Repository:** [github.com/LeodanyPM/OpenBooks](https://github.com/LeodanyPM/OpenBooks)
