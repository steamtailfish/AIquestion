use crate::db::Exists;
use crate::{
    error::{Result, bad, optional, required},
    password,
};
use chrono::{Local, NaiveDate};
use rusqlite::{Connection, OptionalExtension, TransactionBehavior, params};
use serde::Serialize;

#[derive(Serialize)]
pub struct Account {
    pub id: i64,
    pub name: String,
    pub role: String,
    pub email: String,
    phone: Option<String>,
    school: Option<String>,
    birthday: Option<String>,
    student_number: Option<String>,
    region: Option<String>,
    pub student_id: Option<i64>,
}

pub fn find(db: &Connection, id: i64) -> Result<Option<Account>> {
    let account = db
        .query_row(
            "SELECT u.id, u.name, u.role, u.email, u.phone, u.school, u.birthday,
                u.student_number, u.region, s.id
         FROM users u LEFT JOIN students s ON u.id=s.user_id WHERE u.id=?",
            [id],
            |row| {
                Ok(Account {
                    id: row.get(0)?,
                    name: row.get(1)?,
                    role: row.get(2)?,
                    email: row.get(3)?,
                    phone: row.get(4)?,
                    school: row.get(5)?,
                    birthday: row.get(6)?,
                    student_number: row.get(7)?,
                    region: row.get(8)?,
                    student_id: row.get(9)?,
                })
            },
        )
        .optional()?;
    Ok(account)
}

fn email(value: &str) -> Result<String> {
    let value = value.trim().to_lowercase();
    let valid = value.split_once('@').is_some_and(|(name, domain)| {
        !name.is_empty()
            && !domain.contains('@')
            && domain
                .rsplit_once('.')
                .is_some_and(|(left, right)| !left.is_empty() && !right.is_empty())
    });
    if !valid || value.contains(char::is_whitespace) || value.chars().count() > 100 {
        return Err(bad("请输入有效的邮箱地址。"));
    }
    Ok(value)
}

fn phone(raw: &str) -> Result<Option<String>> {
    let value: String = raw
        .chars()
        .filter(|c| !c.is_whitespace() && *c != '-')
        .collect();
    if value.is_empty() {
        return Ok(None);
    }
    let value = value
        .strip_prefix("+86")
        .or_else(|| value.strip_prefix("0086"))
        .or_else(|| value.strip_prefix("86"))
        .unwrap_or(&value);
    if value.len() != 11
        || !value.bytes().all(|b| b.is_ascii_digit())
        || !matches!(value.as_bytes(), [b'1', b'3'..=b'9', ..])
    {
        return Err(bad("请输入有效的 11 位中国大陆手机号。"));
    }
    Ok(Some(value.into()))
}

pub fn authenticate(db: &Connection, identifier: &str, pass: &str) -> Result<Option<Account>> {
    let (address, mobile) = match email(identifier) {
        Ok(address) => (Some(address), None),
        Err(_) => match phone(identifier) {
            Ok(Some(mobile)) => (None, Some(mobile)),
            _ => return Ok(None),
        },
    };
    let record = db
        .query_row(
            "SELECT id,coalesce(password_hash,'') FROM users WHERE email=? OR phone=?",
            params![address, mobile],
            |r| Ok((r.get::<_, i64>(0)?, r.get::<_, String>(1)?)),
        )
        .optional()?;
    if let Some((id, hash)) = record
        && password::verify(&hash, pass)
    {
        return find(db, id);
    }
    Ok(None)
}

pub enum Role<'a> {
    Teacher,
    Student(&'a str),
}

pub fn create(
    db: &mut Connection,
    name: &str,
    address: &str,
    pass: &str,
    role: Role,
) -> Result<String> {
    let name = required(name, "姓名", 50)?;
    let address = email(address)?;
    let (role, mobile) = match role {
        Role::Teacher => ("teacher", None),
        Role::Student(raw) => ("student", phone(raw)?),
    };
    let hash = password::hash(pass)?;
    let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
    if tx.exists("SELECT 1 FROM users WHERE email=?", [&address])? {
        return Err(bad("该邮箱已经有账户。"));
    }
    if tx.exists("SELECT 1 FROM users WHERE phone=?", [&mobile])? {
        return Err(bad("该手机号已经有账户。"));
    }
    if role == "student" && tx.exists("SELECT 1 FROM students WHERE email=?", [&address])? {
        return Err(bad(
            "该邮箱已存在于历史答卷中。为保护既有答卷，不能通过普通注册关联，请使用新邮箱。",
        ));
    }
    tx.execute(
        "INSERT INTO users(name,email,phone,password_hash,role,created_at)
         VALUES(?,?,?,?,?,CURRENT_TIMESTAMP)",
        params![name, address, mobile, hash, role],
    )?;
    if role == "student" {
        tx.execute(
            "INSERT INTO students(user_id,name,email) VALUES(?,?,?)",
            params![tx.last_insert_rowid(), name, address],
        )?;
    }
    tx.commit()?;
    Ok(address)
}

pub fn reset_teacher(db: &Connection, address: &str, pass: &str) -> Result<String> {
    let address = email(address)?;
    let hash = password::hash(pass)?;
    if db.execute(
        "UPDATE users SET password_hash=? WHERE email=? AND role='teacher'",
        params![hash, address],
    )? == 0
    {
        return Err(bad("未找到该教师账户，请使用 create-teacher 创建新账户。"));
    }
    Ok(address)
}

pub fn change_password(
    db: &Connection,
    id: i64,
    old: &str,
    new: &str,
    confirm: &str,
) -> Result<()> {
    let hash: String = db.query_row(
        "SELECT coalesce(password_hash,'') FROM users WHERE id=?",
        [id],
        |r| r.get(0),
    )?;
    if !password::verify(&hash, old) {
        return Err(bad("原密码不正确。"));
    }
    if new != confirm {
        return Err(bad("两次输入的新密码不一致。"));
    }
    if old == new {
        return Err(bad("新密码不能与原密码相同。"));
    }
    if db.execute(
        "UPDATE users SET password_hash=? WHERE id=? AND password_hash=?",
        params![password::hash(new)?, id, hash],
    )? != 1
    {
        return Err(bad("原密码已变更，请重新登录。"));
    }
    Ok(())
}

pub struct Profile<'a> {
    pub email: &'a str,
    pub phone: &'a str,
    pub school: &'a str,
    pub birthday: &'a str,
    pub student_number: &'a str,
    pub region: &'a str,
}

pub fn update(db: &mut Connection, user: &Account, profile: Profile<'_>) -> Result<()> {
    let address = email(profile.email)?;
    let mobile = phone(profile.phone)?;
    let school = optional(profile.school, "学校", 100)?;
    let number = optional(profile.student_number, "学号/工号", 50)?;
    let region = optional(profile.region, "地区", 100)?;
    let birthday = optional(profile.birthday, "生日", 10)?;
    if let Some(s) = birthday {
        let date = s
            .parse::<NaiveDate>()
            .map_err(|_| bad("请输入有效的生日日期。"))?;
        if date.to_string() != s || s.starts_with("0000") {
            return Err(bad("请输入有效的生日日期。"));
        }
        if date > Local::now().date_naive() {
            return Err(bad("生日不能晚于今天。"));
        }
    }
    let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
    if tx.exists(
        "SELECT 1 FROM users WHERE email=? AND id!=?",
        params![address, user.id],
    )? {
        return Err(bad("该邮箱已被其他账户使用。"));
    }
    if tx.exists(
        "SELECT 1 FROM users WHERE phone=? AND id!=?",
        params![mobile, user.id],
    )? {
        return Err(bad("该手机号已被其他账户使用。"));
    }
    if tx.exists(
        "SELECT 1 FROM users WHERE student_number=? AND id!=?",
        params![number, user.id],
    )? {
        return Err(bad("该学号/工号已被其他账户使用。"));
    }
    if let Some(student) = user.student_id {
        if tx.exists(
            "SELECT 1 FROM students WHERE email=? AND id!=?",
            params![address, student],
        )? {
            return Err(bad("该邮箱已关联其他历史答卷，不能用于当前账户。"));
        }
        tx.execute(
            "UPDATE students SET email=? WHERE id=?",
            params![address, student],
        )?;
    }
    let changed = tx.execute(
        "UPDATE users SET email=?1,phone=?2,school=?3,birthday=?4,student_number=?5,region=?6
         WHERE id=?7 AND (email,phone,school,birthday,student_number,region)
                         IS NOT (?1,?2,?3,?4,?5,?6)",
        params![address, mobile, school, birthday, number, region, user.id],
    )?;
    if changed == 0 {
        return Err(bad("没有检测到需要保存的修改。"));
    }
    tx.commit()?;
    Ok(())
}
