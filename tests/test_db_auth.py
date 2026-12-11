"""Veritabanı izolasyonu ve kimlik doğrulama birim testleri."""

from __future__ import annotations

from pathlib import Path

import pytest

from app import auth
from database import repository as repo
from database.db import init_db


@pytest.fixture()
def temp_db(tmp_path: Path) -> Path:
    db_file = tmp_path / "test_kredi.db"
    init_db(db_file)
    return db_file


def test_register_and_authenticate_hashes_password(temp_db: Path) -> None:
    user = auth.register_user(
        email="ali@example.com",
        password="GucluParola123!",
        full_name="Ali Yılmaz",
        db_path=temp_db,
    )
    assert user["email"] == "ali@example.com"
    assert user["password_hash"] != "GucluParola123!"
    assert user["password_hash"].startswith("$2")

    ok = auth.authenticate_user("ali@example.com", "GucluParola123!", db_path=temp_db)
    assert ok is not None
    assert "password_hash" not in ok
    assert ok["full_name"] == "Ali Yılmaz"

    bad = auth.authenticate_user("ali@example.com", "YanlisParola", db_path=temp_db)
    assert bad is None


def test_password_reset_flow(temp_db: Path) -> None:
    auth.register_user("veli@example.com", "EskiSifre1", "Veli Kaya", db_path=temp_db)
    found, raw_token = auth.request_password_reset("veli@example.com", db_path=temp_db)
    assert found is True
    assert raw_token is not None

    changed = auth.reset_password_with_token(
        "veli@example.com", raw_token, "YeniSifre2!", db_path=temp_db
    )
    assert changed is True
    assert auth.authenticate_user("veli@example.com", "EskiSifre1", db_path=temp_db) is None
    assert auth.authenticate_user("veli@example.com", "YeniSifre2!", db_path=temp_db) is not None

    # Token tek kullanımlık olmalı
    reused = auth.reset_password_with_token(
        "veli@example.com", raw_token, "BaskaSifre3!", db_path=temp_db
    )
    assert reused is False


def test_user_data_isolation(temp_db: Path) -> None:
    u1 = auth.register_user("u1@example.com", "Sifre1234", "Kullanıcı Bir", db_path=temp_db)
    u2 = auth.register_user("u2@example.com", "Sifre1234", "Kullanıcı İki", db_path=temp_db)

    repo.save_financial_profile(u1["id"], {"monthly_income": 50000}, db_path=temp_db)
    assert repo.get_financial_profile(u1["id"], db_path=temp_db)["monthly_income"] == 50000
    assert repo.get_financial_profile(u2["id"], db_path=temp_db) is None

    a_id = repo.save_risk_analysis(
        user_id=u1["id"],
        input_data={"monthly_income": 50000},
        default_probability=0.12,
        risk_score=880,
        grade="A",
        risk_label="Düşük Risk",
        shap_data={"items": []},
        dice_data={"scenarios": []},
        db_path=temp_db,
    )

    assert len(repo.list_user_analyses(u1["id"], db_path=temp_db)) == 1
    assert len(repo.list_user_analyses(u2["id"], db_path=temp_db)) == 0
    assert repo.get_user_analysis_by_id(u2["id"], a_id, db_path=temp_db) is None
    assert repo.get_user_analysis_by_id(u1["id"], a_id, db_path=temp_db) is not None


def test_persistent_session_restore_and_revoke(temp_db: Path) -> None:
    u = auth.register_user("sess@example.com", "Sifre1234", "Oturum Test", db_path=temp_db)
    tok = auth.create_persistent_session(u["id"], last_page="report", db_path=temp_db)
    restored, page = auth.restore_user_from_session_token(tok, db_path=temp_db)
    assert restored is not None
    assert restored["id"] == u["id"]
    assert page == "report"

    auth.update_persistent_session_page(tok, "dice_view", db_path=temp_db)
    _, page2 = auth.restore_user_from_session_token(tok, db_path=temp_db)
    assert page2 == "dice_view"

    auth.revoke_persistent_session(tok, db_path=temp_db)
    restored_after, _ = auth.restore_user_from_session_token(tok, db_path=temp_db)
    assert restored_after is None

