"""Runtime settings loaded from YAML and optional environment overrides."""

import os
from pathlib import Path
from typing import Any

import yaml


PROJECT_DIRECTORY = Path(__file__).resolve().parents[2]
CONFIGURATION_FILE = Path(
    os.getenv("AIQUESTION_CONFIG_FILE", PROJECT_DIRECTORY / "config.yaml")
).expanduser().resolve()


def _load_yaml_configuration() -> dict[str, Any]:
    if not CONFIGURATION_FILE.is_file():
        return {}
    with CONFIGURATION_FILE.open(encoding="utf-8") as configuration_stream:
        configuration = yaml.safe_load(configuration_stream) or {}
    if not isinstance(configuration, dict):
        raise ValueError(f"配置文件必须是 YAML 映射：{CONFIGURATION_FILE}")
    return configuration


def _get_yaml_value(
    configuration: dict[str, Any], section_name: str, setting_name: str, default: Any
) -> Any:
    section = configuration.get(section_name, {})
    return section.get(setting_name, default) if isinstance(section, dict) else default


def _get_setting(environment_variable: str, yaml_value: Any, default: Any) -> Any:
    return os.getenv(environment_variable, yaml_value if yaml_value is not None else default)


def _as_boolean(value: Any) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _as_port(value: Any) -> int:
    try:
        port = int(value)
    except (TypeError, ValueError) as error:
        raise ValueError("application.port 必须是有效的整数。") from error
    if not 1 <= port <= 65535:
        raise ValueError("application.port 必须在 1 到 65535 之间。")
    return port


def _as_positive_integer(value: Any, setting_name: str) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{setting_name} 必须是正整数。") from error
    if number < 1:
        raise ValueError(f"{setting_name} 必须是正整数。")
    return number


YAML_CONFIGURATION = _load_yaml_configuration()
database_path = _get_setting(
    "AIQUESTION_DATABASE",
    _get_yaml_value(YAML_CONFIGURATION, "database", "path", "data/survey_system.db"),
    "data/survey_system.db",
)
DATABASE_FILE = Path(database_path).expanduser()
if not DATABASE_FILE.is_absolute():
    DATABASE_FILE = PROJECT_DIRECTORY / DATABASE_FILE
DATABASE_FILE = DATABASE_FILE.resolve()
DATABASE_CONNECTION_URL = f"sqlite:///{DATABASE_FILE.as_posix()}"


class ApplicationSettings:
    """Flask configuration derived from YAML with environment overrides."""

    SECRET_KEY = _get_setting(
        "AIQUESTION_SECRET_KEY",
        _get_yaml_value(YAML_CONFIGURATION, "application", "secret_key", ""),
        "",
    )
    DEBUG = _as_boolean(
        _get_setting(
            "FLASK_DEBUG",
            _get_yaml_value(YAML_CONFIGURATION, "application", "debug", False),
            False,
        )
    )
    HOST = _get_setting(
        "AIQUESTION_HOST",
        _get_yaml_value(YAML_CONFIGURATION, "application", "host", "127.0.0.1"),
        "127.0.0.1",
    )
    PORT = _as_port(
        _get_setting(
            "AIQUESTION_PORT",
            _get_yaml_value(YAML_CONFIGURATION, "application", "port", 5000),
            5000,
        )
    )
    SESSION_COOKIE_SECURE = _as_boolean(
        _get_setting(
            "AIQUESTION_SESSION_COOKIE_SECURE",
            _get_yaml_value(YAML_CONFIGURATION, "application", "session_cookie_secure", False),
            False,
        )
    )
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    MAX_CONTENT_LENGTH = _as_positive_integer(
        _get_setting(
            "AIQUESTION_MAX_REQUEST_BYTES",
            _get_yaml_value(YAML_CONFIGURATION, "application", "max_request_bytes", 1_048_576),
            1_048_576,
        ),
        "application.max_request_bytes",
    )
    ANALYSIS_COOLDOWN_SECONDS = _as_positive_integer(
        _get_setting(
            "AIQUESTION_ANALYSIS_COOLDOWN_SECONDS",
            _get_yaml_value(YAML_CONFIGURATION, "ai", "analysis_cooldown_seconds", 60),
            60,
        ),
        "ai.analysis_cooldown_seconds",
    )
    DEEPSEEK_API_KEY = _get_setting(
        "DEEPSEEK_API_KEY",
        _get_yaml_value(YAML_CONFIGURATION, "ai", "api_key", ""),
        "",
    ) or None
    DEEPSEEK_BASE_URL = _get_setting(
        "DEEPSEEK_BASE_URL",
        _get_yaml_value(YAML_CONFIGURATION, "ai", "base_url", "https://api.deepseek.com"),
        "https://api.deepseek.com",
    )
    DEEPSEEK_MODEL = _get_setting(
        "DEEPSEEK_MODEL",
        _get_yaml_value(YAML_CONFIGURATION, "ai", "model", "deepseek-chat"),
        "deepseek-chat",
    )

    @classmethod
    def validate(cls) -> None:
        if not isinstance(cls.SECRET_KEY, str) or len(cls.SECRET_KEY) < 32:
            raise RuntimeError(
                "必须通过 AIQUESTION_SECRET_KEY 或 config.yaml 设置至少 32 个字符的会话密钥。"
            )
