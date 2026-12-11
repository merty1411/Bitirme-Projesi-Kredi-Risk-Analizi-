"""Kimlik doğrulama, parola güvenliği, Google OAuth 2.0 ve oturum yönetimi."""

from __future__ import annotations

import hashlib
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import bcrypt
import requests
from dotenv import load_dotenv

from database import repository as repo
from database.db import DEFAULT_DB_PATH, init_db

load_dotenv()

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def hash_password(password: str) -> str:
    """Parolayı bcrypt ile tuzlayarak güvenli biçimde hash'ler."""
    if not password or len(password) < 6:
        raise ValueError("Parola en az 6 karakter olmalıdır.")
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12))
    return hashed.decode("utf-8")


def verify_password(password: str, password_hash: str | None) -> bool:
    """Girilen parolayı saklanan bcrypt hash'i ile doğrular."""
    if not password or not password_hash:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def validate_email(email: str) -> str:
    """E-posta biçimini doğrular ve normalize eder."""
    cleaned = (email or "").strip().lower()
    if not EMAIL_REGEX.match(cleaned):
        raise ValueError("Lütfen geçerli bir e-posta adresi giriniz.")
    return cleaned


def register_user(
    email: str,
    password: str,
    full_name: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    """Yeni e-posta/şifre kullanıcısı kaydeder."""
    init_db(db_path)
    cleaned_email = validate_email(email)
    if not full_name or len(full_name.strip()) < 2:
        raise ValueError("Lütfen ad ve soyadınızı giriniz.")
    if repo.get_user_by_email(cleaned_email, db_path=db_path):
        raise ValueError("Bu e-posta adresi ile kayıtlı bir hesap zaten mevcut.")

    pw_hash = hash_password(password)
    return repo.create_user(
        email=cleaned_email,
        full_name=full_name.strip(),
        password_hash=pw_hash,
        auth_provider="local",
        email_verified=False,
        db_path=db_path,
    )


def authenticate_user(
    email: str,
    password: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any] | None:
    """E-posta ve şifre ile kullanıcı oturumu doğrular."""
    init_db(db_path)
    cleaned_email = (email or "").strip().lower()
    user = repo.get_user_by_email(cleaned_email, db_path=db_path)
    if not user:
        return None
    if not verify_password(password, user.get("password_hash")):
        return None
    return _sanitize_user(user)


def request_password_reset(
    email: str,
    ttl_minutes: int = 30,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> tuple[bool, str | None]:
    """Şifre sıfırlama token'ı üretir; hash'ini saklar, ham token'ı iletir."""
    init_db(db_path)
    cleaned_email = validate_email(email)
    user = repo.get_user_by_email(cleaned_email, db_path=db_path)
    if not user:
        return False, None

    raw_token = secrets.token_urlsafe(16)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    expires_at = (datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)).isoformat()
    repo.create_password_reset_token(
        user_id=user["id"],
        token_hash=token_hash,
        expires_at=expires_at,
        db_path=db_path,
    )
    return True, raw_token


def reset_password_with_token(
    email: str,
    raw_token: str,
    new_password: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Sıfırlama token'ını doğrulayarak kullanıcı parolasını günceller."""
    init_db(db_path)
    cleaned_email = validate_email(email)
    user = repo.get_user_by_email(cleaned_email, db_path=db_path)
    if not user:
        return False

    token_hash = hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()
    now_iso = datetime.now(timezone.utc).isoformat()
    record = repo.get_valid_reset_token(
        user_id=user["id"],
        token_hash=token_hash,
        now_iso=now_iso,
        db_path=db_path,
    )
    if not record:
        return False

    new_hash = hash_password(new_password)
    repo.update_user_password(user["id"], new_hash, db_path=db_path)
    repo.mark_reset_token_used(record["id"], db_path=db_path)
    return True


def is_google_oauth_configured() -> bool:
    """Ortam değişkenlerinde Google OAuth istemci bilgilerinin tanımlı olup olmadığını kontrol eder."""
    return bool(os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET"))


def build_google_auth_url(state: str) -> str | None:
    """Google OAuth 2.0 yetkilendirme URL'sini üretir."""
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8501")
    if not client_id:
        return None
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "state": state,
        "prompt": "select_account",
    }
    return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"


def complete_google_oauth(
    code: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    """Google OAuth yetkilendirme kodunu token ve kullanıcı profiline dönüştürür."""
    init_db(db_path)
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8501")
    if not client_id or not client_secret:
        raise RuntimeError("Google OAuth ortam değişkenleri yapılandırılmamış.")

    token_resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
        timeout=15,
    )
    token_resp.raise_for_status()
    access_token = token_resp.json().get("access_token")
    if not access_token:
        raise RuntimeError("Google erişim belirteci alınamadı.")

    info_resp = requests.get(
        "https://openidconnect.googleapis.com/v1/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=15,
    )
    info_resp.raise_for_status()
    profile = info_resp.json()

    email = validate_email(profile["email"])
    full_name = profile.get("name") or email.split("@")[0]
    google_sub = profile.get("sub")

    existing = repo.get_user_by_email(email, db_path=db_path)
    if existing:
        if not existing.get("email_verified"):
            repo.mark_email_verified(existing["id"], db_path=db_path)
            existing = repo.get_user_by_id(existing["id"], db_path=db_path)
        return _sanitize_user(existing)

    created = repo.create_user(
        email=email,
        full_name=full_name,
        password_hash=None,
        auth_provider="google",
        google_sub=google_sub,
        email_verified=bool(profile.get("email_verified", True)),
        db_path=db_path,
    )
    return _sanitize_user(created)


def create_persistent_session(
    user_id: int,
    last_page: str = "dashboard",
    ttl_days: int = 7,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> str:
    """Tarayıcı yenilemelerinde oturumu korumak için güvenli kalıcı oturum belirteci üretir."""
    init_db(db_path)
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    expires_at = (datetime.now(timezone.utc) + timedelta(days=ttl_days)).isoformat()
    repo.create_user_session(
        user_id=user_id,
        token_hash=token_hash,
        last_page=last_page,
        expires_at=expires_at,
        db_path=db_path,
    )
    return raw_token


def restore_user_from_session_token(
    raw_token: str | None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> tuple[dict[str, Any] | None, str | None]:
    """Çerezden gelen belirteci doğrulayarak kullanıcı ve son açık sayfayı geri yükler."""
    if not raw_token:
        return None, None
    init_db(db_path)
    token_hash = hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()
    now_iso = datetime.now(timezone.utc).isoformat()
    sess = repo.get_valid_user_session(token_hash, now_iso=now_iso, db_path=db_path)
    if not sess:
        return None, None
    user = repo.get_user_by_id(int(sess["user_id"]), db_path=db_path)
    if not user:
        return None, None
    return _sanitize_user(user), str(sess.get("last_page", "dashboard"))


def update_persistent_session_page(
    raw_token: str | None,
    page: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> None:
    """Kullanıcının gezdiği son sayfayı kalıcı oturumda günceller."""
    if not raw_token:
        return
    token_hash = hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()
    repo.update_user_session_page(token_hash, last_page=page, db_path=db_path)


def revoke_persistent_session(
    raw_token: str | None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> None:
    """Çıkış yapıldığında kalıcı oturum kaydını iptal eder."""
    if not raw_token:
        return
    token_hash = hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()
    repo.delete_user_session(token_hash, db_path=db_path)


def _sanitize_user(user: dict[str, Any]) -> dict[str, Any]:
    """Kullanıcı nesnesinden parola hash bilgisini çıkararak güvenli sözlük döndürür."""
    sanitized = dict(user)
    sanitized.pop("password_hash", None)
    return sanitized

