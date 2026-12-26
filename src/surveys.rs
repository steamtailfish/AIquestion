use crate::db::Exists;
use crate::error::{Result, bad, missing, optional, required};
use rusqlite::{Connection, OptionalExtension, TransactionBehavior, params};
use serde::Serialize;
use std::collections::{HashMap, HashSet};

#[derive(Serialize)]
pub struct Survey {
    pub id: i64,
    pub title: String,
    pub description: Option<String>,
    pub questions: Vec<Question>,
}

#[derive(Serialize)]
pub struct Question {
    pub id: i64,
    pub content: String,
    pub question_type: String,
    pub choices: Vec<String>,
}

#[derive(Serialize)]
pub struct Summary {
    id: i64,
    title: String,
    description: Option<String>,
    question_count: i64,
    submissions: i64,
    completed: bool,
}

pub fn list(db: &Connection, student: Option<i64>) -> Result<Vec<Summary>> {
    let mut stmt = db.prepare(
        "SELECT s.id,s.title,s.description,count(DISTINCT q.id),
                count(DISTINCT a.student_id),coalesce(max(a.student_id=?),0)
         FROM surveys s LEFT JOIN questions q ON q.survey_id=s.id
         LEFT JOIN answers a ON a.question_id=q.id
         GROUP BY s.id ORDER BY s.id DESC",
    )?;
    Ok(stmt
        .query_map([student], |r| {
            Ok(Summary {
                id: r.get(0)?,
                title: r.get(1)?,
                description: r.get(2)?,
                question_count: r.get(3)?,
                submissions: r.get(4)?,
                completed: r.get(5)?,
            })
        })?
        .collect::<rusqlite::Result<_>>()?)
}

fn choices(raw: &str) -> Vec<String> {
    raw.split(',')
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(str::to_owned)
        .collect()
}

pub fn find(db: &Connection, id: i64) -> Result<Survey> {
    let (title, description) = db
        .query_row(
            "SELECT title,description FROM surveys WHERE id=?",
            [id],
            |r| Ok((r.get(0)?, r.get(1)?)),
        )
        .optional()?
        .ok_or_else(missing)?;
    let mut stmt = db.prepare(
        "SELECT id,content,question_type,coalesce(choices,'')
         FROM questions WHERE survey_id=? ORDER BY id",
    )?;
    let questions = stmt
        .query_map([id], |r| {
            Ok(Question {
                id: r.get(0)?,
                content: r.get(1)?,
                question_type: r.get(2)?,
                choices: choices(&r.get::<_, String>(3)?),
            })
        })?
        .collect::<rusqlite::Result<_>>()?;
    Ok(Survey {
        id,
        title,
        description,
        questions,
    })
}

pub fn create(db: &Connection, title: &str, description: &str) -> Result<i64> {
    let title = required(title, "问卷标题", 100)?;
    let description = optional(description, "问卷描述", 5000)?;
    db.execute(
        "INSERT INTO surveys(title,description) VALUES(?,?)",
        params![title, description],
    )?;
    Ok(db.last_insert_rowid())
}

pub fn answered(db: &Connection, id: i64, student: Option<i64>) -> Result<bool> {
    Ok(db.exists(
        "SELECT 1 FROM answers a JOIN questions q ON q.id=a.question_id
        WHERE q.survey_id=?1 AND (?2 IS NULL OR a.student_id=?2)",
        params![id, student],
    )?)
}

fn prepare_edit(db: &Connection, id: i64) -> Result<()> {
    if !db.exists("SELECT 1 FROM surveys WHERE id=?", [id])? {
        return Err(missing());
    }
    if answered(db, id, None)? {
        return Err(bad("该问卷已收到答卷，不能再修改题目。请新建一份问卷。"));
    }
    db.execute("DELETE FROM analysis_reports WHERE survey_id=?", [id])?;
    Ok(())
}

pub fn add_question(
    db: &mut Connection,
    id: i64,
    content: &str,
    kind: &str,
    raw: &str,
) -> Result<()> {
    let content = required(content, "问题内容", 2000)?;
    let options = match kind {
        "问答题" => None,
        "选择题" => {
            let options = choices(required(raw, "选择题选项", 2000)?);
            if options.len() < 2 {
                return Err(bad("选择题至少需要两个非空选项。"));
            }
            if options.iter().collect::<HashSet<_>>().len() != options.len() {
                return Err(bad("选择题选项不能重复。"));
            }
            if options.iter().any(|s| s.chars().count() > 200) {
                return Err(bad("每个选项不能超过 200 个字符。"));
            }
            Some(options.join(","))
        }
        _ => return Err(bad("不支持的问题类型。")),
    };
    let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
    prepare_edit(&tx, id)?;
    tx.execute(
        "INSERT INTO questions(survey_id,content,question_type,choices) VALUES(?,?,?,?)",
        params![id, content, kind, options],
    )?;
    tx.commit()?;
    Ok(())
}

pub fn delete_question(db: &mut Connection, question: i64) -> Result<i64> {
    let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
    let id = tx
        .query_row(
            "SELECT survey_id FROM questions WHERE id=?",
            [question],
            |r| r.get(0),
        )
        .optional()?
        .ok_or_else(missing)?;
    prepare_edit(&tx, id)?;
    tx.execute("DELETE FROM questions WHERE id=?", [question])?;
    tx.commit()?;
    Ok(id)
}

pub fn delete(db: &mut Connection, id: i64) -> Result<()> {
    let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
    tx.execute("DELETE FROM analysis_reports WHERE survey_id=?", [id])?;
    tx.execute(
        "DELETE FROM answers WHERE question_id IN (SELECT id FROM questions WHERE survey_id=?)",
        [id],
    )?;
    tx.execute("DELETE FROM questions WHERE survey_id=?", [id])?;
    if tx.execute("DELETE FROM surveys WHERE id=?", [id])? == 0 {
        return Err(missing());
    }
    tx.commit()?;
    Ok(())
}

// Serialize the final question lookup and all writes with edits and other submissions.
pub fn submit(
    db: &mut Connection,
    id: i64,
    student: i64,
    form: &HashMap<String, String>,
) -> Result<bool> {
    let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
    let survey = find(&tx, id)?;
    if answered(&tx, id, Some(student))? {
        return Ok(false);
    }
    if survey.questions.is_empty() {
        return Err(bad("该问卷尚未包含问题，不能提交。"));
    }
    if form.keys().filter(|k| k.starts_with("answer_")).count() != survey.questions.len() {
        return Err(bad("答卷字段不完整，请刷新页面后重新填写。"));
    }
    for q in survey.questions {
        let raw = form
            .get(&format!("answer_{}", q.id))
            .ok_or_else(|| bad("答卷字段不完整，请刷新页面后重新填写。"))?;
        let content = required(raw, &format!("第 {} 题答案", q.id), 5000)?;
        match q.question_type.as_str() {
            "选择题" if q.choices.len() < 2 || !q.choices.iter().any(|v| v == content) => {
                return Err(bad("选择题答案无效，请从给定选项中选择。"));
            }
            "问答题" | "选择题" => (),
            _ => return Err(bad("问卷包含不支持的问题类型。")),
        }
        tx.execute(
            "INSERT INTO answers(student_id,question_id,content) VALUES(?,?,?)",
            params![student, q.id, content],
        )?;
    }
    tx.commit()?;
    Ok(true)
}
