<div align="center">

# AI 問卷調查系統

**開放式回饋問卷 · 結構化 AI 分析**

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

一個以 Flask、SQLite 及 DeepSeek 建置、用於收集開放回饋的問卷平台。參與者可自行註冊及填寫問卷；教師可建立問卷、檢閱回覆，並產生結構化 AI 分析報告。

## 功能

- 開放參與者自行註冊；教師帳戶僅由受信任的本機管理員建立。
- 可使用電郵地址或可選填的中國內地手機號碼登入。
- 個人中心可管理電郵、手機號碼、學校、生日、學號／員工編號及地區；除電郵外均為可選資料。
- 獨立的更改密碼流程，必須輸入目前密碼、新密碼及確認新密碼。
- 嚴格區分教師與參與者的存取權限。
- 支援選擇題和自由文字題、動態編輯選項、問卷預覽，以及安全刪除尚未收到回覆的題目。
- 提供結構化 AI 洞見、建議、支援建議及選擇題圖表。
- 包含密碼雜湊、CSRF 檢查、原子提交、回覆鎖定、AI 報告快取及請求冷卻時間。

## 快速開始

### 1. 建立 Python 3.11 Conda 環境

以下指令使用 Bash（Linux、macOS、Git Bash 或 WSL）：

```bash
conda create -n aiquestion python=3.11 -y
conda activate aiquestion
```

### 2. 安裝相依套件

請使用獨立的 Conda 或 Python 虛擬環境：

```bash
python -m pip install -r requirements.txt
```

### 3. 設定應用程式

由安全的範例建立本機設定檔：

```bash
cp config.example.yaml config.yaml
```

設定至少 32 個字元的高強度工作階段密鑰。部署時建議使用環境變數：

```bash
export AIQUESTION_SECRET_KEY="replace-with-a-unique-random-secret-of-at-least-32-characters"
```

如要啟用 AI 分析，也請設定 DeepSeek API 密鑰：

```bash
export DEEPSEEK_API_KEY="your-deepseek-api-key"
```

請勿把真實憑證放入 `config.example.yaml`，亦請勿提交本機的 `config.yaml`。

### 4. 建立教師帳戶

公開註冊只會建立參與者帳戶。請在受信任的本機電腦建立教師帳戶：

```bash
python -m flask --app run:application create-teacher
```

該指令會要求輸入教師姓名、電郵地址及最少 12 個字元的密碼。如要重設舊有教師的密碼：

```bash
python -m flask --app run:application reset-teacher-password
```

### 5. 執行應用程式

```bash
python run.py
```

開啟 <http://127.0.0.1:5000>。修改 Python 模組、範本或靜態資產後，請停止並重新啟動 Flask 程序。

## 一鍵建立示範資料

本機示範前，可用以下指令為目前設定的資料庫填入範例資料：

```bash
python scripts/seed_demo_data.py
```

此指令碼會建立一名教師、12 名參與者、三份問卷、36 份已完成的問卷提交及 144 個答案，並印出本機示範登入資料：

| 帳戶 | 電郵地址／手機號碼 | 密碼 |
| --- | --- | --- |
| 示範教師 | `demo.teacher@aiquestion.local` | `DemoPassword!2026` |
| 示範學生（參與者） | `demo.participant01@aiquestion.local` 或 `13900000001` | `DemoPassword!2026` |

此指令碼可重複執行：只會新增缺少的示範紀錄，絕不會刪除或覆寫現有帳戶、問卷或答案。這些是僅供本機開發的公開示範憑證，絕不可用於正式環境。

## 一鍵重設目前資料庫

> **警告：此操作無法還原。** 請先停止 Flask 伺服器；如需保留資料，請備份 `data/survey_system.db`。

以下指令會永久刪除 `config.yaml` 或 `AIQUESTION_DATABASE` 所選取的 SQLite 資料庫，連同其 WAL、SHM 及 journal 附屬檔案：

```bash
python scripts/reset_database.py --confirm
```

刻意要求使用 `--confirm`，以防止意外刪除。下一次執行 `python run.py` 時會自動建立空白綱要；需要示範資料時，再執行 `python scripts/seed_demo_data.py`。

## 如何使用系統

### 參與者

1. 在登入頁選擇**註冊**。
2. 輸入姓名、電郵地址及密碼；手機號碼可選填。
3. 使用電郵地址或帳戶已加入的任何手機號碼登入。
4. 在問卷中心選擇問卷並提交一次回覆；每個帳戶只能就同一份問卷提交一次。
5. 使用**個人中心**管理可選的個人資料及帳戶安全設定。

### 教師

1. 使用由管理員建立的教師帳戶登入。
2. 建立問卷標題及說明。
3. 加入選擇題或自由文字題；選擇題至少需要兩個選項。
4. 只有在收到回覆前才能刪除題目或問卷。為保護歷史資料，收到第一份回覆後題目組合會鎖定。
5. 檢閱去識別化回覆，並於完成 AI 服務設定後產生 AI 報告。

## AI 分析設定

AI 分析僅限教師使用，且最少需要一份已完成回覆。只要答案數目沒有改變，應用程式會重用快取報告；新的未快取請求會受到速率限制，並傳送至已設定、與 DeepSeek 相容的端點。

| 設定 | 用途 |
| --- | --- |
| `DEEPSEEK_API_KEY` | 產生 AI 分析所需 |
| `DEEPSEEK_BASE_URL` | API 端點；預設為 `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | 模型名稱；預設為 `deepseek-chat` |
| `AIQUESTION_ANALYSIS_COOLDOWN_SECONDS` | 未快取請求之間的間隔；預設為 60 秒 |

答案文字會傳送至已設定的 AI 服務供應商。請取得適當的機構同意，並避免在自由文字題收集敏感個人資料。

## 部署及資料安全

| 變數 | 用途 |
| --- | --- |
| `AIQUESTION_SECRET_KEY` | 必需的工作階段簽署密鑰；最少 32 個字元 |
| `AIQUESTION_DATABASE` | SQLite 資料庫檔案路徑 |
| `AIQUESTION_SESSION_COOKIE_SECURE` | HTTPS 部署時設定為 `true` |
| `AIQUESTION_HOST` / `AIQUESTION_PORT` | 監聽位址及連接埠 |

使用 HTTPS 時，請設定 `AIQUESTION_SESSION_COOKIE_SECURE=true`，並在應用程式或受信任的反向代理終止 TLS。請定期備份 `data/survey_system.db`。啟動時，應用程式會安全地新增受支援的舊版欄位和索引；如發現含糊的重複資料，會停止讓人手檢閱，而不會刪除資料。

## 專案結構

```text
run.py                              # 應用程式進入點
questionnaire_app/
|-- application.py                  # Flask factory 及管理員 CLI 指令
|-- configuration/                  # YAML 及環境設定
|-- domain/                         # SQLAlchemy 實體
|-- persistence/                    # SQLite 工作階段及安全綱要遷移
|-- services/                       # 帳戶、問卷及 AI 快取商業規則
|-- web/                            # 認證、帳戶、問卷、分析及錯誤路由
|-- templates/                      # auth/、accounts/、surveys/、analysis/、errors/、layouts/
|-- static/css/                     # 共用瀏覽器樣式
|-- security.py                     # 工作階段、角色及 CSRF 中介層
`-- database.py / models.py / ...   # 薄型向後相容匯入介面
data/                               # 已忽略的 SQLite 業務資料
config.example.yaml                 # 不含機密、可分享的設定範本
```

新增程式碼應從以上職責明確的模組匯入。根目錄的相容介面讓舊有指令碼及擴充功能可在遷移期間繼續使用。

專案根目錄的 `scripts/seed_demo_data.py` 會建立本機示範資料。`scripts/reset_database.py` 會在確認後重設明確指定的本機資料庫。

## 測試

```bash
python -m unittest discover -s tests -v
```

測試套件涵蓋帳戶權限界線、註冊及登入、個人資料更新、密碼更改、問卷提交、題目鎖定、AI 分析及舊版綱要遷移。
