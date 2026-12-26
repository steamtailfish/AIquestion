<div align="center">
  <img src="static/mark.svg" width="64" height="64" alt="">
  <h1>AIQuestion</h1>
  <p><strong>Des questionnaires pédagogiques auto-hébergés avec analyse IA facultative</strong></p>
  <p>Rust &nbsp;·&nbsp; Axum &nbsp;·&nbsp; SQLite &nbsp;·&nbsp; MiniJinja</p>
  <p><a href="README.md">English</a> &nbsp;·&nbsp; <a href="README_ZH.md">简体中文</a> &nbsp;·&nbsp; <a href="README_zh-HK.md">繁體中文（香港）</a> &nbsp;·&nbsp; <a href="README_ja.md">日本語</a> &nbsp;·&nbsp; <strong>Français</strong> &nbsp;·&nbsp; <a href="README_ru.md">Русский</a> &nbsp;·&nbsp; <a href="README_de.md">Deutsch</a></p>
</div>

![Tableau de bord avec trois questionnaires et leurs résultats](docs/images/dashboard.png)

AIQuestion permet de recueillir les avis après un cours, de lire les réponses individuelles et de comparer les choix des participants. L’interface en chinois simplifié fonctionne sur ordinateur et sur mobile.

- **Conception.** Combinez des questions à choix unique et des questions ouvertes, puis vérifiez le formulaire dans l’aperçu. La première soumission verrouille les questions.
- **Participation.** L’inscription se fait par e-mail. Un numéro de mobile de Chine continentale peut aussi servir à se connecter. Le formulaire affiche la progression et enregistre toutes les réponses en une transaction. Chaque participant ne peut soumettre le même questionnaire qu’une fois.
- **Consultation.** Les enseignants peuvent chercher un questionnaire par titre, consulter le nombre de soumissions et lire les réponses avec le nom des participants.

<details>
<summary>Connexion et formulaires sur mobile</summary>

![Connexion](docs/images/login.png)

<p align="center">
  <img src="docs/images/library.png" alt="Questionnaires sur mobile" width="38%">
  &nbsp;&nbsp;
  <img src="docs/images/survey.png" alt="Formulaire sur mobile" width="38%">
</p>

</details>

<details>
<summary>Exemple de rapport avec une analyse IA simulée</summary>

![Exemple de rapport avec une analyse IA simulée](docs/images/report.png)

</details>

## Essai en local

Installez [Rust stable et Cargo](https://rustup.rs/) ainsi qu’OpenSSL. Exécutez ce bloc dans Bash ou Zsh à la racine du projet. La démonstration utilise un fichier SQLite distinct et désactive les appels à un service IA externe.

Sous Debian ou Ubuntu, la compilation nécessite également un compilateur C, `pkg-config` et `libssl-dev`.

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

| Rôle | E-mail ou numéro de mobile | Mot de passe |
| --- | --- | --- |
| Enseignant | `demo.teacher@aiquestion.local` | `DemoPassword!2026` |
| Participant | `demo.participant01@aiquestion.local` / `13900000001` | `DemoPassword!2026` |

Dans une base vide, la commande crée un enseignant, 12 participants, trois questionnaires et 36 soumissions. Une nouvelle exécution ajoute uniquement les données manquantes. Ces identifiants publics sont réservés aux essais locaux.

Les participants de démonstration ont déjà tout rempli. Créez un compte pour essayer le formulaire. Utilisez `Ctrl+C` pour arrêter le serveur.

## Créer ses propres questionnaires

Copiez [`config.example.yaml`](config.example.yaml) dans `config.yaml`. Générez une clé avec `openssl rand -hex 32`. Placez-la entre guillemets dans `application.secret_key` ou définissez `AIQUESTION_SECRET_KEY`. Conservez la même clé entre les démarrages et gardez-la hors du dépôt.

Exécutez ces commandes à la racine du projet. Saisissez le nom, l’e-mail et un mot de passe d’au moins 12 caractères pour l’enseignant. Seuls les participants peuvent s’inscrire en ligne.

```bash
cargo build --release --locked
./target/release/aiquestion create-teacher
./target/release/aiquestion serve
```

L’exécutable intègre les modèles et les ressources statiques. Recompilez après toute modification. Pour HTTPS, terminez TLS sur un proxy inverse et définissez `AIQUESTION_SESSION_COOKIE_SECURE=true`. Sauvegardez la base avant toute mise à jour.

## Analyse IA facultative

Définissez `DEEPSEEK_API_KEY` et redémarrez le serveur. Après la première soumission, ouvrez **查看答卷** puis **生成分析报告**. Le serveur calcule les effectifs de chaque option. Le modèle résume les avis et propose des pistes pédagogiques. Le rapport structuré est réutilisé tant que le nombre de réponses reste identique. Un délai entre deux nouvelles analyses s’applique à chaque enseignant.

Le prestataire reçoit le titre, la description, les questions et les réponses. Les données du compte sont exclues, mais les réponses libres peuvent identifier une personne. Demandez le consentement des participants et évitez de recueillir des données sensibles.

## Configuration

Les variables d’environnement priment sur le fichier YAML. Les chemins relatifs partent du répertoire de travail du processus.

| Variable d’environnement | Valeur par défaut |
| --- | --- |
| `AIQUESTION_CONFIG_FILE` | [`config.yaml`](config.example.yaml) |
| `AIQUESTION_DATABASE` | `data/survey_system.db` |
| `AIQUESTION_HOST` / `AIQUESTION_PORT` | `127.0.0.1` / `5000` |
| `AIQUESTION_SECRET_KEY` | Obligatoire pour démarrer le serveur, 32 caractères minimum |
| `AIQUESTION_SESSION_COOKIE_SECURE` | `false` |
| `AIQUESTION_MAX_REQUEST_BYTES` | `1048576` (1 MiB) |
| `DEEPSEEK_API_KEY` | Désactivée |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | `deepseek-chat` |
| `AIQUESTION_ANALYSIS_COOLDOWN_SECONDS` | `60` s |

## Administration

Utilisez `./target/release/aiquestion reset-teacher-password` pour réinitialiser le mot de passe d’un enseignant et `./target/release/aiquestion --help` pour afficher les commandes.

> [!WARNING]
> La suppression d’un questionnaire efface aussi les réponses et le rapport. Pour effacer définitivement toute la base configurée et les fichiers auxiliaires SQLite, arrêtez le serveur, vérifiez le chemin, sauvegardez la base et lancez `./target/release/aiquestion reset-database --confirm`.

## Développement et tests

Consultez les [routes HTTP](src/web/mod.rs), les [questionnaires](src/surveys.rs), l’[analyse](src/analysis.rs) et le [schéma SQLite](src/schema.sql). Les tests utilisent des bases temporaires et un service IA simulé en local. Aucune clé API n’est requise.

```bash
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
```
