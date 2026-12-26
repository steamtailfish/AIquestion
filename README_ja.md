<div align="center">
  <img src="static/mark.svg" width="64" height="64" alt="">
  <h1>AIQuestion</h1>
  <p><strong>授業の感想を集めて分析できるセルフホスト型アンケート</strong></p>
  <p>Rust &nbsp;·&nbsp; Axum &nbsp;·&nbsp; SQLite &nbsp;·&nbsp; MiniJinja</p>
  <p><a href="README.md">English</a> &nbsp;·&nbsp; <a href="README_ZH.md">简体中文</a> &nbsp;·&nbsp; <a href="README_zh-HK.md">繁體中文（香港）</a> &nbsp;·&nbsp; <strong>日本語</strong> &nbsp;·&nbsp; <a href="README_fr.md">Français</a> &nbsp;·&nbsp; <a href="README_ru.md">Русский</a> &nbsp;·&nbsp; <a href="README_de.md">Deutsch</a></p>
</div>

![教員用ダッシュボードと回答数](docs/images/dashboard.png)

授業後の感想を集め、回答を一人ずつ読んだり、選択肢別の集計を確認したりできます。パソコンとスマートフォンに対応しています。画面の表示言語は簡体字中国語です。

- **作成**　単一選択式と自由記述式の設問を組み合わせてプレビューできます。最初の回答を受け取ると設問がロックされます。
- **回答**　参加者はメールアドレスで登録し、中国本土の携帯電話番号もログインに使えます。回答の進捗が表示され、送信時には全項目が 1 回のトランザクションで保存されます。送信は各アンケートにつき 1 人 1 回です。
- **確認**　教員はタイトルで検索し、回答数、参加者名、回答の詳細を確認できます。

<details>
<summary>ログイン画面とスマートフォンでの回答画面</summary>

![ログイン](docs/images/login.png)

<p align="center">
  <img src="docs/images/library.png" alt="スマートフォン用の一覧" width="38%">
  &nbsp;&nbsp;
  <img src="docs/images/survey.png" alt="回答フォーム" width="38%">
</p>

</details>

<details>
<summary>分析レポートの例（AI の出力は模擬データ）</summary>

![分析レポートの例（AI の出力は模擬データ）](docs/images/report.png)

</details>

## ローカルで試す

[安定版 Rust と Cargo](https://rustup.rs/) および OpenSSL を用意し、プロジェクトのルートで次のコマンドを Bash または Zsh で実行します。デモ専用の SQLite ファイルを使い、外部 AI への送信を無効にします。

Debian と Ubuntu では C コンパイラ、`pkg-config`、`libssl-dev` も必要です。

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

| 役割 | メールアドレスまたは携帯電話番号 | パスワード |
| --- | --- | --- |
| 教員 | `demo.teacher@aiquestion.local` | `DemoPassword!2026` |
| 参加者 | `demo.participant01@aiquestion.local` / `13900000001` | `DemoPassword!2026` |

空のデータベースには教員 1 人、参加者 12 人、アンケート 3 件、回答 36 件が作成されます。再実行時は不足分だけを追加します。公開されている認証情報はローカルのデモ専用です。

デモ参加者は全件回答済みです。回答を試すには新しく参加者を登録してください。デモは `Ctrl+C` で停止できます。

## 自分のアンケートを作成する

[`config.example.yaml`](config.example.yaml) を `config.yaml` にコピーします。`openssl rand -hex 32` で秘密鍵を生成し、引用符で囲んで `application.secret_key` に保存するか、環境変数 `AIQUESTION_SECRET_KEY` を設定します。鍵は再起動後も同じものを使い、リポジトリに含めないでください。

ルートで次のコマンドを実行し、教員名、メールアドレス、12 文字以上のパスワードを入力します。ブラウザーから登録できるのは参加者のみです。

```bash
cargo build --release --locked
./target/release/aiquestion create-teacher
./target/release/aiquestion serve
```

テンプレートと静的ファイルは実行ファイルに組み込まれます。変更後は再ビルドしてください。HTTPS ではリバースプロキシで TLS を終端し、`AIQUESTION_SESSION_COOKIE_SECURE=true` を設定します。更新前にデータベースをバックアップしてください。

## AI 分析（任意）

`DEEPSEEK_API_KEY` を設定して再起動します。回答が届いたら、教員は「查看答卷」から「生成分析报告」を選びます。選択肢ごとの人数はローカルで集計し、モデルは回答を要約して授業改善や学習支援を提案します。回答の総数が同じ間は構造化レポートを再利用します。新しい分析の実行間隔は教員ごとに制限されます。

AI サービスに送信するのはタイトル、説明、設問、回答文です。アカウント情報は添付しませんが、自由記述から個人を特定できる場合があります。事前に同意を得て、機密情報の収集を避けてください。

## 設定一覧

環境変数は YAML より優先されます。相対パスの基準は起動時の作業ディレクトリです。

| 環境変数 | 既定値 |
| --- | --- |
| `AIQUESTION_CONFIG_FILE` | [`config.yaml`](config.example.yaml) |
| `AIQUESTION_DATABASE` | `data/survey_system.db` |
| `AIQUESTION_HOST` / `AIQUESTION_PORT` | `127.0.0.1` / `5000` |
| `AIQUESTION_SECRET_KEY` | サーバーの起動に必須、32 文字以上 |
| `AIQUESTION_SESSION_COOKIE_SECURE` | `false` |
| `AIQUESTION_MAX_REQUEST_BYTES` | `1048576` (1 MiB) |
| `DEEPSEEK_API_KEY` | 無効 |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | `deepseek-chat` |
| `AIQUESTION_ANALYSIS_COOLDOWN_SECONDS` | `60` s |

## アカウントとデータの管理

教員のパスワード変更には `./target/release/aiquestion reset-teacher-password`、コマンド一覧の表示には `./target/release/aiquestion --help` を使います。

> [!WARNING]
> アンケートを削除すると回答とレポートも消えます。設定したデータベース全体と SQLite の関連ファイルを完全に削除する場合は、サーバーを停止し、パスを確認してバックアップを取った後に `./target/release/aiquestion reset-database --confirm` を実行します。

## 開発とテスト

[ルーティング](src/web/mod.rs)、[アンケート](src/surveys.rs)、[分析](src/analysis.rs)、[スキーマ](src/schema.sql) を参照してください。テストは一時データベースとローカルの模擬 AI サーバーを使うため、API キーは不要です。

```bash
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
```
