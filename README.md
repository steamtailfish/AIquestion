<div align="center">

# AI Questionnaire System

**Open-feedback questionnaires · Structured AI analysis**

![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white) ![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white) ![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite&logoColor=white) ![DeepSeek](https://img.shields.io/badge/AI-DeepSeek-6E57E0?logoColor=white)

</div>

<p align="center">
  <a href="README.md"><img alt="English" src="https://img.shields.io/badge/English-0A66C2?style=for-the-badge"></a>
  <a href="README_ZH.md"><img alt="简体中文" src="https://img.shields.io/badge/简体中文-DE2910?style=for-the-badge"></a>
  <a href="README_zh-HK.md"><img alt="繁體中文（香港）" src="https://img.shields.io/badge/繁體中文（香港）-9C27B0?style=for-the-badge"></a>
  <a href="README_ja.md"><img alt="日本語" src="https://img.shields.io/badge/日本語-BC002D?style=for-the-badge"></a>
  <a href="README_fr.md"><img alt="Français" src="https://img.shields.io/badge/Français-0055A4?style=for-the-badge"></a>
  <a href="README_ru.md"><img alt="Русский" src="https://img.shields.io/badge/Русский-0039A6?style=for-the-badge"></a>
  <a href="README_de.md"><img alt="Deutsch" src="https://img.shields.io/badge/Deutsch-FFCE00?style=for-the-badge"></a>
</p>

---

A Flask, SQLite, and DeepSeek questionnaire platform for open feedback collection. Participants can register independently and complete surveys; teachers can author surveys, review responses, and generate structured AI analysis reports.

## Features

- Public participant registration; teachers are created only by a trusted local administrator.
- Sign in with email or an optional mainland-China mobile number.
- Personal centre for email, mobile number, school, birthday, student/employee number, and region. All except email are optional.
- Separate password-change flow requiring the current password, a new password, and confirmation.
- Strict teacher/participant access boundaries.
- Multiple-choice and free-text questions, dynamic choice editing, survey preview, and safe deletion of unanswered questions.
- Structured AI insights, recommendations, support suggestions, and multiple-choice charts.
- Password hashing, CSRF checks, atomic submissions, response locking, cached AI reports, and request cooldowns.

## Quick start

### 1. Create a Python 3.11 Conda environment

The following commands use Bash (Linux, macOS, Git Bash, or WSL):

```bash
conda create -n aiquestion python=3.11 -y
conda activate aiquestion
```

### 2. Install dependencies

Use a dedicated Conda or Python virtual environment:

```bash
python -m pip install -r requirements.txt
```

### 3. Configure the application

Create a local configuration file from the safe example:

```bash
cp config.example.yaml config.yaml
```

Set a strong session secret of at least 32 characters. Environment variables are recommended for deployment:

```bash
export AIQUESTION_SECRET_KEY="replace-with-a-unique-random-secret-of-at-least-32-characters"
```

To enable AI analysis, also configure a DeepSeek API key:

```bash
export DEEPSEEK_API_KEY="your-deepseek-api-key"
```

Do not place real credentials in `config.example.yaml` or commit a local `config.yaml` file.

### 4. Create a teacher account

Public registration intentionally creates only participant accounts. Create teacher accounts on the trusted local machine:

```bash
python -m flask --app run:application create-teacher
```

The command requests a teacher name, email address, and password of at least 12 characters. To reset a legacy teacher password:

```bash
python -m flask --app run:application reset-teacher-password
```

### 5. Run the application

```bash
python run.py
```

Open <http://127.0.0.1:5000>. Stop and restart the Flask process after changing Python modules, templates, or static assets.

## One-command demo data

Before a local demonstration, populate the currently configured database with sample data:

```bash
python scripts/seed_demo_data.py
```

The script creates one teacher, 12 participants, three surveys, 36 completed survey submissions, and 144 answers. It prints the local demo credentials:

| Account | Email / mobile number | Password |
| --- | --- | --- |
| Demo teacher | `demo.teacher@aiquestion.local` | `DemoPassword!2026` |
| Demo student (participant) | `demo.participant01@aiquestion.local` or `13900000001` | `DemoPassword!2026` |

The script is idempotent: it only adds missing demo records and never deletes or overwrites existing accounts, surveys, or answers. These credentials are public demo credentials for local development only and must never be used in production.

## One-command reset of the current database

> **Warning: this operation is permanent.** Stop the Flask server first and back up `data/survey_system.db` if the data must be retained.

The command below permanently deletes the SQLite database selected by `config.yaml` or `AIQUESTION_DATABASE`, together with its WAL, SHM, and journal sidecar files:

```bash
python scripts/reset_database.py --confirm
```

The `--confirm` flag is intentionally required to prevent accidental deletion. The next `python run.py` creates an empty schema automatically; run `python scripts/seed_demo_data.py` afterwards when demonstration data is needed.

## How to use the system

### Participants

1. Choose **Register** on the sign-in page.
2. Enter a name, email address, and password. A mobile number is optional.
3. Sign in with the email address or any mobile number added to the account.
4. Select a survey from the survey hub and submit one response. Each account may submit a survey only once.
5. Use **Personal Centre** to manage optional profile details and account security.

### Teachers

1. Sign in with an administrator-provisioned teacher account.
2. Create a survey title and description.
3. Add multiple-choice or free-text questions. A multiple-choice question requires at least two choices.
4. Delete questions or a survey only before responses are received. The question set locks after the first response to protect historical data.
5. Review de-identified responses and generate an AI report once the AI service is configured.

## AI analysis configuration

AI analysis is teacher-only and needs at least one completed response. The application reuses a cached report while the answer count remains unchanged; a new uncached request is rate limited and sent to the configured DeepSeek-compatible endpoint.

| Setting | Purpose |
| --- | --- |
| `DEEPSEEK_API_KEY` | Required to generate AI analysis |
| `DEEPSEEK_BASE_URL` | API endpoint; defaults to `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | Model name; defaults to `deepseek-chat` |
| `AIQUESTION_ANALYSIS_COOLDOWN_SECONDS` | Interval between uncached requests; defaults to 60 seconds |

Answer text is transmitted to the configured AI provider. Obtain appropriate institutional consent and avoid collecting sensitive personal data in free-text questions.

## Deployment and data safety

| Variable | Purpose |
| --- | --- |
| `AIQUESTION_SECRET_KEY` | Required session-signing secret; at least 32 characters |
| `AIQUESTION_DATABASE` | SQLite database file path |
| `AIQUESTION_SESSION_COOKIE_SECURE` | Set `true` for HTTPS deployments |
| `AIQUESTION_HOST` / `AIQUESTION_PORT` | Listener address and port |

For HTTPS, set `AIQUESTION_SESSION_COOKIE_SECURE=true` and terminate TLS at the application or a trusted reverse proxy. Back up `data/survey_system.db` regularly. On startup, the application safely adds supported legacy columns and indexes; if ambiguous duplicate data is found, it stops for manual review instead of deleting data.

## Project layout

```text
run.py                              # Application entry point
questionnaire_app/
├─ application.py                   # Flask factory and administrator CLI commands
├─ configuration/                   # YAML and environment configuration
├─ domain/                          # SQLAlchemy entities
├─ persistence/                     # SQLite sessions and safe schema migrations
├─ services/                        # Account, survey, and AI-cache business rules
├─ web/                             # Auth, account, survey, analysis, and error routes
├─ templates/                       # auth/, accounts/, surveys/, analysis/, errors/, layouts/
├─ static/css/                      # Shared browser styles
├─ security.py                      # Session, role, and CSRF middleware
└─ database.py / models.py / ...    # Thin backwards-compatible import facades
data/                               # Ignored SQLite business data
config.example.yaml                 # Shareable configuration template without secrets
```

New code should import from the focused modules above. The root compatibility facades preserve older scripts and extensions while they migrate.

The project-root `scripts/seed_demo_data.py` script creates local demonstration data. `scripts/reset_database.py` resets the explicitly configured local database after confirmation.

## Tests

```bash
python -m unittest discover -s tests -v
```

The test suite covers account boundaries, registration and sign-in, profile updates, password changes, survey submission, question locking, AI analysis, and legacy schema migration.
