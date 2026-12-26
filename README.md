<div align="center">
  <img src="static/mark.svg" width="64" height="64" alt="">
  <h1>AIQuestion</h1>
  <p><strong>Self-hosted classroom surveys with optional AI reports</strong></p>
  <p>Rust &nbsp;·&nbsp; Axum &nbsp;·&nbsp; SQLite &nbsp;·&nbsp; MiniJinja</p>
  <p><strong>English</strong> &nbsp;·&nbsp; <a href="README_ZH.md">简体中文</a> &nbsp;·&nbsp; <a href="README_zh-HK.md">繁體中文（香港）</a> &nbsp;·&nbsp; <a href="README_ja.md">日本語</a> &nbsp;·&nbsp; <a href="README_fr.md">Français</a> &nbsp;·&nbsp; <a href="README_ru.md">Русский</a> &nbsp;·&nbsp; <a href="README_de.md">Deutsch</a></p>
</div>

![Teacher dashboard with three surveys and their response counts](docs/images/dashboard.png)

Teachers can collect feedback on a lesson, read individual responses and compare multiple-choice results. Participants can answer on a phone or desktop. The interface is in Simplified Chinese.

- **Design a survey.** Combine single-choice and written questions, add options and preview the form. The first submission locks the questions.
- **Collect responses.** Participants register with an email address and can link a mainland Chinese mobile number. The form tracks progress and saves all answers in one transaction. Each participant can submit once per survey.
- **Review feedback.** Search surveys by title, see response counts and open completed submissions. Teachers can see participant names.

<details>
<summary>Sign-in screen and mobile survey views</summary>

![Sign in](docs/images/login.png)

<p align="center">
  <img src="docs/images/library.png" alt="Survey library on mobile" width="38%">
  &nbsp;&nbsp;
  <img src="docs/images/survey.png" alt="Answering a survey on mobile" width="38%">
</p>

</details>

<details>
<summary>Sample analysis report with simulated AI output</summary>

![Sample analysis report with simulated AI output](docs/images/report.png)

</details>

## Try the local demo

Install [stable Rust and Cargo](https://rustup.rs/) and OpenSSL. From the repository root, run the following block in Bash or Zsh. It uses a dedicated SQLite file and disables external AI calls.

On Debian or Ubuntu, the build also needs a C compiler, `pkg-config` and `libssl-dev`.

```bash
(
  export AIQUESTION_HOST=127.0.0.1 AIQUESTION_PORT=5000
  export AIQUESTION_DATABASE=data/demo.db
  export AIQUESTION_SECRET_KEY="$(openssl rand -hex 32)"
  export DEEPSEEK_API_KEY=""
  cargo run --locked -- seed-demo-data && cargo run --locked -- serve
)
```

**[http://127.0.0.1:5000](http://127.0.0.1:5000)**

| Role | Email or mobile number | Password |
| --- | --- | --- |
| Teacher | `demo.teacher@aiquestion.local` | `DemoPassword!2026` |
| Participant | `demo.participant01@aiquestion.local` / `13900000001` | `DemoPassword!2026` |

On a fresh demo database, the command creates one teacher, 12 participants and three surveys with 36 submissions. Running it again fills in missing records. The public credentials are for local use only.

To try a submission, register a new participant. The sample accounts have already completed all three surveys. Stop the demo with `Ctrl+C`.

## Run your own surveys

Copy [`config.example.yaml`](config.example.yaml) to `config.yaml`. Generate a random key with `openssl rand -hex 32` and save it as a quoted string in `application.secret_key`, or set `AIQUESTION_SECRET_KEY`. Keep the same key across restarts and keep it out of version control.

Run the following commands from the project root. The teacher prompt asks for a name, email and password of at least 12 characters. Public registration creates participant accounts only.

```bash
cargo build --release --locked
./target/release/aiquestion create-teacher
./target/release/aiquestion serve
```

The executable embeds templates and static assets. Rebuild after editing either. For HTTPS, terminate TLS at a reverse proxy and set `AIQUESTION_SESSION_COOKIE_SECURE=true`. Back up the database before upgrades.

## Optional AI reports

Set `DEEPSEEK_API_KEY` and restart the server. Once a survey has a response, open **查看答卷** and choose **生成分析报告**. The application counts choices locally. The model summarizes themes and suggests actions and ways to support students. Structured reports are cached until the answer count changes. Each teacher has a cooldown between uncached requests.

The configured provider receives the survey title, description, questions and answer text. The application omits account fields, but written responses may identify people. Obtain consent before sending feedback and avoid collecting sensitive details.

## Configuration

Environment variables override YAML. Relative paths start from the working directory of the process.

| Environment variable | Default |
| --- | --- |
| `AIQUESTION_CONFIG_FILE` | [`config.yaml`](config.example.yaml) |
| `AIQUESTION_DATABASE` | `data/survey_system.db` |
| `AIQUESTION_HOST` / `AIQUESTION_PORT` | `127.0.0.1` / `5000` |
| `AIQUESTION_SECRET_KEY` | Required to serve HTTP, at least 32 characters |
| `AIQUESTION_SESSION_COOKIE_SECURE` | `false` |
| `AIQUESTION_MAX_REQUEST_BYTES` | `1048576` (1 MiB) |
| `DEEPSEEK_API_KEY` | Off |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | `deepseek-chat` |
| `AIQUESTION_ANALYSIS_COOLDOWN_SECONDS` | `60` s |

## Administration

Run `./target/release/aiquestion reset-teacher-password` to change a teacher password. Use `./target/release/aiquestion --help` to list all commands.

> [!WARNING]
> Deleting a survey also deletes its responses and report. To permanently remove the entire configured database and SQLite sidecar files, stop the server, verify the path, back up the data and run `./target/release/aiquestion reset-database --confirm`.

## Development

Start with [HTTP routes](src/web/mod.rs), [survey rules](src/surveys.rs), [analysis](src/analysis.rs) or the [SQLite schema](src/schema.sql). The tests use temporary databases and a local mock AI endpoint. No API key is needed.

```bash
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
```
