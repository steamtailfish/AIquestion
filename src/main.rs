mod accounts;
mod analysis;
mod config;
mod db;
mod demo;
mod error;
mod password;
mod surveys;
mod web;

use anyhow::{Result, ensure};
use clap::{Args, Parser, Subcommand};
use config::Config;
use std::{
    fs,
    io::{self, Write},
    path::Path,
};

#[derive(Parser)]
#[command(version, about = "智能化问卷调研系统")]
struct Cli {
    #[command(subcommand)]
    command: Option<Command>,
}

#[derive(Subcommand)]
enum Command {
    /// 启动 HTTP 服务（默认）
    Serve,
    /// 创建教师账户
    CreateTeacher {
        #[arg(long)]
        name: Option<String>,
        #[command(flatten)]
        credentials: Credentials,
    },
    /// 更新教师密码
    ResetTeacherPassword(Credentials),
    /// 补齐本地演示数据
    SeedDemoData,
    /// 永久删除当前数据库及其辅助文件
    ResetDatabase {
        #[arg(long)]
        confirm: bool,
    },
}

#[derive(Args)]
struct Credentials {
    #[arg(long)]
    email: Option<String>,
    /// 省略时交互输入，避免密码出现在命令历史中
    #[arg(long)]
    password: Option<String>,
}

fn prompt(input: Option<String>, label: &str) -> Result<String> {
    if let Some(s) = input {
        return Ok(s);
    }
    print!("{label}：");
    io::stdout().flush()?;
    let mut s = String::new();
    io::stdin().read_line(&mut s)?;
    Ok(s.trim().into())
}

impl Credentials {
    fn read(self) -> Result<(String, String)> {
        let email = prompt(self.email, "教师邮箱")?;
        let password = if let Some(pass) = self.password {
            pass
        } else {
            let pass = rpassword::prompt_password("教师密码：")?;
            ensure!(
                pass == rpassword::prompt_password("请再次输入密码：")?,
                "两次输入的密码不一致。"
            );
            pass
        };
        Ok((email, password))
    }
}

fn reset(path: &Path, confirm: bool) -> Result<()> {
    ensure!(
        confirm,
        "将永久删除 {}，请先停止服务并使用 --confirm 明确确认。",
        path.display()
    );
    ensure!(
        !path.is_dir() && !path.is_symlink(),
        "数据库路径不能是目录或符号链接。"
    );
    if path.is_file() && path.metadata()?.len() > 0 {
        use io::Read;
        let mut header = [0; 16];
        fs::File::open(path)?.read_exact(&mut header)?;
        ensure!(
            &header == b"SQLite format 3\0",
            "目标不是 SQLite 数据库，已拒绝删除。"
        );
    }
    let mut removed = false;
    for suffix in ["", "-wal", "-shm", "-journal"] {
        let mut name = path.as_os_str().to_owned();
        name.push(suffix);
        let file = Path::new(&name);
        if file.is_file() {
            fs::remove_file(file)?;
            if !removed {
                println!("已永久删除以下数据库文件：")
            }
            println!("  {}", file.display());
            removed = true;
        }
    }
    if !removed {
        println!("当前数据库不存在，无需删除。")
    }
    Ok(())
}

fn main() -> Result<()> {
    let command = Cli::parse().command.unwrap_or(Command::Serve);
    let config = Config::load()?;
    if let Command::ResetDatabase { confirm } = command {
        return reset(&config.db, confirm);
    }
    if matches!(command, Command::Serve) {
        let endpoint = (config.host.clone(), config.port);
        let path = config.db.clone();
        let app = web::router(config)?;
        db::initialize(&path)?;
        return tokio::runtime::Runtime::new()?.block_on(async move {
            let listener = tokio::net::TcpListener::bind(endpoint).await?;
            println!("http://{}", listener.local_addr()?);
            axum::serve(listener, app).await?;
            Ok(())
        });
    }
    let mut db = db::initialize(&config.db)?;
    match command {
        Command::CreateTeacher { name, credentials } => {
            let name = prompt(name, "教师姓名")?;
            let (email, password) = credentials.read()?;
            let email =
                accounts::create(&mut db, &name, &email, &password, accounts::Role::Teacher)?;
            println!("已创建教师账户：{email}");
        }
        Command::ResetTeacherPassword(credentials) => {
            let (email, password) = credentials.read()?;
            let email = accounts::reset_teacher(&db, &email, &password)?;
            println!("已更新教师账户密码：{email}");
        }
        Command::SeedDemoData => demo::seed(&mut db)?,
        _ => unreachable!(),
    }
    Ok(())
}

#[cfg(test)]
mod tests;
