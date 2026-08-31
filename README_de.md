<div align="center">

# KI-Fragebogensystem

**Offene Feedback-Fragebögen · Strukturierte KI-Analyse**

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

Eine Fragebogenplattform auf Basis von Flask, SQLite und DeepSeek zum Sammeln offener Rückmeldungen. Teilnehmende können sich selbst registrieren und Umfragen ausfüllen; Lehrkräfte können Umfragen erstellen, Antworten prüfen und strukturierte KI-Analyseberichte erzeugen.

## Funktionen

- Öffentliche Registrierung für Teilnehmende; Lehrkraftkonten werden ausschließlich von einer vertrauenswürdigen lokalen Administration angelegt.
- Anmeldung mit E-Mail-Adresse oder einer optionalen Mobilnummer aus Festlandchina.
- Persönlicher Bereich für E-Mail, Mobilnummer, Schule, Geburtstag, Studierenden-/Personalnummer und Region. Nur die E-Mail-Adresse ist Pflicht.
- Eigenständiger Ablauf zum Ändern des Passworts mit aktuellem Passwort, neuem Passwort und Bestätigung.
- Strikte Zugriffstrennung zwischen Lehrkräften und Teilnehmenden.
- Multiple-Choice- und Freitextfragen, dynamische Bearbeitung von Auswahlmöglichkeiten, Fragebogenvorschau und sicheres Löschen unbeantworteter Fragen.
- Strukturierte KI-Erkenntnisse, Empfehlungen, Unterstützungsvorschläge und Diagramme für Multiple-Choice-Fragen.
- Passwort-Hashing, CSRF-Prüfungen, atomare Übermittlungen, Antwortsperren, gecachte KI-Berichte und Abklingzeiten für Anfragen.

## Schnellstart

### 1. Python-3.11-Conda-Umgebung erstellen

Die folgenden Befehle verwenden Bash (Linux, macOS, Git Bash oder WSL):

```bash
conda create -n aiquestion python=3.11 -y
conda activate aiquestion
```

### 2. Abhängigkeiten installieren

Verwenden Sie eine eigene Conda- oder Python-virtuelle Umgebung:

```bash
python -m pip install -r requirements.txt
```

### 3. Anwendung konfigurieren

Erstellen Sie aus der sicheren Vorlage eine lokale Konfigurationsdatei:

```bash
cp config.example.yaml config.yaml
```

Legen Sie ein starkes Sitzungsschlüsselgeheimnis mit mindestens 32 Zeichen fest. Für Deployments werden Umgebungsvariablen empfohlen:

```bash
export AIQUESTION_SECRET_KEY="replace-with-a-unique-random-secret-of-at-least-32-characters"
```

Zum Aktivieren der KI-Analyse konfigurieren Sie zusätzlich einen DeepSeek-API-Schlüssel:

```bash
export DEEPSEEK_API_KEY="your-deepseek-api-key"
```

Tragen Sie keine echten Zugangsdaten in `config.example.yaml` ein und committen Sie keine lokale `config.yaml`.

### 4. Lehrkraftkonto anlegen

Die öffentliche Registrierung erstellt absichtlich nur Teilnehmendenkonten. Legen Sie Lehrkraftkonten auf dem vertrauenswürdigen lokalen Rechner an:

```bash
python -m flask --app run:application create-teacher
```

Der Befehl fragt nach Name, E-Mail-Adresse und einem Passwort mit mindestens 12 Zeichen. Um ein altes Lehrkraftpasswort zurückzusetzen:

```bash
python -m flask --app run:application reset-teacher-password
```

### 5. Anwendung ausführen

```bash
python run.py
```

Öffnen Sie <http://127.0.0.1:5000>. Starten Sie den Flask-Prozess nach Änderungen an Python-Modulen, Vorlagen oder statischen Dateien neu.

## Demo-Daten mit einem Befehl

Füllen Sie vor einer lokalen Demonstration die aktuell konfigurierte Datenbank mit Beispieldaten:

```bash
python scripts/seed_demo_data.py
```

Das Skript erstellt eine Lehrkraft, 12 Teilnehmende, drei Umfragen, 36 abgeschlossene Umfrageübermittlungen und 144 Antworten. Anschließend gibt es die lokalen Demo-Anmeldedaten aus:

| Konto | E-Mail / Mobilnummer | Passwort |
| --- | --- | --- |
| Demo-Lehrkraft | `demo.teacher@aiquestion.local` | `DemoPassword!2026` |
| Demo-Studierende/r (Teilnehmende/r) | `demo.participant01@aiquestion.local` oder `13900000001` | `DemoPassword!2026` |

Das Skript ist idempotent: Es fügt nur fehlende Demo-Datensätze hinzu und löscht oder überschreibt niemals bestehende Konten, Umfragen oder Antworten. Diese Zugangsdaten sind öffentliche Demo-Zugangsdaten nur für die lokale Entwicklung und dürfen nie in Produktion verwendet werden.

## Aktuelle Datenbank mit einem Befehl zurücksetzen

> **Warnung: Dieser Vorgang ist dauerhaft.** Stoppen Sie zuerst den Flask-Server und sichern Sie `data/survey_system.db`, wenn die Daten erhalten bleiben sollen.

Der folgende Befehl löscht die von `config.yaml` oder `AIQUESTION_DATABASE` ausgewählte SQLite-Datenbank zusammen mit ihren WAL-, SHM- und Journal-Begleitdateien dauerhaft:

```bash
python scripts/reset_database.py --confirm
```

Das Flag `--confirm` ist absichtlich erforderlich, um versehentliches Löschen zu verhindern. Beim nächsten `python run.py` wird automatisch ein leeres Schema erstellt; führen Sie anschließend `python scripts/seed_demo_data.py` aus, wenn Demonstrationsdaten benötigt werden.

## Verwendung des Systems

### Teilnehmende

1. Wählen Sie auf der Anmeldeseite **Registrieren**.
2. Geben Sie Name, E-Mail-Adresse und Passwort ein. Eine Mobilnummer ist optional.
3. Melden Sie sich mit der E-Mail-Adresse oder einer zum Konto hinzugefügten Mobilnummer an.
4. Wählen Sie im Umfragebereich eine Umfrage aus und senden Sie eine Antwort. Jedes Konto darf eine Umfrage nur einmal beantworten.
5. Nutzen Sie das **Persönliche Zentrum**, um optionale Profildaten und die Kontosicherheit zu verwalten.

### Lehrkräfte

1. Melden Sie sich mit einem von der Administration bereitgestellten Lehrkraftkonto an.
2. Erstellen Sie Titel und Beschreibung einer Umfrage.
3. Fügen Sie Multiple-Choice- oder Freitextfragen hinzu. Eine Multiple-Choice-Frage benötigt mindestens zwei Auswahlmöglichkeiten.
4. Sie können Fragen oder eine Umfrage nur löschen, bevor Antworten eingegangen sind. Nach der ersten Antwort wird der Fragensatz zum Schutz historischer Daten gesperrt.
5. Prüfen Sie de-identifizierte Antworten und erzeugen Sie nach Konfiguration des KI-Dienstes einen KI-Bericht.

## Konfiguration der KI-Analyse

Die KI-Analyse steht nur Lehrkräften zur Verfügung und benötigt mindestens eine abgeschlossene Antwort. Solange sich die Anzahl der Antworten nicht ändert, verwendet die Anwendung einen gecachten Bericht wieder. Eine neue, nicht gecachte Anfrage wird ratelimitiert und an den konfigurierten DeepSeek-kompatiblen Endpunkt gesendet.

| Einstellung | Zweck |
| --- | --- |
| `DEEPSEEK_API_KEY` | Zum Erzeugen einer KI-Analyse erforderlich |
| `DEEPSEEK_BASE_URL` | API-Endpunkt; Standard: `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | Modellname; Standard: `deepseek-chat` |
| `AIQUESTION_ANALYSIS_COOLDOWN_SECONDS` | Abstand zwischen nicht gecachten Anfragen; Standard: 60 Sekunden |

Antworttexte werden an den konfigurierten KI-Anbieter übermittelt. Holen Sie eine geeignete institutionelle Einwilligung ein und vermeiden Sie das Erheben sensibler personenbezogener Daten in Freitextfragen.

## Deployment und Datensicherheit

| Variable | Zweck |
| --- | --- |
| `AIQUESTION_SECRET_KEY` | Erforderliches Geheimnis zum Signieren von Sitzungen; mindestens 32 Zeichen |
| `AIQUESTION_DATABASE` | Dateipfad der SQLite-Datenbank |
| `AIQUESTION_SESSION_COOKIE_SECURE` | Für HTTPS-Deployments auf `true` setzen |
| `AIQUESTION_HOST` / `AIQUESTION_PORT` | Listener-Adresse und -Port |

Setzen Sie für HTTPS `AIQUESTION_SESSION_COOKIE_SECURE=true` und beenden Sie TLS in der Anwendung oder an einem vertrauenswürdigen Reverse Proxy. Sichern Sie `data/survey_system.db` regelmäßig. Beim Start fügt die Anwendung unterstützte ältere Spalten und Indizes sicher hinzu. Werden mehrdeutige doppelte Daten gefunden, hält sie zur manuellen Prüfung an, statt Daten zu löschen.

## Projektstruktur

```text
run.py                              # Einstiegspunkt der Anwendung
questionnaire_app/
|-- application.py                  # Flask-Factory und Administrator-CLI-Befehle
|-- configuration/                  # YAML- und Umgebungskonfiguration
|-- domain/                         # SQLAlchemy-Entitäten
|-- persistence/                    # SQLite-Sitzungen und sichere Schemamigrationen
|-- services/                       # Geschäftsregeln für Konten, Umfragen und KI-Cache
|-- web/                            # Routen für Authentifizierung, Konten, Umfragen, Analyse und Fehler
|-- templates/                      # auth/, accounts/, surveys/, analysis/, errors/, layouts/
|-- static/css/                     # Gemeinsame Browser-Styles
|-- security.py                     # Middleware für Sitzungen, Rollen und CSRF
`-- database.py / models.py / ...   # Schlanke abwärtskompatible Importfassaden
data/                               # Von Git ignorierte SQLite-Geschäftsdaten
config.example.yaml                 # Teilbare Konfigurationsvorlage ohne Geheimnisse
```

Neuer Code sollte aus den oben genannten, fokussierten Modulen importieren. Die Kompatibilitätsfassaden im Stammverzeichnis erhalten ältere Skripte und Erweiterungen während ihrer Migration.

Das Skript `scripts/seed_demo_data.py` im Projektstamm erstellt lokale Demonstrationsdaten. `scripts/reset_database.py` setzt die ausdrücklich konfigurierte lokale Datenbank nach einer Bestätigung zurück.

## Tests

```bash
python -m unittest discover -s tests -v
```

Die Testsuite deckt Kontozugriffsgrenzen, Registrierung und Anmeldung, Profilaktualisierungen, Passwortänderungen, Umfrageübermittlungen, Fragensperren, KI-Analyse und Migrationen alter Schemata ab.
