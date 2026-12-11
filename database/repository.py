"""Kullanıcı bazlı izole veritabanı CRUD işlemleri."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from database.db import DEFAULT_DB_PATH, db_session


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_user(
    email: str,
    full_name: str,
    password_hash: str | None = None,
    auth_provider: str = "local",
    google_sub: str | None = None,
    email_verified: bool = False,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    """Yeni kullanıcı kaydı oluşturur ve kullanıcı sözlüğünü döndürür."""
    now = _utc_now_iso()
    normalized_email = email.strip().lower()
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO users (
                email, password_hash, full_name, auth_provider,
                google_sub, email_verified, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                normalized_email,
                password_hash,
                full_name.strip(),
                auth_provider,
                google_sub,
                int(email_verified),
                now,
                now,
            ),
        )
        user_id = cur.lastrowid
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row)


def get_user_by_email(email: str, db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    """E-posta adresine göre kullanıcıyı getirir."""
    normalized_email = email.strip().lower()
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?", (normalized_email,)
        ).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: int, db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    """Kullanıcı kimliğine göre kullanıcıyı getirir."""
    with db_session(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def update_user_profile(
    user_id: int,
    full_name: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any] | None:
    """Kullanıcının ad-soyad bilgisini günceller."""
    now = _utc_now_iso()
    with db_session(db_path) as conn:
        conn.execute(
            "UPDATE users SET full_name = ?, updated_at = ? WHERE id = ?",
            (full_name.strip(), now, user_id),
        )
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def update_user_password(
    user_id: int,
    new_password_hash: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> None:
    """Kullanıcının parola hash'ini günceller."""
    now = _utc_now_iso()
    with db_session(db_path) as conn:
        conn.execute(
            "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
            (new_password_hash, now, user_id),
        )


def mark_email_verified(user_id: int, db_path: Path | str = DEFAULT_DB_PATH) -> None:
    """Kullanıcı e-postasını doğrulanmış olarak işaretler."""
    now = _utc_now_iso()
    with db_session(db_path) as conn:
        conn.execute(
            "UPDATE users SET email_verified = 1, updated_at = ? WHERE id = ?",
            (now, user_id),
        )


def save_financial_profile(
    user_id: int,
    profile: dict[str, Any],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> None:
    """Kullanıcıya ait finansal profil verisini kaydeder veya günceller."""
    now = _utc_now_iso()
    payload = json.dumps(profile, ensure_ascii=False)
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO financial_profiles (user_id, profile_json, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                profile_json = excluded.profile_json,
                updated_at = excluded.updated_at
            """,
            (user_id, payload, now),
        )


def get_financial_profile(
    user_id: int, db_path: Path | str = DEFAULT_DB_PATH
) -> dict[str, Any] | None:
    """Yalnızca ilgili kullanıcıya ait finansal profili döndürür."""
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT profile_json, updated_at FROM financial_profiles WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    if not row:
        return None
    data = json.loads(row["profile_json"])
    data["_updated_at"] = row["updated_at"]
    return data


def delete_financial_profile(user_id: int, db_path: Path | str = DEFAULT_DB_PATH) -> None:
    """Kullanıcının kayıtlı finansal profilini siler."""
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM financial_profiles WHERE user_id = ?", (user_id,))


def save_risk_analysis(
    user_id: int,
    input_data: dict[str, Any],
    default_probability: float,
    risk_score: int,
    grade: str,
    risk_label: str,
    shap_data: dict[str, Any],
    dice_data: dict[str, Any],
    is_demo: bool = False,
    source_label: str = "Kullanıcı Analizi",
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Kullanıcıya ait analiz sonucunu veritabanına kaydeder ve kayıt ID döndürür."""
    now = _utc_now_iso()
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO risk_analyses (
                user_id, input_json, default_probability, risk_score,
                grade, risk_label, shap_json, dice_json,
                is_demo, source_label, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                json.dumps(input_data, ensure_ascii=False),
                float(default_probability),
                int(risk_score),
                grade,
                risk_label,
                json.dumps(shap_data, ensure_ascii=False),
                json.dumps(dice_data, ensure_ascii=False),
                int(is_demo),
                source_label,
                now,
            ),
        )
        return int(cur.lastrowid)


def list_user_analyses(
    user_id: int,
    limit: int = 50,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Yalnızca ilgili kullanıcıya ait analiz geçmişini yeninden eskiye listeler."""
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM risk_analyses
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [_deserialize_analysis_row(row) for row in rows]


def get_user_analysis_by_id(
    user_id: int,
    analysis_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any] | None:
    """Kullanıcı izolasyonu sağlayarak tekil analiz kaydını getirir."""
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM risk_analyses WHERE id = ? AND user_id = ?",
            (analysis_id, user_id),
        ).fetchone()
    return _deserialize_analysis_row(row) if row else None


def _deserialize_analysis_row(row: Any) -> dict[str, Any]:
    item = dict(row)
    item["input_data"] = json.loads(item.pop("input_json"))
    item["shap_data"] = json.loads(item.pop("shap_json"))
    item["dice_data"] = json.loads(item.pop("dice_json"))
    item["is_demo"] = bool(item["is_demo"])
    return item


def create_password_reset_token(
    user_id: int,
    token_hash: str,
    expires_at: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Şifre sıfırlama token kaydı oluşturur."""
    now = _utc_now_iso()
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO password_reset_tokens (user_id, token_hash, expires_at, used, created_at)
            VALUES (?, ?, ?, 0, ?)
            """,
            (user_id, token_hash, expires_at, now),
        )
        return int(cur.lastrowid)


def get_valid_reset_token(
    user_id: int,
    token_hash: str,
    now_iso: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any] | None:
    """Süresi dolmamış ve kullanılmamış şifre sıfırlama token'ını getirir."""
    with db_session(db_path) as conn:
        row = conn.execute(
            """
            SELECT * FROM password_reset_tokens
            WHERE user_id = ? AND token_hash = ? AND used = 0 AND expires_at > ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id, token_hash, now_iso),
        ).fetchone()
    return dict(row) if row else None


def mark_reset_token_used(token_id: int, db_path: Path | str = DEFAULT_DB_PATH) -> None:
    """Şifre sıfırlama token'ını kullanılmış olarak işaretler."""
    with db_session(db_path) as conn:
        conn.execute(
            "UPDATE password_reset_tokens SET used = 1 WHERE id = ?",
            (token_id,),
        )


def create_user_session(
    user_id: int,
    token_hash: str,
    last_page: str,
    expires_at: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> None:
    """Kalıcı oturum token hash'ini ve son sayfayı kaydeder."""
    now = _utc_now_iso()
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO user_sessions (user_id, token_hash, last_page, expires_at, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, token_hash, last_page, expires_at, now),
        )


def get_valid_user_session(
    token_hash: str,
    now_iso: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any] | None:
    """Süresi dolmamış oturum kaydını döndürür."""
    with db_session(db_path) as conn:
        row = conn.execute(
            """
            SELECT * FROM user_sessions
            WHERE token_hash = ? AND expires_at > ?
            LIMIT 1
            """,
            (token_hash, now_iso),
        ).fetchone()
    return dict(row) if row else None


def update_user_session_page(
    token_hash: str,
    last_page: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> None:
    """Aktif oturumun son görüntülenen sayfasını günceller."""
    with db_session(db_path) as conn:
        conn.execute(
            "UPDATE user_sessions SET last_page = ? WHERE token_hash = ?",
            (last_page, token_hash),
        )


def delete_user_session(token_hash: str, db_path: Path | str = DEFAULT_DB_PATH) -> None:
    """Oturumu veritabanından siler (çıkış yapıldığında)."""
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM user_sessions WHERE token_hash = ?", (token_hash,))

