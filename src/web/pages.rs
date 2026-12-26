use super::{Page, Request, Session, redirect};
use crate::{
    accounts::{self, Account, Role},
    analysis,
    error::{Error, Result, missing},
    surveys,
};
use axum::{http::StatusCode, response::Response};
use rusqlite::Connection;
use serde_json::json;

fn dashboard(user: &Account) -> &'static str {
    if user.role == "teacher" {
        "/teacher_index"
    } else {
        "/student_index"
    }
}

fn forbidden() -> Error {
    Error::Http(StatusCode::FORBIDDEN, "您没有访问此功能的权限。".into())
}

impl Request<'_> {
    pub(super) fn dispatch(
        &mut self,
        db: &mut Connection,
        page: Page,
        id: i64,
    ) -> Result<Response> {
        use Page::*;
        if matches!(page, Login | Register) {
            if self.user.is_some() {
                return redirect("/");
            }
            return if page == Login {
                self.login(db)
            } else {
                self.register(db)
            };
        }
        let Some(user) = self.user.as_ref() else {
            return redirect("/login");
        };
        match page {
            Home => redirect(dashboard(user)),
            Logout => {
                self.session = Session::new(None);
                redirect("/login")
            }
            Profile => self.profile(db),
            Password => self.password(db),
            Student | Complete | Thanks if user.role != "student" => Err(forbidden()),
            Teacher if user.role != "teacher" => Err(forbidden()),
            Student | Teacher => {
                let surveys = surveys::list(db, user.student_id)?;
                self.render("surveys/dashboard.html", json!({ "surveys": surveys }))
            }
            Complete => self.complete(db, id),
            Thanks if self.session.submitted => {
                self.render("surveys/submission_complete.html", json!({}))
            }
            Thanks => redirect("/student_index"),
            _ if user.role == "teacher" => self.teacher_page(db, page, id, user.id),
            _ => Err(forbidden()),
        }
    }

    fn teacher_page(
        &self,
        db: &mut Connection,
        page: Page,
        id: i64,
        user: i64,
    ) -> Result<Response> {
        use Page::*;
        match page {
            Create if self.post => {
                let id = surveys::create(db, self.field("title"), self.field("description"))?;
                redirect(&format!("/add_question/{id}"))
            }
            Create => self.render("surveys/create_survey.html", json!({})),
            Edit if self.post => {
                surveys::add_question(
                    db,
                    id,
                    self.field("content"),
                    self.field("question_type"),
                    self.field("choices"),
                )?;
                redirect(&format!("/add_question/{id}#add-question"))
            }
            Edit => {
                let survey = surveys::find(db, id)?;
                let locked = surveys::answered(db, id, None)?;
                self.render(
                    "surveys/manage_questions.html",
                    json!({ "survey": survey, "is_locked": locked }),
                )
            }
            Preview => self.render(
                "surveys/survey_preview.html",
                json!({ "survey": surveys::find(db, id)? }),
            ),
            DeleteQuestion => {
                let survey = surveys::delete_question(db, id)?;
                redirect(&format!("/add_question/{survey}#add-question"))
            }
            DeleteSurvey if self.post => {
                surveys::delete(db, id)?;
                redirect("/teacher_index")
            }
            DeleteSurvey => self.render(
                "surveys/delete_survey_confirmation.html",
                json!({ "survey": surveys::find(db, id)? }),
            ),
            Answers => {
                let survey = surveys::find(db, id)?;
                let responses = analysis::responses(db, id)?;
                self.render(
                    "analysis/student_answers.html",
                    json!({
                        "survey": survey,
                        "answers_by_student": responses,
                        "ai_enabled": self.app.config.ai_enabled()
                    }),
                )
            }
            Analyze => {
                let report = analysis::report(db, &self.app.config, id, user)?;
                self.render("analysis/survey_analysis.html", report)
            }
            _ => Err(missing()),
        }
    }

    fn login(&mut self, db: &Connection) -> Result<Response> {
        let page = "auth/sign_in.html";
        if !self.post {
            return self.render(page, json!({}));
        }
        match accounts::authenticate(db, self.field("identifier"), self.field("password"))? {
            None => self.dialog(
                page,
                json!({"login_error":"账号或密码不正确，请检查后重试。"}),
                StatusCode::UNAUTHORIZED,
            ),
            Some(user) => {
                self.session = Session::new(Some(user.id));
                redirect(dashboard(&user))
            }
        }
    }

    fn register(&self, db: &mut Connection) -> Result<Response> {
        let page = "auth/register_student.html";
        if !self.post {
            return self.render(page, json!({}));
        }
        let (name, email, phone) = (
            self.field("name").trim(),
            self.field("email").trim(),
            self.field("phone").trim(),
        );
        let role = Role::Student(phone);
        match accounts::create(db, name, email, self.field("password"), role) {
            Ok(address) => self.render(
                "auth/student_registered.html",
                json!({ "student_account": { "email": address } }),
            ),
            Err(Error::Http(status, message)) => {
                let data = json!({
                    "register_error": message,
                    "submitted_name": name,
                    "submitted_email": email,
                    "submitted_phone": phone
                });
                self.dialog(page, data, status)
            }
            Err(e) => Err(e),
        }
    }

    fn profile(&mut self, db: &mut Connection) -> Result<Response> {
        let page = "accounts/profile.html";
        let user = self.user.as_ref().ok_or_else(forbidden)?;
        if !self.post {
            let profile = std::mem::take(&mut self.session.profile_updated);
            let password = std::mem::take(&mut self.session.password_updated);
            return self.render(
                page,
                json!({"account":user,"profile_updated":profile,"password_updated":password}),
            );
        }
        let fields = accounts::Profile {
            email: self.field("email"),
            phone: self.field("phone"),
            school: self.field("school"),
            birthday: self.field("birthday"),
            student_number: self.field("student_number"),
            region: self.field("region"),
        };
        match accounts::update(db, user, fields) {
            Ok(()) => {
                self.session.profile_updated = true;
                redirect("/profile")
            }
            Err(Error::Http(status, message)) => self.dialog(
                page,
                json!({"account":user,"profile_error":message}),
                status,
            ),
            Err(e) => Err(e),
        }
    }

    fn password(&mut self, db: &Connection) -> Result<Response> {
        let page = "accounts/change_password.html";
        let user = self.user.as_ref().ok_or_else(forbidden)?;
        if !self.post {
            return self.render(page, json!({"account":user}));
        }
        match accounts::change_password(
            db,
            user.id,
            self.field("current_password"),
            self.field("new_password"),
            self.field("confirm_password"),
        ) {
            Ok(()) => {
                self.session.password_updated = true;
                redirect("/profile")
            }
            Err(Error::Http(status, message)) => self.dialog(
                page,
                json!({"account":user,"password_error":message}),
                status,
            ),
            Err(e) => Err(e),
        }
    }

    fn complete(&mut self, db: &mut Connection, id: i64) -> Result<Response> {
        let student = self
            .user
            .as_ref()
            .and_then(|u| u.student_id)
            .ok_or_else(|| {
                Error::Http(
                    StatusCode::FORBIDDEN,
                    "该学生账户尚未关联学生资料，请联系教师。".into(),
                )
            })?;
        if self.post {
            if surveys::submit(db, id, student, &self.form)? {
                self.session.submitted = true;
                return redirect("/thank_you");
            }
        } else if !surveys::answered(db, id, Some(student))? {
            return self.render(
                "surveys/complete_survey.html",
                json!({"survey":surveys::find(db,id)?}),
            );
        }
        self.render("surveys/already_submitted.html", json!({}))
    }
}
