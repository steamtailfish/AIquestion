mod pages;
mod session;

use crate::{
    accounts::{self, Account},
    config::Config,
    db,
    error::{Error, Result, bad, missing},
};
use axum::{
    Extension, Router,
    body::Bytes,
    extract::{DefaultBodyLimit, Path, State, rejection::BytesRejection},
    handler::Handler,
    http::{HeaderMap, Method, StatusCode, header},
    response::{Html, IntoResponse, Response},
    routing::{MethodRouter, get, post},
};
use cookie::Key;
use minijinja::{Environment, context};
use serde_json::Value;
use session::Session;
use std::{collections::HashMap, sync::Arc};

struct App {
    config: Config,
    templates: Environment<'static>,
    key: Key,
}

#[derive(Clone, Copy, PartialEq)]
enum Page {
    Home,
    Login,
    Register,
    Logout,
    Profile,
    Password,
    Teacher,
    Create,
    Edit,
    Preview,
    DeleteQuestion,
    DeleteSurvey,
    Answers,
    Analyze,
    Student,
    Complete,
    Thanks,
    Missing,
}

fn templates() -> Result<Environment<'static>> {
    let mut env = Environment::new();
    macro_rules! embed {
        ($($name:literal),+ $(,)?) => {
            $(env.add_template($name,include_str!(concat!("../../templates/",$name)))?;)+
        }
    }
    embed!(
        "layouts/base.html",
        "errors/error.html",
        "auth/sign_in.html",
        "auth/register_student.html",
        "auth/student_registered.html",
        "accounts/profile.html",
        "accounts/change_password.html",
        "surveys/dashboard.html",
        "surveys/create_survey.html",
        "surveys/manage_questions.html",
        "surveys/survey_preview.html",
        "surveys/complete_survey.html",
        "surveys/submission_complete.html",
        "surveys/already_submitted.html",
        "surveys/delete_survey_confirmation.html",
        "analysis/student_answers.html",
        "analysis/survey_analysis.html",
    );
    Ok(env)
}

pub fn router(config: Config) -> anyhow::Result<Router> {
    use Page::*;
    anyhow::ensure!(
        config.secret.chars().count() >= 32,
        "必须通过 AIQUESTION_SECRET_KEY 或 config.yaml 设置至少 32 个字符的会话密钥。"
    );
    if config.debug {
        eprintln!("调试模式，数据库文件 {}", config.db.display());
    }
    let key = Key::derive_from(config.secret.as_bytes());
    let limit = DefaultBodyLimit::max(config.max_bytes);
    let app = Arc::new(App {
        config,
        templates: templates()?,
        key,
    });
    let read = |page| -> MethodRouter<Arc<App>> { get(handle).layer(Extension(page)) };
    let write = |page| -> MethodRouter<Arc<App>> { post(handle).layer(Extension(page)) };
    let form = |page| -> MethodRouter<Arc<App>> { get(handle).post(handle).layer(Extension(page)) };
    Ok(Router::new()
        .route("/", read(Home))
        .route("/login", form(Login))
        .route("/register", form(Register))
        .route("/logout", write(Logout))
        .route("/profile", form(Profile))
        .route("/change-password", form(Password))
        .route("/teacher_index", read(Teacher))
        .route("/student_index", read(Student))
        .route("/create_survey", form(Create))
        .route("/add_question/{id}", form(Edit))
        .route("/delete_question/{id}", write(DeleteQuestion))
        .route("/preview_survey/{id}", read(Preview))
        .route("/confirm_delete_survey/{id}", form(DeleteSurvey))
        .route("/survey/{id}", form(Complete))
        .route("/thank_you", read(Thanks))
        .route("/view_student_answers/{id}", read(Answers))
        .route("/analyze_survey/{id}", write(Analyze))
        .route(
            "/static/css/styles.css",
            get(async || {
                (
                    [(header::CONTENT_TYPE, "text/css; charset=utf-8")],
                    include_str!("../../static/css/styles.css"),
                )
            }),
        )
        .route(
            "/static/mark.svg",
            get(async || {
                (
                    [(header::CONTENT_TYPE, "image/svg+xml")],
                    include_str!("../../static/mark.svg"),
                )
            }),
        )
        .route(
            "/static/flight.jpg",
            get(async || {
                (
                    [
                        (header::CONTENT_TYPE, "image/jpeg"),
                        (header::CACHE_CONTROL, "public, max-age=3600"),
                    ],
                    include_bytes!("../../static/flight.jpg").as_slice(),
                )
            }),
        )
        .fallback(handle.layer(Extension(Missing)))
        .layer(limit)
        .with_state(app))
}

async fn handle(
    State(app): State<Arc<App>>,
    Extension(page): Extension<Page>,
    method: Method,
    Path(params): Path<HashMap<String, String>>,
    headers: HeaderMap,
    body: std::result::Result<Bytes, BytesRejection>,
) -> Response {
    // Bound concurrent memory-intensive password hashes independently of the worker pool.
    static HASH_SLOTS: tokio::sync::Semaphore = tokio::sync::Semaphore::const_new(4);
    let permit = if method == Method::POST
        && matches!(page, Page::Login | Page::Register | Page::Password)
    {
        Some(
            HASH_SLOTS
                .acquire()
                .await
                .expect("password semaphore is never closed"),
        )
    } else {
        None
    };
    let previous = Session::load(&headers, &app.key);
    let session = previous.clone().unwrap_or_else(|| Session::new(None));
    tokio::task::spawn_blocking(move || {
        let _permit = permit;
        let mut request = Request {
            app: &app,
            session,
            user: None,
            post: method == Method::POST,
            form: HashMap::new(),
        };
        let mut response = request
            .run(page, params, body)
            .unwrap_or_else(|error| request.error(error));
        if previous.as_ref() != Some(&request.session) {
            let cookie = request.session.save(&app.key, app.config.secure);
            response
                .headers_mut()
                .insert(header::SET_COOKIE, cookie.parse().unwrap());
        }
        response
            .headers_mut()
            .insert(header::CACHE_CONTROL, "no-store".parse().unwrap());
        response
    })
    .await
    .unwrap_or_else(|e| {
        eprintln!("请求处理错误: {e}");
        StatusCode::INTERNAL_SERVER_ERROR.into_response()
    })
}

struct Request<'a> {
    app: &'a App,
    session: Session,
    user: Option<Account>,
    post: bool,
    form: HashMap<String, String>,
}

impl Request<'_> {
    fn field(&self, name: &str) -> &str {
        self.form.get(name).map(String::as_str).unwrap_or_default()
    }

    fn run(
        &mut self,
        page: Page,
        params: HashMap<String, String>,
        body: std::result::Result<Bytes, BytesRejection>,
    ) -> Result<Response> {
        if page == Page::Missing {
            return Err(missing());
        }
        let id = match params.get("id") {
            Some(s) => s
                .parse::<i64>()
                .ok()
                .filter(|n| *n >= 0)
                .ok_or_else(missing)?,
            None => 0,
        };
        let body = body.map_err(|e| {
            Error::Http(e.status(), "提交内容过大或无法读取，请检查后重试。".into())
        })?;
        let mut db = db::open(&self.app.config.db)?;
        if let Some(uid) = self.session.user {
            self.user = accounts::find(&db, uid)?;
            if self.user.is_none() {
                self.session = Session::new(None)
            }
        }
        if self.post {
            self.form = serde_urlencoded::from_bytes(&body).map_err(|_| bad("无法读取表单。"))?;
            if !self.session.valid(self.field("csrf_token")) {
                return Err(bad("无效或缺失的 CSRF 令牌。请刷新页面后重试。"));
            }
        }
        self.dispatch(&mut db, page, id)
    }

    fn render(&self, name: &str, data: Value) -> Result<Response> {
        let html = self.app.templates.get_template(name)?.render(context! {
            current_user=>self.user.as_ref(),csrf_token=>&self.session.csrf, ..minijinja::Value::from_serialize(data)
        })?;
        Ok(Html(html).into_response())
    }

    fn dialog(&self, name: &str, data: Value, status: StatusCode) -> Result<Response> {
        let mut response = self.render(name, data)?;
        *response.status_mut() = status;
        Ok(response)
    }

    fn error(&self, error: Error) -> Response {
        let (status, message) = match error {
            Error::Http(status, message) => (status, message),
            e => {
                eprintln!("请求失败: {e}");
                (
                    StatusCode::INTERNAL_SERVER_ERROR,
                    "请稍后重试，如果问题持续出现，请联系系统管理员。".into(),
                )
            }
        };
        let name = match status.as_u16() {
            400 => "请求有误",
            403 => "访问受限",
            404 => "页面未找到",
            413 => "内容过大",
            429 => "请稍后再试",
            502 => "服务暂时不可用",
            503 => "功能暂时不可用",
            _ => "服务器暂时出了点问题",
        };
        let data = serde_json::json!({
            "status_code": status.as_u16(),
            "error_name": name,
            "error_message": message
        });
        self.dialog("errors/error.html", data, status)
            .unwrap_or_else(|_| status.into_response())
    }
}

fn redirect(path: &str) -> Result<Response> {
    Ok((StatusCode::FOUND, [(header::LOCATION, path)]).into_response())
}
