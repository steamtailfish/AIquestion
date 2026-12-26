use super::*;
use crate::db::Exists;
use axum::{
    Router,
    body::{Body, to_bytes},
    http::{Request, header},
};
use rusqlite::Connection;
use tempfile::{TempDir, tempdir};
use tower::ServiceExt;

const PASS: &str = "legacy-password";
const HASH: &str = "scrypt:32768:8:1$legacySalt$36ef4e70190d74e89fe11c0bf7d1002d55f1405e26ba7643a90eafb1034eade8a87ded811899db2d24509afbe0c19cc25947053dd720e4caa391139208ae389a";

#[test]
fn werkzeug_password_compatibility() {
    assert!(password::verify(HASH, PASS));
    assert!(password::verify(
        "pbkdf2:sha256:600000$legacySalt$1662f9f8010ee3b41f955631505e6c1fbc37522e0914e01ef413af70dbc30643",
        PASS
    ));
    assert!(!password::verify("", PASS));
    assert!(!password::verify("scrypt:0:8:1$salt$00", PASS));
    assert!(password::hash("             ").is_err());
    assert!(password::hash("short").is_err());
}

#[test]
fn migrate_legacy_tables_and_protect_unlinked_students() {
    let temp = tempdir().unwrap();
    let path = temp.path().join("legacy.db");
    Connection::open(&path)
        .unwrap()
        .execute_batch(
            "
        CREATE TABLE users(id INTEGER PRIMARY KEY,name TEXT,email TEXT,role TEXT);
        INSERT INTO users VALUES(1,'Teacher','teacher@test.net','教师');
        CREATE TABLE students(id INTEGER PRIMARY KEY,name TEXT,email TEXT);
        INSERT INTO students VALUES(7,'Former','legacy@test.net');
        CREATE TABLE analysis_reports(id INTEGER PRIMARY KEY,survey_id INTEGER,content TEXT);
        CREATE TABLE analysis_usage(user_id INTEGER PRIMARY KEY);
        INSERT INTO analysis_usage VALUES(1);",
        )
        .unwrap();
    db::initialize(&path).unwrap();
    let mut db = db::initialize(&path).unwrap();
    assert_eq!(accounts::find(&db, 1).unwrap().unwrap().role, "teacher");
    assert!(
        db.exists(
            "SELECT 1 FROM analysis_usage WHERE last_requested_at='1970-01-01 00:00:00'",
            []
        )
        .unwrap()
    );
    for name in [
        "uq_users_phone",
        "uq_users_student_number",
        "uq_analysis_reports_survey_id",
        "uq_answers_student_question",
    ] {
        assert!(
            db.exists(
                "SELECT 1 FROM sqlite_master WHERE type='index' AND name=?",
                [name]
            )
            .unwrap()
        );
    }
    assert!(
        accounts::create(
            &mut db,
            "Impostor",
            "legacy@test.net",
            PASS,
            accounts::Role::Student("")
        )
        .is_err()
    );
    accounts::create(
        &mut db,
        "New",
        "new@test.net",
        PASS,
        accounts::Role::Student(""),
    )
    .unwrap();
    assert!(
        db.exists("SELECT 1 FROM students WHERE id=7 AND user_id IS NULL", [])
            .unwrap()
    );
    assert!(accounts::reset_teacher(&db, "new@test.net", PASS).is_err());
}

#[test]
fn duplicate_migration_rolls_back() {
    let temp = tempdir().unwrap();
    let path = temp.path().join("conflict.db");
    let db = Connection::open(&path).unwrap();
    db.execute_batch(
        "CREATE TABLE users(id INTEGER PRIMARY KEY,email TEXT);
        INSERT INTO users(email) VALUES('a@test.net'),('a@test.net');",
    )
    .unwrap();
    assert!(db::initialize(&path).is_err());
    assert!(
        db.exists("SELECT 1 FROM users GROUP BY email HAVING count(*)=2", [])
            .unwrap()
    );
    assert!(
        !db.exists(
            "SELECT 1 FROM pragma_table_info('users') WHERE name='phone'",
            []
        )
        .unwrap()
    );
}

struct Site {
    _dir: TempDir,
    db: Connection,
    router: Router,
}

impl Site {
    fn new(api: Option<String>) -> Self {
        let dir = tempdir().unwrap();
        let path = dir.path().join("test.db");
        let db = db::initialize(&path).unwrap();
        db.execute(
            "INSERT INTO users(name,email,role,password_hash,created_at)
            VALUES('Teacher','teacher@test.net','teacher',?1,CURRENT_TIMESTAMP),
            ('StudentName','student@test.net','student',?1,CURRENT_TIMESTAMP)",
            [HASH],
        )
        .unwrap();
        db.execute(
            "INSERT INTO students(name,email,user_id) VALUES('StudentName','student@test.net',2)",
            [],
        )
        .unwrap();
        let config = Config {
            db: path,
            host: "127.0.0.1".into(),
            port: 5000,
            debug: false,
            secret: "test-session-key-with-32-random-characters".into(),
            secure: true,
            max_bytes: 1024,
            api_key: if api.is_some() {
                "mock-key".into()
            } else {
                String::new()
            },
            base_url: api.unwrap_or_default(),
            model: "mock-model".into(),
            cooldown: 60,
        };
        Self {
            _dir: dir,
            db,
            router: web::router(config).unwrap(),
        }
    }
    fn client(&self) -> Client {
        Client {
            app: self.router.clone(),
            cookie: String::new(),
            csrf: String::new(),
            location: String::new(),
        }
    }
}

struct Client {
    app: Router,
    cookie: String,
    csrf: String,
    location: String,
}
impl Client {
    async fn request(&mut self, path: &str, form: Option<&[(&str, &str)]>, status: u16) -> String {
        let mut builder = Request::builder()
            .uri(path)
            .header(header::COOKIE, &self.cookie);
        let body = match form {
            Some(fields) => {
                builder = builder
                    .method("POST")
                    .header(header::CONTENT_TYPE, "application/x-www-form-urlencoded");
                let mut data = fields.to_vec();
                data.push(("csrf_token", &self.csrf));
                Body::from(serde_urlencoded::to_string(data).unwrap())
            }
            None => Body::empty(),
        };
        let response = self
            .app
            .clone()
            .oneshot(builder.body(body).unwrap())
            .await
            .unwrap();
        if let Some(cookie) = response.headers().get(header::SET_COOKIE) {
            let text = cookie.to_str().unwrap();
            for flag in ["HttpOnly", "Secure", "SameSite=Lax", "Path=/"] {
                assert!(text.contains(flag));
            }
            self.cookie = text.split(';').next().unwrap().into();
        }
        self.location = response
            .headers()
            .get(header::LOCATION)
            .map(|v| v.to_str().unwrap().to_owned())
            .unwrap_or_default();
        let actual = response.status();
        let html = String::from_utf8(
            to_bytes(response.into_body(), usize::MAX)
                .await
                .unwrap()
                .to_vec(),
        )
        .unwrap();
        assert_eq!(actual, status, "{path} {html}");
        if let Some((_, tail)) = html.split_once("name=\"csrf_token\" value=\"") {
            self.csrf = tail.split('"').next().unwrap().to_owned();
        }
        html
    }
    async fn get(&mut self, path: &str, status: u16) -> String {
        self.request(path, None, status).await
    }
    async fn post(&mut self, path: &str, form: &[(&str, &str)], status: u16) -> String {
        self.request(path, Some(form), status).await
    }
    async fn login(&mut self, identifier: &str, password: &str) {
        self.get("/login", 200).await;
        let token = self.csrf.clone();
        self.post(
            "/login",
            &[("identifier", identifier), ("password", password)],
            302,
        )
        .await;
        self.get(&self.location.clone(), 200).await;
        assert_ne!(self.csrf, token);
    }
}

#[tokio::test]
async fn auth_csrf_and_limits() {
    let site = Site::new(None);
    let mut c = site.client();
    c.get("/teacher_index", 302).await;
    assert_eq!(c.location, "/login");
    c.post("/create_survey", &[], 400).await;
    c.get("/login", 200).await;
    c.post("/login", &[("identifier", &"x".repeat(1025))], 413)
        .await;
    assert!(
        c.post(
            "/login",
            &[
                ("identifier", "teacher@test.net"),
                ("password", "incorrect")
            ],
            401
        )
        .await
        .contains("login_error_dialog")
    );
    c.post("/login", &[("identifier", ""), ("password", PASS)], 401)
        .await;
    c.login("student@test.net", PASS).await;
    for url in [
        "/teacher_index",
        "/create_survey",
        "/view_student_answers/1",
        "/preview_survey/1",
    ] {
        c.get(url, 403).await;
    }
    c.post("/analyze_survey/1", &[], 403).await;
    c.get("/thank_you", 302).await;
    let valid = c.cookie.clone();
    c.cookie.push('a');
    c.get("/profile", 302).await;
    c.cookie = valid;
    c.post("/logout", &[], 302).await;
    c.get("/profile", 302).await;
    assert!(c.get("/missing", 404).await.contains("返回上一页"));
    c.get("/static/css/styles.css", 200).await;
}

#[tokio::test]
async fn registration_profile_and_password() {
    let site = Site::new(None);
    let mut c = site.client();
    c.get("/register", 200).await;
    let email = "new@test.net";
    let form = [
        ("name", "小明"),
        ("email", "New@Test.NET"),
        ("password", PASS),
        ("phone", "+86 139-1234-5678"),
        ("role", "teacher"),
    ];
    assert!(c.post("/register", &form, 200).await.contains(email));
    assert!(
        c.post(
            "/register",
            &[
                ("name", "x"),
                ("email", "other@test.net"),
                ("phone", "13912345678"),
                ("password", PASS)
            ],
            400
        )
        .await
        .contains("该手机号已经有账户")
    );
    c.login("008613912345678", PASS).await;
    assert!(c.get("/student_index", 200).await.contains("选择一份问卷"));
    assert!(
        c.post("/profile", &[("email", "teacher@test.net")], 400)
            .await
            .contains("account_conflict_dialog")
    );
    c.post(
        "/profile",
        &[("email", email), ("birthday", "2099-01-01")],
        400,
    )
    .await;
    let changed = [
        ("email", "m@test.net"),
        ("phone", "13800000002"),
        ("school", "学校"),
        ("student_number", "A123"),
        ("region", "上海"),
        ("birthday", "2000-01-01"),
    ];
    c.post("/profile", &changed, 302).await;
    let page = c.get("/profile", 200).await;
    assert!(page.contains("账户信息已安全保存") && page.contains("2000-01-01"));
    assert!(!c.get("/profile", 200).await.contains("账户信息已安全保存"));
    c.post("/profile", &changed, 400).await;
    assert!(site.db.exists("SELECT 1 FROM students s JOIN users u ON s.user_id=u.id WHERE s.email=u.email AND s.email='m@test.net' AND u.school='学校' AND u.region='上海' AND u.student_number='A123'",[]).unwrap());
    c.get("/change-password", 200).await;
    let new = "new-password-456";
    for (old, confirm, msg) in [
        ("incorrect", new, "原密码不正确"),
        (PASS, "no", "两次输入的新密码不一致"),
    ] {
        assert!(
            c.post(
                "/change-password",
                &[
                    ("current_password", old),
                    ("new_password", new),
                    ("confirm_password", confirm)
                ],
                400
            )
            .await
            .contains(msg)
        );
    }
    c.post(
        "/change-password",
        &[
            ("current_password", PASS),
            ("new_password", new),
            ("confirm_password", new),
        ],
        302,
    )
    .await;
    assert_eq!(c.location, "/profile");
    c.post("/logout", &[], 302).await;
    c.get("/login", 200).await;
    c.post(
        "/login",
        &[("identifier", "m@test.net"), ("password", PASS)],
        401,
    )
    .await;
    c.login("13800000002", new).await;
    site.client().login("m@test.net", new).await;
}

#[tokio::test]
async fn author_submit_lock_and_delete() {
    let site = Site::new(None);
    let mut t = site.client();
    t.login("teacher@test.net", PASS).await;
    assert!(
        t.get("/teacher_index", 200)
            .await
            .contains("管理你的问卷调研")
    );
    t.get("/student_index", 403).await;
    t.get("/create_survey", 200).await;
    t.post(
        "/create_survey",
        &[
            ("title", "<script>alert(1)</script>"),
            ("description", "描述"),
        ],
        302,
    )
    .await;
    let edit = "/add_question/1";
    assert_eq!(t.location, edit);
    for choices in ["only", "a,a", "a, "] {
        t.post(
            edit,
            &[
                ("content", "Q"),
                ("question_type", "选择题"),
                ("choices", choices),
            ],
            400,
        )
        .await;
    }
    t.post(
        edit,
        &[
            ("content", "Q"),
            ("question_type", "选择题"),
            ("choices", " Yes, No "),
        ],
        302,
    )
    .await;
    let text = [("content", "Explain"), ("question_type", "问答题")];
    t.post(edit, &text, 302).await;
    t.post(edit, &text, 302).await;
    t.post("/delete_question/3", &[], 302).await;
    for (url, marker) in [
        (edit, "＋ 添加一个选项"),
        ("/preview_survey/1", "返回题目编辑"),
        ("/view_student_answers/1", "返回教师中心"),
        ("/confirm_delete_survey/1", "取消并返回"),
    ] {
        let html = t.get(url, 200).await;
        assert!(html.contains(marker) && !html.contains("<script>alert(1)"));
    }
    t.get("/add_question/123", 404).await;
    t.post("/analyze_survey/1", &[], 503).await;
    let mut s = site.client();
    s.login("student@test.net", PASS).await;
    let page = s.get("/survey/1", 200).await;
    assert!(page.contains("value=\"Yes\"") && page.contains("返回问卷广场"));
    for fields in [
        vec![("answer_1", "Yes")],
        vec![("answer_1", "Yes"), ("answer_2", " ")],
        vec![("answer_1", "Maybe"), ("answer_2", "text")],
    ] {
        s.post("/survey/1", &fields, 400).await;
        assert!(!site.db.exists("SELECT 1 FROM answers", []).unwrap());
    }
    s.post(
        "/survey/1",
        &[("answer_1", "Yes"), ("answer_2", "text")],
        302,
    )
    .await;
    assert_eq!(s.location, "/thank_you");
    s.get("/thank_you", 200).await;
    assert!(s.post("/survey/1", &[], 200).await.contains("已提交过"));
    assert!(
        site.db
            .exists(
                "SELECT 1 FROM answers GROUP BY student_id HAVING count(*)=2",
                []
            )
            .unwrap()
    );
    let html = t.get(edit, 200).await;
    assert!(html.contains("题目已锁定") && !html.contains("id=\"question_type\""));
    t.post(edit, &text, 400).await;
    t.post("/delete_question/1", &[], 400).await;
    assert!(
        t.get("/view_student_answers/1", 200)
            .await
            .contains("AI Thinking")
    );
    t.post("/confirm_delete_survey/1", &[], 302).await;
    assert!(!site.db.exists("SELECT 1 FROM answers", []).unwrap());
    t.get(edit, 404).await;
}

#[test]
fn simultaneous_submissions_persist_one_whole_set() {
    let mut site = Site::new(None);
    let id = surveys::create(&site.db, "Survey", "").unwrap();
    for q in ["first", "second"] {
        surveys::add_question(&mut site.db, id, q, "问答题", "").unwrap()
    }
    let gate = std::sync::Arc::new(std::sync::Barrier::new(2));
    let threads = ["one", "two"].map(|text| {
        let mut db = db::open(site.db.path().unwrap().as_ref()).unwrap();
        let gate = gate.clone();
        std::thread::spawn(move || {
            gate.wait();
            surveys::submit(
                &mut db,
                id,
                1,
                &[
                    ("answer_1".into(), text.into()),
                    ("answer_2".into(), text.into()),
                ]
                .into(),
            )
            .unwrap()
        })
    });
    assert_eq!(
        threads
            .map(|t| t.join().unwrap())
            .into_iter()
            .filter(|&b| b)
            .count(),
        1
    );
    assert!(
        site.db
            .exists(
                "SELECT 1 FROM answers GROUP BY content HAVING count(*)=2",
                []
            )
            .unwrap()
    );
}

#[tokio::test]
async fn ai_report_anonymous_prompt_cache_and_cooldown() {
    use std::io::{BufRead, BufReader, Read};
    let server = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
    let site = Site::new(Some(format!("http://{}/v1", server.local_addr().unwrap())));
    let mut t = site.client();
    t.login("teacher@test.net", PASS).await;
    site.db.execute_batch("INSERT INTO surveys(title) VALUES('Survey');
        INSERT INTO questions(survey_id,content,question_type,choices) VALUES(1,'Q','选择题','Yes,No');
        INSERT INTO questions(survey_id,content,question_type) VALUES(1,'Explain','问答题');").unwrap();
    t.post("/analyze_survey/1", &[], 400).await;
    site.db.execute_batch("INSERT INTO answers(student_id,question_id,content) VALUES(1,1,'Yes'),(1,2,'More examples');").unwrap();
    let mock = std::thread::spawn(move || {
        let (mut stream, _) = server.accept().unwrap();
        let mut reader = BufReader::new(stream.try_clone().unwrap());
        let mut len = 0;
        let mut headers = String::new();
        loop {
            let mut line = String::new();
            assert!(reader.read_line(&mut line).unwrap() > 0);
            if line == "\r\n" {
                break;
            }
            if let Some(s) = line.to_ascii_lowercase().strip_prefix("content-length:") {
                len = s.trim().parse().unwrap();
            }
            headers.push_str(&line);
        }
        assert!(headers.starts_with("POST /v1/chat/completions "));
        let mut body = vec![0; len];
        reader.read_exact(&mut body).unwrap();
        let body = String::from_utf8(body).unwrap();
        assert!(
            body.contains("More examples")
                && !body.contains("StudentName")
                && !body.contains("student@test.net")
        );
        let report = serde_json::json!({"overview":"整体反馈积极 <unsafe>","highlights":["主题"],"strengths":["良好"],"challenges":[{"title":"不足","evidence":"实例","impact":"学习"}],"recommendations":[{"priority":"较高","action":"练习","rationale":"巩固"}],"student_support":[{"need":"例题","suggestion":"课后练习"}]});
        let payload=serde_json::json!({"choices":[{"message":{"content":format!("```json\n{report}\n```")}}]}).to_string();
        write!(stream,"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",payload.len(),payload).unwrap();
    });
    for _ in 0..2 {
        let page = t.post("/analyze_survey/1", &[], 200).await;
        for marker in [
            "整体反馈积极",
            "关键发现",
            "优先行动清单",
            "学生支持建议",
            "priority-high",
            "&lt;unsafe&gt;",
            "<span>Yes</span><strong>1 人</strong>",
        ] {
            assert!(page.contains(marker), "{marker} absent from {page}");
        }
    }
    mock.join().unwrap();
    site.db
        .execute_batch(
            "INSERT INTO students(name,email) VALUES('Second','second@test.net');
        INSERT INTO answers(student_id,question_id,content) VALUES(2,1,'No'),(2,2,'ok');",
        )
        .unwrap();
    t.post("/analyze_survey/1", &[], 429).await;
}
