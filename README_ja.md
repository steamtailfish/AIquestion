<div align="center">

# AI アンケートシステム

**自由回答アンケート · 構造化 AI 分析**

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

Flask、SQLite、DeepSeek を使用した、自由記述フィードバック収集用のアンケートプラットフォームです。参加者は自分で登録してアンケートに回答でき、教員はアンケートの作成、回答の確認、構造化された AI 分析レポートの生成を行えます。

## 機能

- 参加者は公開登録できます。教員アカウントを作成できるのは、信頼されたローカル管理者のみです。
- メールアドレス、または任意入力の中国本土の携帯電話番号でサインインできます。
- 個人センターでメールアドレス、携帯電話番号、学校、生年月日、学籍番号／社員番号、地域を管理できます。メールアドレス以外は任意です。
- 現在のパスワード、新しいパスワード、確認入力が必要な独立したパスワード変更フロー。
- 教員と参加者のアクセス権限を厳密に分離。
- 選択式・自由記述式の質問、選択肢の動的編集、アンケートのプレビュー、未回答の質問の安全な削除に対応。
- 構造化された AI の洞察、提言、支援案、選択式質問のグラフを提供。
- パスワードハッシュ、CSRF 検証、アトミックな送信、回答ロック、AI レポートのキャッシュ、リクエストのクールダウンを実装。

## クイックスタート

### 1. Python 3.11 の Conda 環境を作成

以下のコマンドは Bash（Linux、macOS、Git Bash、または WSL）用です。

```bash
conda create -n aiquestion python=3.11 -y
conda activate aiquestion
```

### 2. 依存関係をインストール

専用の Conda または Python 仮想環境を使用してください。

```bash
python -m pip install -r requirements.txt
```

### 3. アプリケーションを設定

安全なサンプルからローカル設定ファイルを作成します。

```bash
cp config.example.yaml config.yaml
```

32 文字以上の強力なセッションシークレットを設定します。本番環境では環境変数の使用を推奨します。

```bash
export AIQUESTION_SECRET_KEY="replace-with-a-unique-random-secret-of-at-least-32-characters"
```

AI 分析を有効にするには、DeepSeek API キーも設定します。

```bash
export DEEPSEEK_API_KEY="your-deepseek-api-key"
```

実際の認証情報を `config.example.yaml` に入れたり、ローカルの `config.yaml` をコミットしたりしないでください。

### 4. 教員アカウントを作成

公開登録で作成されるのは参加者アカウントだけです。信頼できるローカルマシンで教員アカウントを作成してください。

```bash
python -m flask --app run:application create-teacher
```

コマンドは教員名、メールアドレス、12 文字以上のパスワードを要求します。旧来の教員パスワードをリセットするには、次を実行します。

```bash
python -m flask --app run:application reset-teacher-password
```

### 5. アプリケーションを実行

```bash
python run.py
```

<http://127.0.0.1:5000> を開きます。Python モジュール、テンプレート、静的アセットを変更した後は、Flask プロセスを停止して再起動してください。

## ワンコマンドのデモデータ

ローカルデモの前に、現在設定されているデータベースへサンプルデータを投入できます。

```bash
python scripts/seed_demo_data.py
```

このスクリプトは、教員 1 名、参加者 12 名、アンケート 3 件、完了したアンケート送信 36 件、回答 144 件を作成し、ローカルデモ用の認証情報を表示します。

| アカウント | メールアドレス／携帯電話番号 | パスワード |
| --- | --- | --- |
| デモ教員 | `demo.teacher@aiquestion.local` | `DemoPassword!2026` |
| デモ学生（参加者） | `demo.participant01@aiquestion.local` または `13900000001` | `DemoPassword!2026` |

スクリプトはべき等です。存在しないデモレコードだけを追加し、既存のアカウント、アンケート、回答を削除・上書きすることはありません。これらはローカル開発専用の公開デモ認証情報であり、本番環境で使用してはいけません。

## 現在のデータベースをワンコマンドでリセット

> **警告：この操作は元に戻せません。** 先に Flask サーバーを停止し、データを保持する場合は `data/survey_system.db` をバックアップしてください。

次のコマンドは、`config.yaml` または `AIQUESTION_DATABASE` で選択された SQLite データベースと、その WAL、SHM、journal のサイドカーファイルを完全に削除します。

```bash
python scripts/reset_database.py --confirm
```

偶発的な削除を防ぐため、`--confirm` は必須です。次回の `python run.py` で空のスキーマが自動作成されます。デモデータが必要なら、その後 `python scripts/seed_demo_data.py` を実行してください。

## システムの使い方

### 参加者

1. サインイン画面で**登録**を選択します。
2. 氏名、メールアドレス、パスワードを入力します。携帯電話番号は任意です。
3. メールアドレス、またはアカウントに追加した任意の携帯電話番号でサインインします。
4. アンケートハブでアンケートを選択し、1 件の回答を送信します。各アカウントが同じアンケートに送信できるのは 1 回だけです。
5. **個人センター**で任意のプロフィール情報とアカウントセキュリティを管理します。

### 教員

1. 管理者が用意した教員アカウントでサインインします。
2. アンケートのタイトルと説明を作成します。
3. 選択式または自由記述式の質問を追加します。選択式には少なくとも 2 つの選択肢が必要です。
4. 回答を受信する前だけ、質問またはアンケートを削除できます。履歴データを保護するため、最初の回答後に質問セットはロックされます。
5. 匿名化された回答を確認し、AI サービスを設定したら AI レポートを生成します。

## AI 分析の設定

AI 分析は教員専用で、少なくとも 1 件の完了回答が必要です。回答数が変わらない間はキャッシュされたレポートを再利用します。新しい未キャッシュのリクエストはレート制限され、設定済みの DeepSeek 互換エンドポイントへ送信されます。

| 設定 | 用途 |
| --- | --- |
| `DEEPSEEK_API_KEY` | AI 分析の生成に必須 |
| `DEEPSEEK_BASE_URL` | API エンドポイント。既定値は `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | モデル名。既定値は `deepseek-chat` |
| `AIQUESTION_ANALYSIS_COOLDOWN_SECONDS` | 未キャッシュ要求の間隔。既定値は 60 秒 |

回答テキストは、設定した AI プロバイダーへ送信されます。適切な組織上の同意を取得し、自由記述の質問で機微な個人情報を収集しないでください。

## デプロイとデータ安全性

| 変数 | 用途 |
| --- | --- |
| `AIQUESTION_SECRET_KEY` | 必須のセッション署名シークレット。32 文字以上 |
| `AIQUESTION_DATABASE` | SQLite データベースファイルのパス |
| `AIQUESTION_SESSION_COOKIE_SECURE` | HTTPS デプロイでは `true` に設定 |
| `AIQUESTION_HOST` / `AIQUESTION_PORT` | リッスンアドレスとポート |

HTTPS では `AIQUESTION_SESSION_COOKIE_SECURE=true` を設定し、アプリケーションまたは信頼できるリバースプロキシで TLS を終端してください。`data/survey_system.db` は定期的にバックアップしてください。起動時に、アプリケーションはサポート対象の旧バージョン列とインデックスを安全に追加します。あいまいな重複データを検出した場合、データを削除せず手動確認のため停止します。

## プロジェクト構成

```text
run.py                              # アプリケーションのエントリーポイント
questionnaire_app/
|-- application.py                  # Flask ファクトリーと管理者 CLI コマンド
|-- configuration/                  # YAML と環境設定
|-- domain/                         # SQLAlchemy エンティティ
|-- persistence/                    # SQLite セッションと安全なスキーマ移行
|-- services/                       # アカウント、アンケート、AI キャッシュの業務ルール
|-- web/                            # 認証、アカウント、アンケート、分析、エラーのルート
|-- templates/                      # auth/、accounts/、surveys/、analysis/、errors/、layouts/
|-- static/css/                     # 共通ブラウザスタイル
|-- security.py                     # セッション、ロール、CSRF ミドルウェア
`-- database.py / models.py / ...   # 薄い後方互換のインポート窓口
data/                               # Git で無視される SQLite 業務データ
config.example.yaml                 # 機密情報を含まない共有可能な設定テンプレート
```

新しいコードは、上記の責務が明確なモジュールからインポートしてください。ルートの互換窓口は、移行中の古いスクリプトと拡張機能を維持します。

プロジェクトルートの `scripts/seed_demo_data.py` はローカルデモデータを作成します。`scripts/reset_database.py` は、確認後に明示的に設定されたローカルデータベースをリセットします。

## テスト

```bash
python -m unittest discover -s tests -v
```

テストスイートは、アカウントの権限境界、登録とサインイン、プロフィール更新、パスワード変更、アンケート送信、質問ロック、AI 分析、旧スキーマ移行を対象としています。
