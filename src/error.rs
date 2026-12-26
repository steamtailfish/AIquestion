use axum::http::StatusCode;

#[derive(thiserror::Error, Debug)]
pub enum Error {
    #[error("{1}")]
    Http(StatusCode, String),
    #[error(transparent)]
    Storage(#[from] rusqlite::Error),
    #[error(transparent)]
    Template(#[from] minijinja::Error),
    #[error("密码处理失败")]
    Password,
}
pub type Result<T> = std::result::Result<T, Error>;
pub fn bad(message: impl Into<String>) -> Error {
    Error::Http(StatusCode::BAD_REQUEST, message.into())
}
pub fn missing() -> Error {
    Error::Http(
        StatusCode::NOT_FOUND,
        "没有找到你要访问的页面或问卷。".into(),
    )
}
pub fn required<'a>(value: &'a str, label: &str, max: usize) -> Result<&'a str> {
    optional(value, label, max)?.ok_or_else(|| bad(format!("{label}不能为空。")))
}
pub fn optional<'a>(value: &'a str, label: &str, max: usize) -> Result<Option<&'a str>> {
    let value = value.trim();
    if value.chars().count() > max {
        return Err(bad(format!("{label}不能超过 {max} 个字符。")));
    }
    Ok((!value.is_empty()).then_some(value))
}
