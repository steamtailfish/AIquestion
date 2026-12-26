<div align="center">
  <img src="static/mark.svg" width="64" height="64" alt="">
  <h1>AIQuestion</h1>
  <p><strong>Selbst gehostete Unterrichtsumfragen mit optionaler KI-Auswertung</strong></p>
  <p>Rust &nbsp;·&nbsp; Axum &nbsp;·&nbsp; SQLite &nbsp;·&nbsp; MiniJinja</p>
  <p><a href="README.md">English</a> &nbsp;·&nbsp; <a href="README_ZH.md">简体中文</a> &nbsp;·&nbsp; <a href="README_zh-HK.md">繁體中文（香港）</a> &nbsp;·&nbsp; <a href="README_ja.md">日本語</a> &nbsp;·&nbsp; <a href="README_fr.md">Français</a> &nbsp;·&nbsp; <a href="README_ru.md">Русский</a> &nbsp;·&nbsp; <strong>Deutsch</strong></p>
</div>

![Übersicht für Lehrkräfte mit drei Umfragen und der Zahl der Rückmeldungen](docs/images/dashboard.png)

Mit AIQuestion können Lehrkräfte nach dem Unterricht Feedback sammeln, einzelne Antworten lesen und die Verteilung der ausgewählten Optionen vergleichen. Die Oberfläche ist auf vereinfachtem Chinesisch und für Desktop und Smartphone ausgelegt.

- **Gestalten.** Kombinieren Sie Freitextfragen und Fragen mit Einfachauswahl. Prüfen Sie den Fragebogen in der Vorschau. Nach der ersten Abgabe sind die Fragen gesperrt.
- **Teilnehmen.** Die Registrierung erfolgt per E-Mail. Für die Anmeldung lässt sich auch eine Mobilnummer aus Festlandchina hinterlegen. Das Formular zeigt den Fortschritt an und speichert alle Antworten in einer Transaktion. Pro Person und Umfrage ist eine Abgabe möglich.
- **Auswerten.** Lehrkräfte können nach Titeln suchen und die Anzahl der Abgaben, die Namen der Teilnehmenden und ihre Antworten sehen.

<details>
<summary>Anmeldung und mobile Ansicht</summary>

![Anmeldung](docs/images/login.png)

<p align="center">
  <img src="docs/images/library.png" alt="Mobile Umfrageübersicht" width="38%">
  &nbsp;&nbsp;
  <img src="docs/images/survey.png" alt="Mobiler Fragebogen" width="38%">
</p>

</details>

<details>
<summary>Beispielbericht mit simulierter KI-Ausgabe</summary>

![Beispielbericht mit simulierter KI-Ausgabe](docs/images/report.png)

</details>

## Lokal ausprobieren

Installieren Sie [Rust Stable und Cargo](https://rustup.rs/) sowie OpenSSL. Führen Sie diesen Block im Projektverzeichnis mit Bash oder Zsh aus. Die Demo verwendet eine eigene SQLite-Datei und deaktiviert externe KI-Anfragen.

Unter Debian und Ubuntu benötigen Sie außerdem einen C-Compiler, `pkg-config` und `libssl-dev`.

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

| Rolle | E-Mail oder Mobilnummer | Passwort |
| --- | --- | --- |
| Lehrkraft | `demo.teacher@aiquestion.local` | `DemoPassword!2026` |
| Teilnehmerkonto | `demo.participant01@aiquestion.local` / `13900000001` | `DemoPassword!2026` |

In einer leeren Datenbank entstehen ein Lehrkraftkonto, zwölf Teilnehmerkonten, drei Umfragen und 36 ausgefüllte Fragebögen. Weitere Aufrufe ergänzen nur fehlende Daten. Die öffentlichen Zugangsdaten sind ausschließlich für lokale Tests gedacht.

Die Demokonten haben alle Umfragen bereits ausgefüllt. Registrieren Sie zum Ausprobieren ein neues Konto. Mit `Ctrl+C` beenden Sie die Demo.

## Eigene Umfragen erstellen

Kopieren Sie [`config.example.yaml`](config.example.yaml) nach `config.yaml`. Erzeugen Sie mit `openssl rand -hex 32` einen Schlüssel und tragen Sie ihn in Anführungszeichen unter `application.secret_key` ein oder setzen Sie `AIQUESTION_SECRET_KEY`. Behalten Sie den Schlüssel bei Neustarts bei und speichern Sie ihn außerhalb der Versionsverwaltung.

Führen Sie die Befehle im Projektverzeichnis aus. Für die Lehrkraft werden Name, E-Mail und ein Passwort mit mindestens zwölf Zeichen abgefragt. Die öffentliche Registrierung erstellt nur Teilnehmerkonten.

```bash
cargo build --release --locked
./target/release/aiquestion create-teacher
./target/release/aiquestion serve
```

Vorlagen und statische Dateien sind in die ausführbare Datei eingebettet. Kompilieren Sie nach Änderungen erneut. Für HTTPS terminieren Sie TLS am Reverse-Proxy und setzen `AIQUESTION_SESSION_COOKIE_SECURE=true`. Sichern Sie vor Aktualisierungen die Datenbank.

## Optionale KI-Berichte

Setzen Sie `DEEPSEEK_API_KEY` und starten Sie den Server neu. Nach der ersten Abgabe wählen Sie **查看答卷** und dann **生成分析报告**. Die Anwendung zählt die gewählten Optionen lokal. Das Modell fasst Rückmeldungen zusammen und schlägt Maßnahmen für Unterricht und Lernförderung vor. Solange die Zahl der Antworten gleich bleibt, wird der strukturierte Bericht wiederverwendet. Für neue Anfragen gilt eine Wartezeit pro Lehrkraft.

Der KI-Dienst erhält Titel, Beschreibung, Fragen und Antworttexte. Kontodaten werden ausgelassen, Freitext kann aber Personen identifizieren. Holen Sie vorher die Einwilligung der Teilnehmenden ein und vermeiden Sie sensible Angaben.

## Konfiguration

Umgebungsvariablen haben Vorrang vor YAML. Relative Pfade beziehen sich auf das Arbeitsverzeichnis beim Start.

| Umgebungsvariable | Standardwert |
| --- | --- |
| `AIQUESTION_CONFIG_FILE` | [`config.yaml`](config.example.yaml) |
| `AIQUESTION_DATABASE` | `data/survey_system.db` |
| `AIQUESTION_HOST` / `AIQUESTION_PORT` | `127.0.0.1` / `5000` |
| `AIQUESTION_SECRET_KEY` | Für den Server erforderlich, mindestens 32 Zeichen |
| `AIQUESTION_SESSION_COOKIE_SECURE` | `false` |
| `AIQUESTION_MAX_REQUEST_BYTES` | `1048576` (1 MiB) |
| `DEEPSEEK_API_KEY` | Deaktiviert |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | `deepseek-chat` |
| `AIQUESTION_ANALYSIS_COOLDOWN_SECONDS` | `60` s |

## Verwaltung

Mit `./target/release/aiquestion reset-teacher-password` setzen Sie das Passwort einer Lehrkraft zurück. `./target/release/aiquestion --help` zeigt alle Befehle an.

> [!WARNING]
> Beim Löschen einer Umfrage werden auch Antworten und Bericht gelöscht. Um die gesamte konfigurierte Datenbank und die SQLite-Begleitdateien dauerhaft zu entfernen, stoppen Sie den Server, prüfen den Pfad, sichern die Daten und führen `./target/release/aiquestion reset-database --confirm` aus.

## Entwicklung und Tests

Einstiegspunkte sind [HTTP-Routen](src/web/mod.rs), [Umfragen](src/surveys.rs), [Auswertung](src/analysis.rs) und [Datenbankschema](src/schema.sql). Die Tests arbeiten mit temporären Datenbanken und einem lokal simulierten KI-Dienst. Ein API-Schlüssel ist nicht erforderlich.

```bash
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
```
