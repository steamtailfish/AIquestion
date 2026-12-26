use anyhow::{Context, Result};
use rusqlite::{Connection, TransactionBehavior};
use std::{fs, path::Path, time::Duration};

pub fn open(path: &Path) -> rusqlite::Result<Connection> {
    let db = Connection::open(path)?;
    db.busy_timeout(Duration::from_secs(5))?;
    db.pragma_update(None, "foreign_keys", true)?;
    Ok(db)
}

pub fn initialize(path: &Path) -> Result<Connection> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent)?;
    }
    let mut db = open(path)?;
    let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
    tx.execute_batch(include_str!("schema.sql"))?;
    // Only fixed identifiers from the supported legacy schemas enter DDL.
    for (table, fields) in [
        (
            "users",
            "name TEXT,email TEXT,phone TEXT,school TEXT,birthday DATE,student_number TEXT,region TEXT,password_hash TEXT,role TEXT,created_at DATETIME",
        ),
        ("students", "user_id INTEGER REFERENCES users(id)"),
        (
            "analysis_reports",
            "survey_id INTEGER,answer_count INTEGER,content TEXT,generated_at DATETIME",
        ),
        ("analysis_usage", "last_requested_at DATETIME"),
    ] {
        for field in fields.split(',') {
            let column = field.split_once(' ').unwrap().0;
            let found: bool = tx.query_row(
                "SELECT EXISTS(SELECT 1 FROM pragma_table_info(?1) WHERE name=?2)",
                [table, column],
                |r| r.get(0),
            )?;
            if !found {
                tx.execute_batch(&format!("ALTER TABLE {table} ADD COLUMN {field}"))?;
            }
        }
    }
    tx.execute_batch("
        UPDATE users SET name=email WHERE (name IS NULL OR trim(name)='') AND email IS NOT NULL;
        UPDATE users SET role='teacher' WHERE role IN ('老师','教师');
        UPDATE users SET role='student' WHERE role='学生';
        UPDATE users SET phone=NULL WHERE trim(phone)='';
        UPDATE users SET student_number=NULL WHERE trim(student_number)='';
        UPDATE analysis_usage SET last_requested_at='1970-01-01 00:00:00' WHERE last_requested_at IS NULL;
        CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email ON users(email);
        CREATE UNIQUE INDEX IF NOT EXISTS uq_users_phone ON users(phone);
        CREATE UNIQUE INDEX IF NOT EXISTS uq_users_student_number ON users(student_number);
        CREATE UNIQUE INDEX IF NOT EXISTS uq_students_user_id ON students(user_id);
        CREATE UNIQUE INDEX IF NOT EXISTS uq_analysis_reports_survey_id ON analysis_reports(survey_id);
        CREATE UNIQUE INDEX IF NOT EXISTS uq_answers_student_question ON answers(student_id,question_id);
        CREATE INDEX IF NOT EXISTS ix_questions_survey_id ON questions(survey_id);
        CREATE INDEX IF NOT EXISTS ix_answers_question_id ON answers(question_id);
    ").context("无法升级数据库，请人工核对重复记录与表结构。此次升级已回滚")?;
    tx.commit()?;
    Ok(db)
}

pub trait Exists {
    fn exists(&self, sql: &str, params: impl rusqlite::Params) -> rusqlite::Result<bool>;
}

impl Exists for Connection {
    fn exists(&self, sql: &str, params: impl rusqlite::Params) -> rusqlite::Result<bool> {
        self.prepare(sql)?.exists(params)
    }
}
