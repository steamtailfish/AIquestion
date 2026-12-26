<div align="center">
  <img src="static/mark.svg" width="64" height="64" alt="">
  <h1>AIQuestion</h1>
  <p><strong>自行託管的課堂問卷系統，支援回覆統計及 AI 分析</strong></p>
  <p>Rust &nbsp;·&nbsp; Axum &nbsp;·&nbsp; SQLite &nbsp;·&nbsp; MiniJinja</p>
  <p><a href="README.md">English</a> &nbsp;·&nbsp; <a href="README_ZH.md">简体中文</a> &nbsp;·&nbsp; <strong>繁體中文（香港）</strong> &nbsp;·&nbsp; <a href="README_ja.md">日本語</a> &nbsp;·&nbsp; <a href="README_fr.md">Français</a> &nbsp;·&nbsp; <a href="README_ru.md">Русский</a> &nbsp;·&nbsp; <a href="README_de.md">Deutsch</a></p>
</div>

![教師工作台、問卷及回覆數目](docs/images/dashboard.png)

教師可收集課堂意見、逐份檢閱回覆，了解學生的學習需要。參與者可用手機或電腦填寫問卷。網頁介面採用簡體中文。

- **設計問卷**　加入單選題及問答題，逐項新增選項並預覽問卷。收到首份回覆後，系統會鎖定題目。
- **參與調查**　以電郵註冊，亦可綁定中國內地手機號碼登入。填寫時可查看進度。每人每份問卷只可提交一次，系統會在同一筆交易中儲存全部答案。
- **檢視意見**　按標題搜尋問卷，查看回覆數目及內容。教師可以看到參與者姓名。

<details>
<summary>查看登入頁及手機版問卷</summary>

![登入頁](docs/images/login.png)

<p align="center">
  <img src="docs/images/library.png" alt="手機版問卷廣場" width="38%">
  &nbsp;&nbsp;
  <img src="docs/images/survey.png" alt="用手機填寫問卷" width="38%">
</p>

</details>

<details>
<summary>查看分析報告範例（AI 內容為模擬資料）</summary>

![查看分析報告範例（AI 內容為模擬資料）](docs/images/report.png)

</details>

## 本機試用

安裝 [Rust 穩定版及 Cargo](https://rustup.rs/) 和 OpenSSL，在專案根目錄以 Bash 或 Zsh 執行以下指令。示範使用獨立的 SQLite 檔案，並停用外部 AI 請求。

在 Debian 或 Ubuntu 上編譯亦需要 C 編譯器、`pkg-config` 及 `libssl-dev`。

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

| 身分 | 電郵或手機號碼 | 密碼 |
| --- | --- | --- |
| 教師 | `demo.teacher@aiquestion.local` | `DemoPassword!2026` |
| 參與者 | `demo.participant01@aiquestion.local` / `13900000001` | `DemoPassword!2026` |

首次執行會建立 1 名教師、12 名參與者、3 份問卷及 36 份回覆。再次執行只會補回缺少的示範記錄。以上公開帳戶僅供本機試用。

示範參與者已完成所有問卷。如想試填，請註冊新帳戶。按 `Ctrl+C` 停止示範。

## 建立自己的問卷

將 [`config.example.yaml`](config.example.yaml) 複製為 `config.yaml`。以 `openssl rand -hex 32` 產生隨機密鑰，加上引號後填入 `application.secret_key`，或設定環境變數 `AIQUESTION_SECRET_KEY`。重新啟動時請沿用同一密鑰，切勿將密鑰提交至程式碼儲存庫。

在專案根目錄執行以下指令。按提示輸入教師姓名、電郵及最少 12 個字元的密碼。網上註冊只可建立參與者帳戶。

```bash
cargo build --release --locked
./target/release/aiquestion create-teacher
./target/release/aiquestion serve
```

範本及靜態資源已嵌入執行檔，修改後請重新編譯。部署 HTTPS 時請透過反向代理處理 TLS，並設定 `AIQUESTION_SESSION_COOKIE_SECURE=true`。升級前請備份資料庫。

## AI 分析（選用）

設定 `DEEPSEEK_API_KEY` 並重新啟動。收到回覆後，教師可在「查看答卷」選擇「生成分析报告」。系統在本機統計各選項的人數，模型負責歸納意見及提出教學建議。答案總數不變時會重用已快取的結構化報告。每位教師兩次新分析請求之間有等候時間。

AI 服務會收到問卷標題、說明、題目及答案文字。系統不會附上帳戶資料，但文字答案可能包含個人資料。請先取得同意，並避免收集敏感內容。

## 設定參考

環境變數優先於 YAML。相對路徑以程式啟動時的工作目錄為準。

| 環境變數 | 預設值 |
| --- | --- |
| `AIQUESTION_CONFIG_FILE` | [`config.yaml`](config.example.yaml) |
| `AIQUESTION_DATABASE` | `data/survey_system.db` |
| `AIQUESTION_HOST` / `AIQUESTION_PORT` | `127.0.0.1` / `5000` |
| `AIQUESTION_SECRET_KEY` | 啟動服務時必填，最少 32 個字元 |
| `AIQUESTION_SESSION_COOKIE_SECURE` | `false` |
| `AIQUESTION_MAX_REQUEST_BYTES` | `1048576` (1 MiB) |
| `DEEPSEEK_API_KEY` | 未啟用 |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | `deepseek-chat` |
| `AIQUESTION_ANALYSIS_COOLDOWN_SECONDS` | `60` s |

## 帳戶及資料管理

執行 `./target/release/aiquestion reset-teacher-password` 重設教師密碼。使用 `./target/release/aiquestion --help` 查看所有指令。

> [!WARNING]
> 刪除問卷亦會刪除相關回覆及報告。如要永久刪除目前設定的整個資料庫及 SQLite 輔助檔案，請先停止服務、核對路徑及備份，再執行 `./target/release/aiquestion reset-database --confirm`。

## 開發與測試

可參閱 [HTTP 路由](src/web/mod.rs)、[問卷邏輯](src/surveys.rs)、[分析服務](src/analysis.rs) 及 [資料庫結構](src/schema.sql)。測試使用暫存資料庫及本機模擬 AI 服務，毋須 API 密鑰。

```bash
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
```
