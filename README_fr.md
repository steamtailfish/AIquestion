<div align="center">

# Système de questionnaires IA

**Questionnaires de retour libre · Analyse IA structurée**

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

Une plateforme de questionnaires Flask, SQLite et DeepSeek destinée à recueillir des retours ouverts. Les participants peuvent s'inscrire et répondre eux-mêmes aux questionnaires ; les enseignants peuvent les créer, consulter les réponses et générer des rapports d'analyse IA structurés.

## Fonctionnalités

- Inscription publique des participants ; seuls les administrateurs locaux de confiance créent les comptes enseignants.
- Connexion avec une adresse e-mail ou un numéro de mobile de Chine continentale facultatif.
- Centre personnel pour l'e-mail, le numéro de mobile, l'établissement, la date de naissance, le numéro d'étudiant/employé et la région ; seul l'e-mail est obligatoire.
- Procédure de changement de mot de passe distincte exigeant le mot de passe actuel, le nouveau et sa confirmation.
- Séparation stricte des accès entre enseignants et participants.
- Questions à choix multiples et à réponse libre, modification dynamique des choix, aperçu des questionnaires et suppression sûre des questions sans réponse.
- Analyses IA structurées, recommandations, suggestions de soutien et graphiques pour les questions à choix multiples.
- Hachage des mots de passe, contrôles CSRF, envois atomiques, verrouillage des réponses, cache des rapports IA et délais entre requêtes.

## Démarrage rapide

### 1. Créer un environnement Conda Python 3.11

Les commandes suivantes utilisent Bash (Linux, macOS, Git Bash ou WSL) :

```bash
conda create -n aiquestion python=3.11 -y
conda activate aiquestion
```

### 2. Installer les dépendances

Utilisez un environnement virtuel Conda ou Python dédié :

```bash
python -m pip install -r requirements.txt
```

### 3. Configurer l'application

Créez un fichier de configuration local à partir de l'exemple sûr :

```bash
cp config.example.yaml config.yaml
```

Définissez un secret de session robuste d'au moins 32 caractères. Les variables d'environnement sont recommandées en déploiement :

```bash
export AIQUESTION_SECRET_KEY="replace-with-a-unique-random-secret-of-at-least-32-characters"
```

Pour activer l'analyse IA, configurez également une clé API DeepSeek :

```bash
export DEEPSEEK_API_KEY="your-deepseek-api-key"
```

Ne placez pas de véritables identifiants dans `config.example.yaml` et ne validez pas un `config.yaml` local dans Git.

### 4. Créer un compte enseignant

L'inscription publique ne crée volontairement que des comptes participants. Créez les comptes enseignants sur une machine locale de confiance :

```bash
python -m flask --app run:application create-teacher
```

La commande demande le nom de l'enseignant, son adresse e-mail et un mot de passe d'au moins 12 caractères. Pour réinitialiser un ancien mot de passe enseignant :

```bash
python -m flask --app run:application reset-teacher-password
```

### 5. Lancer l'application

```bash
python run.py
```

Ouvrez <http://127.0.0.1:5000>. Après avoir modifié des modules Python, des modèles ou des ressources statiques, arrêtez puis redémarrez le processus Flask.

## Données de démonstration en une commande

Avant une démonstration locale, remplissez la base de données actuellement configurée avec des données d'exemple :

```bash
python scripts/seed_demo_data.py
```

Le script crée un enseignant, 12 participants, trois questionnaires, 36 réponses soumises et 144 réponses individuelles. Il affiche les identifiants locaux de démonstration :

| Compte | E-mail / numéro de mobile | Mot de passe |
| --- | --- | --- |
| Enseignant de démonstration | `demo.teacher@aiquestion.local` | `DemoPassword!2026` |
| Étudiant de démonstration (participant) | `demo.participant01@aiquestion.local` ou `13900000001` | `DemoPassword!2026` |

Le script est idempotent : il ajoute uniquement les enregistrements de démonstration manquants et ne supprime ni n'écrase jamais les comptes, questionnaires ou réponses existants. Ces identifiants publics ne servent qu'au développement local et ne doivent jamais être utilisés en production.

## Réinitialiser la base de données actuelle en une commande

> **Avertissement : cette opération est irréversible.** Arrêtez d'abord le serveur Flask et sauvegardez `data/survey_system.db` si les données doivent être conservées.

La commande ci-dessous supprime définitivement la base SQLite désignée par `config.yaml` ou `AIQUESTION_DATABASE`, ainsi que ses fichiers auxiliaires WAL, SHM et journal :

```bash
python scripts/reset_database.py --confirm
```

L'option `--confirm` est volontairement obligatoire afin d'éviter une suppression accidentelle. La prochaine exécution de `python run.py` crée automatiquement un schéma vide ; exécutez ensuite `python scripts/seed_demo_data.py` si des données de démonstration sont nécessaires.

## Utiliser le système

### Participants

1. Sélectionnez **S'inscrire** sur la page de connexion.
2. Saisissez un nom, une adresse e-mail et un mot de passe. Le numéro de mobile est facultatif.
3. Connectez-vous avec l'adresse e-mail ou tout numéro de mobile ajouté au compte.
4. Sélectionnez un questionnaire depuis le portail et soumettez une réponse. Un compte ne peut répondre qu'une fois à un même questionnaire.
5. Utilisez le **Centre personnel** pour gérer les informations de profil facultatives et la sécurité du compte.

### Enseignants

1. Connectez-vous avec un compte enseignant créé par un administrateur.
2. Créez le titre et la description d'un questionnaire.
3. Ajoutez des questions à choix multiples ou à réponse libre. Une question à choix multiples nécessite au moins deux choix.
4. Vous ne pouvez supprimer une question ou un questionnaire qu'avant la réception de réponses. L'ensemble des questions est verrouillé après la première réponse afin de préserver les données historiques.
5. Consultez les réponses désidentifiées et générez un rapport IA après avoir configuré le service IA.

## Configuration de l'analyse IA

L'analyse IA est réservée aux enseignants et requiert au moins une réponse terminée. L'application réutilise un rapport en cache tant que le nombre de réponses reste inchangé ; une nouvelle requête non mise en cache est limitée en fréquence et envoyée au point de terminaison compatible DeepSeek configuré.

| Paramètre | Objet |
| --- | --- |
| `DEEPSEEK_API_KEY` | Obligatoire pour générer l'analyse IA |
| `DEEPSEEK_BASE_URL` | Point de terminaison API ; valeur par défaut : `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | Nom du modèle ; valeur par défaut : `deepseek-chat` |
| `AIQUESTION_ANALYSIS_COOLDOWN_SECONDS` | Intervalle entre requêtes non mises en cache ; 60 secondes par défaut |

Le texte des réponses est transmis au fournisseur IA configuré. Obtenez le consentement institutionnel approprié et évitez de recueillir des données personnelles sensibles dans les questions à réponse libre.

## Déploiement et sécurité des données

| Variable | Objet |
| --- | --- |
| `AIQUESTION_SECRET_KEY` | Secret obligatoire de signature des sessions ; au moins 32 caractères |
| `AIQUESTION_DATABASE` | Chemin du fichier de base de données SQLite |
| `AIQUESTION_SESSION_COOKIE_SECURE` | Définissez `true` pour les déploiements HTTPS |
| `AIQUESTION_HOST` / `AIQUESTION_PORT` | Adresse et port d'écoute |

Pour HTTPS, définissez `AIQUESTION_SESSION_COOKIE_SECURE=true` et terminez TLS dans l'application ou via un proxy inverse de confiance. Sauvegardez régulièrement `data/survey_system.db`. Au démarrage, l'application ajoute de façon sûre les colonnes et index hérités pris en charge ; si elle rencontre des doublons ambigus, elle s'arrête pour une vérification manuelle au lieu de supprimer des données.

## Organisation du projet

```text
run.py                              # Point d'entrée de l'application
questionnaire_app/
|-- application.py                  # Fabrique Flask et commandes CLI d'administration
|-- configuration/                  # Configuration YAML et environnement
|-- domain/                         # Entités SQLAlchemy
|-- persistence/                    # Sessions SQLite et migrations sûres du schéma
|-- services/                       # Règles métier des comptes, questionnaires et cache IA
|-- web/                            # Routes d'authentification, comptes, questionnaires, analyse et erreurs
|-- templates/                      # auth/, accounts/, surveys/, analysis/, errors/, layouts/
|-- static/css/                     # Styles de navigateur partagés
|-- security.py                     # Middleware de session, rôles et CSRF
`-- database.py / models.py / ...   # Façades d'import rétrocompatibles légères
data/                               # Données métier SQLite ignorées par Git
config.example.yaml                 # Modèle de configuration partageable sans secrets
```

Le nouveau code doit importer depuis les modules ciblés ci-dessus. Les façades de compatibilité à la racine préservent les anciens scripts et extensions pendant leur migration.

Le script `scripts/seed_demo_data.py` à la racine du projet crée les données de démonstration locales. `scripts/reset_database.py` réinitialise, après confirmation, la base locale explicitement configurée.

## Tests

```bash
python -m unittest discover -s tests -v
```

La suite de tests couvre les limites d'accès des comptes, l'inscription et la connexion, les mises à jour de profil, les changements de mot de passe, la soumission de questionnaires, le verrouillage des questions, l'analyse IA et la migration de schémas hérités.
