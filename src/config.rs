use anyhow::{Context, Result, bail, ensure};
use serde_yaml_ng::Value;
use std::{env, fs, path::PathBuf};

pub struct Config {
    pub db: PathBuf,
    pub host: String,
    pub port: u16,
    pub secret: String,
    pub secure: bool,
    pub max_bytes: usize,
    pub debug: bool,
    pub api_key: String,
    pub base_url: String,
    pub model: String,
    pub cooldown: i64,
}

fn expand(path: String) -> PathBuf {
    if let Some(rest) = path.strip_prefix("~/")
        && let Some(home) = env::home_dir()
    {
        return home.join(rest);
    }
    PathBuf::from(path)
}

impl Config {
    pub fn ai_enabled(&self) -> bool {
        let key = self.api_key.trim();
        !key.is_empty() && key != "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
    }

    pub fn load() -> Result<Self> {
        let path =
            expand(env::var("AIQUESTION_CONFIG_FILE").unwrap_or_else(|_| "config.yaml".into()));
        let yaml: Value = match fs::read_to_string(&path) {
            Ok(text) => serde_yaml_ng::from_str(&text).context("无法解析 YAML 配置")?,
            Err(e)
                if e.kind() == std::io::ErrorKind::NotFound
                    && env::var_os("AIQUESTION_CONFIG_FILE").is_none() =>
            {
                Value::Null
            }
            Err(e) => return Err(e).with_context(|| format!("无法读取 {}", path.display())),
        };
        ensure!(
            yaml.is_null() || yaml.is_mapping(),
            "配置文件必须是 YAML 映射"
        );
        let get = |key: &str, section: &str, field: &str, default: &str| -> Result<String> {
            if let Ok(v) = env::var(key) {
                return Ok(v);
            }
            Ok(match &yaml[section][field] {
                Value::String(s) => s.clone(),
                Value::Number(n) => n.to_string(),
                Value::Bool(b) => b.to_string(),
                Value::Null => default.to_owned(),
                _ => bail!("无效配置 {section}.{field}"),
            })
        };
        let app = |key: &str, field: &str, default: &str| get(key, "application", field, default);
        let flag = |s: String| {
            matches!(
                s.trim().to_ascii_lowercase().as_str(),
                "1" | "yes" | "on" | "true"
            )
        };
        let conf = Self {
            db: expand(get(
                "AIQUESTION_DATABASE",
                "database",
                "path",
                "data/survey_system.db",
            )?),
            host: app("AIQUESTION_HOST", "host", "127.0.0.1")?,
            port: app("AIQUESTION_PORT", "port", "5000")?
                .parse()
                .context("无效端口")?,
            secret: app("AIQUESTION_SECRET_KEY", "secret_key", "")?,
            secure: flag(app(
                "AIQUESTION_SESSION_COOKIE_SECURE",
                "session_cookie_secure",
                "false",
            )?),
            debug: flag(app("FLASK_DEBUG", "debug", "false")?),
            max_bytes: app(
                "AIQUESTION_MAX_REQUEST_BYTES",
                "max_request_bytes",
                "1048576",
            )?
            .parse()
            .context("无效请求大小")?,
            api_key: get("DEEPSEEK_API_KEY", "ai", "api_key", "")?,
            base_url: get(
                "DEEPSEEK_BASE_URL",
                "ai",
                "base_url",
                "https://api.deepseek.com",
            )?,
            model: get("DEEPSEEK_MODEL", "ai", "model", "deepseek-chat")?,
            cooldown: get(
                "AIQUESTION_ANALYSIS_COOLDOWN_SECONDS",
                "ai",
                "analysis_cooldown_seconds",
                "60",
            )?
            .parse()
            .context("无效冷却时间")?,
        };
        ensure!(
            conf.port > 0 && conf.max_bytes > 0 && conf.cooldown > 0,
            "端口、请求大小与冷却时间必须为正整数"
        );
        ensure!(!conf.db.as_os_str().is_empty(), "数据库路径不能为空");
        Ok(conf)
    }
}
