<div align="center">
  <img src="static/mark.svg" width="64" height="64" alt="">
  <h1>AIQuestion</h1>
  <p><strong>面向课堂的自托管问卷系统，支持答卷统计与 AI 分析</strong></p>
  <p>Rust &nbsp;·&nbsp; Axum &nbsp;·&nbsp; SQLite &nbsp;·&nbsp; MiniJinja</p>
  <p><a href="README.md">English</a> &nbsp;·&nbsp; <strong>简体中文</strong> &nbsp;·&nbsp; <a href="README_zh-HK.md">繁體中文（香港）</a> &nbsp;·&nbsp; <a href="README_ja.md">日本語</a> &nbsp;·&nbsp; <a href="README_fr.md">Français</a> &nbsp;·&nbsp; <a href="README_ru.md">Русский</a> &nbsp;·&nbsp; <a href="README_de.md">Deutsch</a></p>
</div>

![教师工作台，展示问卷、答卷数量和锁定状态](docs/images/dashboard.png)

教师可以用 AIQuestion 收集课后反馈，逐份阅读回答，了解学生在哪些环节需要帮助。参与者用手机或电脑打开网页即可填写。

- **设计问卷**　组合单选题和问答题，逐项添加选项，预览填写效果。收到第一份答卷后，题目自动锁定。
- **参与调研**　使用邮箱注册，可绑定中国大陆手机号登录。填写时实时显示进度，每人每份问卷只能提交一次，所有回答在同一事务中保存。
- **查看反馈**　按标题搜索问卷，查看答卷数量和提交详情。教师可以看到参与者姓名。

<details>
<summary>查看登录页和手机端问卷</summary>

![登录页](docs/images/login.png)

<p align="center">
  <img src="docs/images/library.png" alt="手机端问卷广场" width="38%">
  &nbsp;&nbsp;
  <img src="docs/images/survey.png" alt="手机端填写问卷" width="38%">
</p>

</details>

<details>
<summary>查看分析报告示例（AI 内容为模拟数据）</summary>

![查看分析报告示例（AI 内容为模拟数据）](docs/images/report.png)

</details>

## 本地体验

安装 [Rust 稳定版和 Cargo](https://rustup.rs/) 以及 OpenSSL。在项目根目录用 Bash 或 Zsh 运行以下命令。演示使用独立的 SQLite 文件，并关闭外部 AI 请求。

在 Debian 或 Ubuntu 上编译还需要 C 编译器、`pkg-config` 和 `libssl-dev`。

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

| 角色 | 邮箱或手机号 | 密码 |
| --- | --- | --- |
| 教师 | `demo.teacher@aiquestion.local` | `DemoPassword!2026` |
| 参与者 | `demo.participant01@aiquestion.local` / `13900000001` | `DemoPassword!2026` |

首次运行会创建 1 名教师、12 名参与者、3 份问卷和 36 份答卷。再次运行只补齐缺失的演示记录。以上公开账号仅供本机体验。

建议先用教师账号打开「查看答卷」。演示参与者已完成全部问卷，想体验填写流程可以退出后点「注册参与」，新建一个账号。按 `Ctrl+C` 停止演示。

## 创建自己的问卷

将 [`config.example.yaml`](config.example.yaml) 复制为 `config.yaml`。运行 `openssl rand -hex 32` 生成随机密钥，将结果用引号包起来填入 `application.secret_key`，或设置环境变量 `AIQUESTION_SECRET_KEY`。重启时复用同一密钥，不要将它提交到仓库。

在项目根目录执行以下命令。创建教师时按提示输入姓名、邮箱和至少 12 个字符的密码。网页注册只能创建参与者账户。

```bash
cargo build --release --locked
./target/release/aiquestion create-teacher
./target/release/aiquestion serve
```

程序内嵌页面模板和静态资源，修改后需要重新编译。部署到 HTTPS 环境时，由反向代理处理 TLS，并设置 `AIQUESTION_SESSION_COOKIE_SECURE=true`。升级前请备份数据库。

## AI 分析（可选）

设置 `DEEPSEEK_API_KEY` 并重启服务。收到答卷后，教师可进入「查看答卷」，点击「生成分析报告」。系统在本地统计每个选项的人数，模型负责归纳反馈、提出改进措施和学生支持建议。回答条数不变时，系统优先使用已缓存的结构化报告。每位教师发起新分析请求时都有冷却时间。

配置的 AI 服务会收到问卷标题、说明、题目和回答文本。系统不会附加账户资料，但参与者可能在自由回答中写入身份信息。请先征得参与者同意，并避免收集敏感内容。

## 配置参考

环境变量优先于 YAML。相对路径以程序启动时的工作目录为准。

| 环境变量 | 默认值 |
| --- | --- |
| `AIQUESTION_CONFIG_FILE` | [`config.yaml`](config.example.yaml) |
| `AIQUESTION_DATABASE` | `data/survey_system.db` |
| `AIQUESTION_HOST` / `AIQUESTION_PORT` | `127.0.0.1` / `5000` |
| `AIQUESTION_SECRET_KEY` | 启动服务时必填，至少 32 个字符 |
| `AIQUESTION_SESSION_COOKIE_SECURE` | `false` |
| `AIQUESTION_MAX_REQUEST_BYTES` | `1048576` (1 MiB) |
| `DEEPSEEK_API_KEY` | 未启用 |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | `deepseek-chat` |
| `AIQUESTION_ANALYSIS_COOLDOWN_SECONDS` | `60` s |

## 账户与数据管理

运行 `./target/release/aiquestion reset-teacher-password` 重置教师密码。使用 `./target/release/aiquestion --help` 查看全部命令。

> [!WARNING]
> 删除问卷会同时删除关联答卷和报告。若要永久删除当前配置的整个数据库和 SQLite 辅助文件，请先停止服务、核对路径并备份，再运行 `./target/release/aiquestion reset-database --confirm`。

## 开发与测试

可从 [HTTP 路由](src/web/mod.rs)、[问卷规则](src/surveys.rs)、[分析服务](src/analysis.rs) 和 [数据库结构](src/schema.sql) 开始阅读代码。测试使用临时数据库和本地模拟 AI 接口，无需 API 密钥。

```bash
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
```
