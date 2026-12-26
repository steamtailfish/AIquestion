use axum::http::{HeaderMap, header};
use chrono::Utc;
use cookie::{Cookie, CookieJar, Key, SameSite};
use serde::{Deserialize, Serialize};
use subtle::ConstantTimeEq;

#[derive(Serialize, Deserialize, PartialEq, Clone)]
pub struct Session {
    pub user: Option<i64>,
    pub csrf: String,
    pub submitted: bool,
    pub profile_updated: bool,
    pub password_updated: bool,
    expires: i64,
}

impl Session {
    pub fn new(user: Option<i64>) -> Self {
        Self {
            user,
            csrf: hex::encode(rand::random::<[u8; 32]>()),
            submitted: false,
            profile_updated: false,
            password_updated: false,
            expires: Utc::now().timestamp() + 31 * 86400,
        }
    }
    pub fn load(headers: &HeaderMap, key: &Key) -> Option<Self> {
        let raw = headers.get(header::COOKIE)?.to_str().ok()?;
        let cookie = Cookie::split_parse(raw)
            .flatten()
            .find(|c| c.name() == "aiquestion")?;
        let mut jar = CookieJar::new();
        jar.add_original(cookie.into_owned());
        let signed = jar.signed(key).get("aiquestion")?;
        let session: Self = serde_json::from_slice(&hex::decode(signed.value()).ok()?).ok()?;
        (session.expires > Utc::now().timestamp()).then_some(session)
    }
    pub fn valid(&self, token: &str) -> bool {
        self.csrf.as_bytes().ct_eq(token.as_bytes()).into()
    }
    pub fn save(&self, key: &Key, secure: bool) -> String {
        let value = hex::encode(serde_json::to_vec(self).unwrap());
        let mut jar = CookieJar::new();
        jar.signed_mut(key).add(
            Cookie::build(("aiquestion", value))
                .path("/")
                .http_only(true)
                .secure(secure)
                .same_site(SameSite::Lax)
                .build(),
        );
        jar.get("aiquestion").unwrap().to_string()
    }
}
