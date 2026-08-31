<div align="center">

# 智能化问卷调研系统

**开放反馈问卷 · 结构化 AI 分析**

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

一个基于 Flask、SQLite 和 DeepSeek 的问卷调研系统。参与者可自主注册、浏览并填写开放问卷；教师可创建问卷、查看答卷并生成结构化 AI 分析报告。

## 功能概览

- 参与者自主注册：无需教师开通账户，可选填手机号。
- 邮箱或手机号登录：手机号采用中国大陆 11 位手机号规则。
- 角色隔离：教师管理问卷与分析，参与者只能填写问卷。
- 个人中心：维护邮箱、手机号、学校、生日、学号 / 工号、地区等资料。
- 独立密码页：修改密码需输入原密码、新密码和确认新密码。
- 问卷编辑：支持选择题、问答题、动态添加选项、删除未被作答的题目和预览问卷。
- AI 分析：根据已提交答卷生成模块化洞察、行动建议和选择题统计图。
- 安全措施：密码哈希、CSRF 防护、答卷原子提交、角色权限检查和 AI 请求频率限制。

## 快速开始

### 1. 创建 Python 3.11 Conda 环境

以下命令适用于 Bash（Linux、macOS、Git Bash 或 WSL）：

```bash
conda create -n aiquestion python=3.11 -y
conda activate aiquestion
```

### 2. 安装依赖

建议在独立的 Conda 或 Python 虚拟环境中运行：

```bash
python -m pip install -r requirements.txt
```

### 3. 配置系统

将示例配置复制为本地配置文件：

```bash
cp config.example.yaml config.yaml
```

至少设置一个 32 字符以上的会话密钥。生产环境推荐用环境变量保存密钥：

```bash
export AIQUESTION_SECRET_KEY="请替换为长度不少于32字符的随机密钥"
```

如需启用 AI 分析，再设置 DeepSeek 密钥：

```bash
export DEEPSEEK_API_KEY="你的 DeepSeek API Key"
```

不要把真实密钥写入 `config.example.yaml`，也不要提交本地的 `config.yaml`。

### 4. 创建教师账户

教师账户由本机管理员通过命令行创建，公开注册只能创建参与者账户：

```bash
python -m flask --app run:application create-teacher
```

按提示输入教师姓名、邮箱和至少 12 个字符的密码。

如需重置已有教师的密码：

```bash
python -m flask --app run:application reset-teacher-password
```

### 5. 启动系统

```bash
python run.py
```

默认访问地址为 <http://127.0.0.1:5000>。修改代码、模板或目录结构后，请停止旧进程并重新启动服务。

## 一键创建演示数据

首次演示前，可使用以下命令向当前配置的数据库补充演示数据：

```bash
python scripts/seed_demo_data.py
```

脚本会创建 1 个教师账户、12 个参与者账户、3 份问卷、36 份答卷和 144 条回答，并在终端打印登录信息：

| 账户 | 登录邮箱 / 手机号 | 密码 |
| --- | --- | --- |
| 演示教师 | `demo.teacher@aiquestion.local` | `DemoPassword!2026` |
| 演示学生（参与者） | `demo.participant01@aiquestion.local` 或 `13900000001` | `DemoPassword!2026` |

脚本可重复运行：它只补齐缺失的演示记录，不会删除或覆盖现有账户、问卷和答卷。演示密码是公开测试密码，仅限本地功能展示，不能用于生产环境。

## 一键重置当前数据库

> **警告：此操作不可恢复。** 请先停止 Flask 服务，并在需要保留数据时先备份 `data/survey_system.db`。

以下命令会永久删除当前 `config.yaml` 或 `AIQUESTION_DATABASE` 所指向的 SQLite 数据库，以及该数据库的 WAL、SHM、Journal 辅助文件：

```bash
python scripts/reset_database.py --confirm
```

`--confirm` 是防止误删所需的显式确认参数。删除后下一次执行 `python run.py` 会自动创建空数据库结构；需要演示数据时，再运行 `python scripts/seed_demo_data.py`。

## 使用说明

### 参与者

1. 在登录页选择“注册参与”。
2. 填写姓名、邮箱和密码；手机号可不填。
3. 使用邮箱或已绑定手机号登录。
4. 在“问卷广场”选择问卷并提交答卷。同一账户对同一份问卷只能提交一次。
5. 在“个人中心”补充或修改资料。手机号、学校、生日、学号 / 工号、地区均为选填。

### 教师

1. 使用管理员创建的教师账户登录。
2. 在“新建问卷”创建标题和说明。
3. 进入题目编辑页，持续添加选择题或问答题；选择题至少需要两个选项。
4. 未收到答卷时可删除题目或整份问卷；收到答卷后题目会锁定，以保护历史数据。
5. 在“查看答卷”中阅读匿名答卷，并在配置 AI 密钥后生成 AI 分析报告。

## AI 分析配置

AI 分析仅对教师开放，且问卷至少需要一份答卷。系统优先读取相同答卷数量下的缓存报告；产生新报告时会调用配置的 DeepSeek 兼容接口。

| 配置项 | 作用 |
| --- | --- |
| `DEEPSEEK_API_KEY` | AI 分析必需的 API 密钥 |
| `DEEPSEEK_BASE_URL` | 接口地址，默认 `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | 模型名称，默认 `deepseek-chat` |
| `AIQUESTION_ANALYSIS_COOLDOWN_SECONDS` | 未命中缓存时的请求间隔，默认 60 秒 |

答卷文本会发送给配置的 AI 服务。使用前请取得必要的机构授权与参与者知情同意，避免在问答题中收集敏感个人信息。

## 项目结构

```text
questionnaire_app/
├─ application.py              # Flask 工厂与教师账户 CLI
├─ configuration/              # YAML / 环境变量配置
├─ domain/                     # SQLAlchemy 数据模型
├─ persistence/                # SQLite 会话与兼容迁移
├─ services/                   # 账户、问卷、AI 缓存业务规则
├─ web/                        # 登录、个人中心、问卷、分析、错误页路由
├─ templates/                  # 按功能分类的页面模板
│  ├─ auth/ accounts/ surveys/ analysis/ errors/ layouts/
└─ static/css/                 # 页面样式
```

根目录中的 `database.py`、`models.py`、`routes.py`、`settings.py`、`survey_service.py` 是兼容转发模块；新增代码应从对应的分层目录导入。

项目根目录的 `scripts/seed_demo_data.py` 用于创建本地演示数据，`scripts/reset_database.py` 用于明确确认后的本地数据库重置。

## 配置与数据

- 数据库默认保存到 `data/survey_system.db`，可用 `AIQUESTION_DATABASE` 修改路径。
- 启动时会安全补齐缺少的列和唯一索引；若发现无法自动判断的重复数据，系统会停止并提示人工核对，不会擅自删除数据。
- 生产 HTTPS 环境应设置 `AIQUESTION_SESSION_COOKIE_SECURE=true`。
- 请定期备份 SQLite 数据库文件，不要把业务数据库提交到代码仓库。

## 测试

```bash
python -m unittest discover -s tests -v
```

测试覆盖账户权限、注册与登录、个人中心、密码修改、问卷提交、题目锁定、AI 分析以及旧数据库迁移。

英文部署说明见 [README.md](README.md)。
