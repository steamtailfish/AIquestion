<div align="center">
  <img src="static/mark.svg" width="64" height="64" alt="">
  <h1>AIQuestion</h1>
  <p><strong>Опросы для учебных занятий на вашем сервере с возможностью анализа ответов с помощью ИИ</strong></p>
  <p>Rust &nbsp;·&nbsp; Axum &nbsp;·&nbsp; SQLite &nbsp;·&nbsp; MiniJinja</p>
  <p><a href="README.md">English</a> &nbsp;·&nbsp; <a href="README_ZH.md">简体中文</a> &nbsp;·&nbsp; <a href="README_zh-HK.md">繁體中文（香港）</a> &nbsp;·&nbsp; <a href="README_ja.md">日本語</a> &nbsp;·&nbsp; <a href="README_fr.md">Français</a> &nbsp;·&nbsp; <strong>Русский</strong> &nbsp;·&nbsp; <a href="README_de.md">Deutsch</a></p>
</div>

![Панель преподавателя с тремя опросами и числом ответов](docs/images/dashboard.png)

AIQuestion помогает собрать отзывы после занятия, прочитать отдельные ответы и сравнить популярность вариантов. Интерфейс на упрощённом китайском языке работает на компьютерах и смартфонах.

- **Создание.** Сочетайте вопросы с выбором одного варианта и свободным ответом. Проверьте анкету в режиме предпросмотра. После первой отправки вопросы блокируются.
- **Участие.** Регистрация проходит по электронной почте. Для входа также можно привязать мобильный номер материкового Китая. Форма показывает прогресс, а при отправке сохраняет ответы в одной транзакции. Каждый участник может пройти опрос один раз.
- **Просмотр.** Преподаватели могут искать опросы по названию, видеть число заполненных анкет, имена участников и их ответы.

<details>
<summary>Вход и мобильная версия анкеты</summary>

![Вход](docs/images/login.png)

<p align="center">
  <img src="docs/images/library.png" alt="Опросы на смартфоне" width="38%">
  &nbsp;&nbsp;
  <img src="docs/images/survey.png" alt="Заполнение анкеты на смартфоне" width="38%">
</p>

</details>

<details>
<summary>Пример отчёта с имитацией ответа ИИ</summary>

![Пример отчёта с имитацией ответа ИИ](docs/images/report.png)

</details>

## Локальная демонстрация

Установите [стабильную версию Rust и Cargo](https://rustup.rs/), а также OpenSSL. Выполните команды в Bash или Zsh из корня проекта. Демонстрация использует отдельный файл SQLite и отключает внешние запросы к ИИ.

Для сборки в Debian и Ubuntu также нужны компилятор C, `pkg-config` и `libssl-dev`.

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

| Роль | Электронная почта или телефон | Пароль |
| --- | --- | --- |
| Преподаватель | `demo.teacher@aiquestion.local` | `DemoPassword!2026` |
| Участник | `demo.participant01@aiquestion.local` / `13900000001` | `DemoPassword!2026` |

В пустой базе появятся один преподаватель, 12 участников, три опроса и 36 заполненных анкет. Повторный запуск добавляет только недостающие записи. Публичные пароли предназначены только для локального тестирования.

Демонстрационные участники уже прошли все опросы. Чтобы заполнить анкету, зарегистрируйте нового участника. Нажмите `Ctrl+C` для остановки.

## Собственные опросы

Скопируйте [`config.example.yaml`](config.example.yaml) в `config.yaml`. Создайте ключ командой `openssl rand -hex 32`. Запишите его в кавычках в поле `application.secret_key` или задайте переменную `AIQUESTION_SECRET_KEY`. Сохраняйте ключ при перезапуске и не добавляйте его в репозиторий.

Выполните команды из корня проекта. Введите имя преподавателя, электронную почту и пароль длиной от 12 символов. Через веб-интерфейс могут зарегистрироваться только участники.

```bash
cargo build --release --locked
./target/release/aiquestion create-teacher
./target/release/aiquestion serve
```

Шаблоны и статические ресурсы встроены в исполняемый файл. После их изменения пересоберите проект. Для HTTPS настройте TLS на обратном прокси и задайте `AIQUESTION_SESSION_COOKIE_SECURE=true`. Перед обновлением сделайте резервную копию базы.

## Анализ с помощью ИИ

Задайте `DEEPSEEK_API_KEY` и перезапустите сервер. После получения первой анкеты откройте **查看答卷** и выберите **生成分析报告**. Сервер сам подсчитывает голоса за каждый вариант. Модель обобщает отзывы и предлагает меры поддержки учащихся. Пока число ответов не меняется, приложение использует сохранённый структурированный отчёт. Для каждого преподавателя действует интервал между новыми запросами.

Сервис ИИ получает название, описание, вопросы и тексты ответов. Данные учётной записи не передаются, но свободные ответы могут содержать личные сведения. Заранее получите согласие участников и избегайте сбора конфиденциальной информации.

## Настройки

Переменные окружения имеют приоритет над YAML. Относительные пути отсчитываются от рабочего каталога процесса.

| Переменная окружения | Значение по умолчанию |
| --- | --- |
| `AIQUESTION_CONFIG_FILE` | [`config.yaml`](config.example.yaml) |
| `AIQUESTION_DATABASE` | `data/survey_system.db` |
| `AIQUESTION_HOST` / `AIQUESTION_PORT` | `127.0.0.1` / `5000` |
| `AIQUESTION_SECRET_KEY` | Обязателен для запуска сервера, не менее 32 символов |
| `AIQUESTION_SESSION_COOKIE_SECURE` | `false` |
| `AIQUESTION_MAX_REQUEST_BYTES` | `1048576` (1 MiB) |
| `DEEPSEEK_API_KEY` | Отключено |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | `deepseek-chat` |
| `AIQUESTION_ANALYSIS_COOLDOWN_SECONDS` | `60` s |

## Администрирование

Для сброса пароля преподавателя выполните `./target/release/aiquestion reset-teacher-password`. Список команд доступен через `./target/release/aiquestion --help`.

> [!WARNING]
> При удалении опроса удаляются ответы и отчёт. Для безвозвратного удаления всей выбранной базы данных и вспомогательных файлов SQLite остановите сервер, проверьте путь, создайте резервную копию и выполните `./target/release/aiquestion reset-database --confirm`.

## Разработка и тестирование

Основные разделы кода — [маршруты HTTP](src/web/mod.rs), [опросы](src/surveys.rs), [анализ](src/analysis.rs) и [схема SQLite](src/schema.sql). Тесты используют временные базы и локальную имитацию сервиса ИИ. Ключ API не требуется.

```bash
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
```
