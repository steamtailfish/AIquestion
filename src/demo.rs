use crate::db::Exists;
use crate::{
    accounts::{self, Role},
    surveys,
};
use anyhow::{Result, ensure};
use rusqlite::{Connection, OptionalExtension};
use serde::Deserialize;
use std::collections::HashMap;

const PASSWORD: &str = "DemoPassword!2026";
const TEACHER: &str = "demo.teacher@aiquestion.local";

#[derive(Deserialize)]
struct Definition {
    title: String,
    description: String,
    questions: Vec<Question>,
}
#[derive(Deserialize)]
struct Question {
    content: String,
    question_type: String,
    #[serde(default)]
    choices: String,
}

fn sample(q: &surveys::Question, index: usize, number: usize) -> Result<String> {
    if q.question_type == "选择题" {
        ensure!(!q.choices.is_empty(), "演示选择题缺少选项");
        return Ok(q.choices[(index + number) % q.choices.len()].clone());
    }
    let responses = [
        "希望增加更多贴近实际场景的案例，并在课后提供简短练习帮助巩固。",
        "我更关注能够快速获得反馈的渠道，建议明确咨询入口和处理进度。",
        "希望活动安排更早发布，并提供线上回放或资料，方便按自己的节奏参与。",
        "建议增加与高年级同学或行业从业者交流的机会，了解真实经验。",
    ];
    Ok(format!(
        "参与者 {index:02}：{}（关于：{}）",
        responses[index % responses.len()],
        q.content
    ))
}

pub fn seed(db: &mut Connection) -> Result<()> {
    let definitions: Vec<Definition> = serde_json::from_str(include_str!("demo.json"))?;
    let teacher = !db.exists("SELECT 1 FROM users WHERE email=?", [TEACHER])?;
    if teacher {
        accounts::create(db, "演示教师", TEACHER, PASSWORD, Role::Teacher)?;
    } else {
        ensure!(
            db.exists(
                "SELECT 1 FROM users WHERE email=? AND role='teacher'",
                [TEACHER]
            )?,
            "演示教师邮箱已被非教师账户占用"
        )
    }
    let mut students = Vec::new();
    let mut created = 0;
    for i in 1..=12 {
        let email = format!("demo.participant{i:02}@aiquestion.local");
        if !db.exists("SELECT 1 FROM users WHERE email=?", [&email])? {
            accounts::create(
                db,
                &format!("演示参与者 {i:02}"),
                &email,
                PASSWORD,
                Role::Student(&format!("139{i:08}")),
            )?;
            created += 1;
        }
        let student_id = db.query_row(
            "SELECT s.id FROM students s JOIN users u ON s.user_id=u.id
             WHERE u.email=? AND u.role='student'",
            [email],
            |r| r.get::<_, i64>(0),
        )?;
        students.push(student_id);
    }
    let (mut surveys, mut questions, mut submissions, mut answers) = (0, 0, 0, 0);
    for def in definitions {
        let id = match db
            .query_row(
                "SELECT id FROM surveys WHERE title=? ORDER BY id LIMIT 1",
                [&def.title],
                |r| r.get(0),
            )
            .optional()?
        {
            Some(id) => id,
            None => {
                surveys += 1;
                surveys::create(db, &def.title, &def.description)?
            }
        };
        let existing = surveys::find(db, id)?;
        for q in def.questions {
            if !existing
                .questions
                .iter()
                .any(|item| item.content == q.content)
            {
                surveys::add_question(db, id, &q.content, &q.question_type, &q.choices)?;
                questions += 1;
            }
        }
        let survey = surveys::find(db, id)?;
        for (i, &student) in students.iter().enumerate() {
            if surveys::answered(db, id, Some(student))? {
                continue;
            }
            let mut form = HashMap::new();
            for (j, q) in survey.questions.iter().enumerate() {
                form.insert(format!("answer_{}", q.id), sample(q, i + 1, j + 1)?);
            }
            if surveys::submit(db, id, student, &form)? {
                submissions += 1;
                answers += form.len();
            }
        }
    }
    println!("新增教师账户：{}", u8::from(teacher));
    println!("新增参与者账户：{created}");
    println!("新增问卷：{surveys}；新增题目：{questions}");
    println!("新增答卷：{submissions}；新增回答：{answers}");
    println!(
        "演示教师：{TEACHER}\n演示参与者：demo.participant01@aiquestion.local / 13900000001\n新建演示账户密码：{PASSWORD}\n仅限本地演示，请勿用于生产环境。"
    );
    Ok(())
}
