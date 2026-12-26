// Keep the Werkzeug method$salt$hex format for databases shared with older releases.
use crate::error::{Error, Result, bad};
use rand::{Rng, distributions::Alphanumeric};
use scrypt::{Params, scrypt};
use subtle::ConstantTimeEq;

pub fn hash(password: &str) -> Result<String> {
    if password.chars().count() < 12 {
        return Err(bad("密码至少需要 12 个字符。"));
    }
    if password.trim().is_empty() {
        return Err(bad("密码不能只包含空白字符。"));
    }
    let salt: String = rand::thread_rng()
        .sample_iter(Alphanumeric)
        .take(16)
        .map(char::from)
        .collect();
    let mut output = [0; 64];
    scrypt(
        password.as_bytes(),
        salt.as_bytes(),
        &Params::new(15, 8, 1, 64).unwrap(),
        &mut output,
    )
    .map_err(|_| Error::Password)?;
    Ok(format!("scrypt:32768:8:1${salt}${}", hex::encode(output)))
}

pub fn verify(stored: &str, password: &str) -> bool {
    let fields: Vec<_> = stored.split('$').collect();
    let [method, salt, digest] = fields.as_slice() else {
        return false;
    };
    let Ok(expected) = hex::decode(digest) else {
        return false;
    };
    let mut output = [0u8; 64];
    let password = password.as_bytes();
    let salt = salt.as_bytes();
    let len = match method.split(':').collect::<Vec<_>>().as_slice() {
        ["scrypt", n, r, p] => {
            let (Ok(n), Ok(r), Ok(p)) = (n.parse::<u32>(), r.parse::<u32>(), p.parse::<u32>())
            else {
                return false;
            };
            if !n.is_power_of_two() || n > 131072 || r > 8 || p > 4 {
                return false;
            }
            let Ok(params) = Params::new(n.ilog2() as u8, r, p, 64) else {
                return false;
            };
            if scrypt(password, salt, &params, &mut output).is_err() {
                return false;
            }
            64
        }
        ["pbkdf2", algorithm, rounds] => {
            let Ok(rounds @ 1..=10_000_000) = rounds.parse() else {
                return false;
            };
            match *algorithm {
                "sha256" => {
                    pbkdf2::pbkdf2_hmac::<sha2::Sha256>(password, salt, rounds, &mut output[..32]);
                    32
                }
                "sha512" => {
                    pbkdf2::pbkdf2_hmac::<sha2::Sha512>(password, salt, rounds, &mut output);
                    64
                }
                _ => return false,
            }
        }
        _ => return false,
    };
    output[..len].ct_eq(&expected).into()
}
