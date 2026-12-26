use rusqlite::Connection;
use std::{
    fs,
    path::Path,
    process::{Command, Output},
};
use tempfile::tempdir;

fn run(path: &Path, args: &[&str], success: bool) -> Output {
    let result = Command::new(env!("CARGO_BIN_EXE_aiquestion"))
        .args(args)
        .env("AIQUESTION_DATABASE", path)
        .env_remove("AIQUESTION_CONFIG_FILE")
        .current_dir(path.parent().unwrap())
        .output()
        .unwrap();
    assert_eq!(
        result.status.success(),
        success,
        "{}",
        String::from_utf8_lossy(&result.stderr)
    );
    result
}

#[test]
fn demo_is_additive() {
    let dir = tempdir().unwrap();
    let path = dir.path().join("demo.db");
    for expected in ["新增答卷：36；新增回答：144", "新增答卷：0；新增回答：0"]
    {
        let result = run(&path, &["seed-demo-data"], true);
        assert!(String::from_utf8(result.stdout).unwrap().contains(expected));
        let db = Connection::open(&path).unwrap();
        for (table, count) in [
            ("users", 13),
            ("students", 12),
            ("surveys", 3),
            ("questions", 12),
            ("answers", 144),
        ] {
            assert_eq!(
                db.query_row(&format!("SELECT COUNT(*) FROM {table}"), [], |r| r
                    .get::<_, i64>(0))
                    .unwrap(),
                count
            );
        }
    }
}

#[test]
fn reset_needs_confirmation_and_targets_selected_database() {
    let dir = tempdir().unwrap();
    let path = dir.path().join("demo.db");
    for file in [
        "demo.db",
        "demo.db-shm",
        "demo.db-wal",
        "demo.db-journal",
        "keep.db",
    ] {
        fs::write(dir.path().join(file), "").unwrap();
    }
    run(&path, &["reset-database"], false);
    assert!(path.exists());
    run(&path, &["reset-database", "--confirm"], true);
    assert_eq!(fs::read_dir(dir.path()).unwrap().count(), 1);
    assert!(dir.path().join("keep.db").exists());
}

#[test]
fn teacher_commands_and_configuration() {
    let dir = tempdir().unwrap();
    let path = dir.path().join("teacher.db");
    fs::write(
        dir.path().join("config.yaml"),
        "database:\n  path: ignored.db\n",
    )
    .unwrap();
    let email = "teacher@test.net";
    run(
        &path,
        &[
            "create-teacher",
            "--name",
            "Teacher",
            "--email",
            email,
            "--password",
            "first-password",
        ],
        true,
    );
    assert!(!dir.path().join("ignored.db").exists());
    let db = Connection::open(&path).unwrap();
    let hash = || {
        db.query_row(
            "SELECT password_hash FROM users WHERE role='teacher'",
            [],
            |r| r.get::<_, String>(0),
        )
        .unwrap()
    };
    let before = hash();
    run(
        &path,
        &[
            "reset-teacher-password",
            "--email",
            email,
            "--password",
            "replacement-password",
        ],
        true,
    );
    assert_ne!(before, hash());
    assert!(hash().starts_with("scrypt:32768:8:1$"));
}

#[test]
fn invalid_config_fails_before_opening_database() {
    let dir = tempdir().unwrap();
    let path = dir.path().join("unused.db");
    for yaml in [
        "application:\n  port: 0",
        "application:\n  secret_key: short",
        "application:\n  max_request_bytes: 0",
        "ai:\n  analysis_cooldown_seconds: 0",
    ] {
        let config = dir.path().join("custom.yaml");
        fs::write(&config, yaml).unwrap();
        let output = Command::new(env!("CARGO_BIN_EXE_aiquestion"))
            .env_clear()
            .env("AIQUESTION_CONFIG_FILE", &config)
            .env("AIQUESTION_DATABASE", &path)
            .current_dir(dir.path())
            .output()
            .unwrap();
        assert!(!output.status.success());
        assert!(!path.exists());
    }
}

#[test]
fn confirmed_reset_refuses_a_non_database_file() {
    let dir = tempdir().unwrap();
    let file = dir.path().join("notes.txt");
    let contents = "please keep this text";
    fs::write(&file, contents).unwrap();
    run(&file, &["reset-database", "--confirm"], false);
    assert_eq!(fs::read_to_string(file).unwrap(), contents);
}
