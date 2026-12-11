"""
Integration tests for Phase 3.3: HttpOnly Cookie Sessions, CSRF Protection,
Cookie Security Attributes, Production Docs Hardening, CORS, and Protected Uploads.
"""
from __future__ import annotations

import io
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient
from jose import jwt as _jwt

from app.core.config import get_settings


def _cookie_headers(client: TestClient) -> dict[str, str]:
    csrf = client.cookies.get("mm_csrf_token", "")
    return {"X-CSRF-Token": csrf}


def test_login_and_register_set_httponly_and_csrf_cookies(client: TestClient):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Cookie Teacher",
            "email": "cookie.teacher@mathmax.io",
            "password": "Password123!",
            "role": "teacher",
        },
    )
    assert reg.status_code == 201
    set_cookies = reg.headers.get_list("set-cookie")
    auth_cookie_hdr = [c for c in set_cookies if c.startswith("mm_access_token=")][0]
    csrf_cookie_hdr = [c for c in set_cookies if c.startswith("mm_csrf_token=")][0]

    assert "HttpOnly" in auth_cookie_hdr
    assert "SameSite=lax" in auth_cookie_hdr or "samesite=lax" in auth_cookie_hdr.lower()
    assert "Path=/" in auth_cookie_hdr
    assert "HttpOnly" not in csrf_cookie_hdr

    # Clear client cookies and verify login also sets both cookies
    client.cookies.clear()
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "cookie.teacher@mathmax.io", "password": "Password123!"},
    )
    assert login_res.status_code == 200
    assert client.cookies.get("mm_access_token")
    assert client.cookies.get("mm_csrf_token")


def test_cookie_authenticated_requests_and_logout_clearing(client: TestClient):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Session User",
            "email": "session.user@mathmax.io",
            "password": "Password123!",
            "role": "teacher",
        },
    )

    # Authenticated GET via HttpOnly cookie only (no Authorization header)
    me_res = client.get("/api/v1/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["user"]["email"] == "session.user@mathmax.io"

    subs_res = client.get("/api/v1/subjects")
    assert subs_res.status_code == 200

    # Logout with CSRF header clears cookies
    logout_res = client.post("/api/v1/auth/logout", headers=_cookie_headers(client))
    assert logout_res.status_code == 200
    assert logout_res.json()["ok"] is True

    # Subsequent request without cookies returns 401
    after_res = client.get("/api/v1/auth/me")
    assert after_res.status_code == 401


def test_invalid_and_expired_cookie_rejected(client: TestClient):
    # Invalid cookie
    client.cookies.set("mm_access_token", "invalid.jwt.cookie")
    assert client.get("/api/v1/auth/me").status_code == 401

    # Expired cookie
    settings = get_settings()
    expired_token = _jwt.encode(
        {
            "sub": "000000000000000000000001",
            "exp": datetime.now(timezone.utc) - timedelta(seconds=10),
            "iat": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    client.cookies.set("mm_access_token", expired_token)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_csrf_protection_enforced_for_cookie_mutations(client: TestClient):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "CSRF Teacher",
            "email": "csrf.teacher@mathmax.io",
            "password": "Password123!",
            "role": "teacher",
        },
    )

    # Missing X-CSRF-Token -> 403
    no_csrf = client.post("/api/v1/subjects", json={"name": "No CSRF", "color": "#7c3aed"})
    assert no_csrf.status_code == 403
    assert "CSRF" in no_csrf.json()["detail"]

    # Mismatched X-CSRF-Token -> 403
    bad_csrf = client.post(
        "/api/v1/subjects",
        json={"name": "Bad CSRF", "color": "#7c3aed"},
        headers={"X-CSRF-Token": "wrong-token"},
    )
    assert bad_csrf.status_code == 403

    # Valid matching X-CSRF-Token -> 201
    good_csrf = client.post(
        "/api/v1/subjects",
        json={"name": "Valid CSRF", "color": "#7c3aed"},
        headers=_cookie_headers(client),
    )
    assert good_csrf.status_code == 201
    sub_id = good_csrf.json()["subject"]["id"]

    # PATCH without CSRF -> 403; with CSRF -> 200
    assert client.patch(f"/api/v1/subjects/{sub_id}", json={"name": "X"}).status_code == 403
    assert client.patch(
        f"/api/v1/subjects/{sub_id}",
        json={"name": "Updated CSRF"},
        headers=_cookie_headers(client),
    ).status_code == 200

    # Empty or invalid Bearer header must NOT bypass CSRF via cookie fallback
    empty_bearer = client.post(
        "/api/v1/subjects",
        json={"name": "Bypass Attempt", "color": "#000"},
        headers={"Authorization": "Bearer "},
    )
    assert empty_bearer.status_code == 403

    invalid_bearer = client.post(
        "/api/v1/subjects",
        json={"name": "Bypass Attempt 2", "color": "#000"},
        headers={"Authorization": "Bearer invalid.jwt.value"},
    )
    assert invalid_bearer.status_code == 401


def test_browser_cookie_login_and_register_omit_raw_jwt_from_json(client: TestClient):
    reg = client.post(
        "/api/v1/auth/register",
        headers={"X-Auth-Mode": "cookie"},
        json={
            "name": "Browser User",
            "email": "browser.user@mathmax.io",
            "password": "Password123!",
            "role": "student",
        },
    )
    assert reg.status_code == 201
    assert "access_token" not in reg.json()
    assert reg.json()["user"]["email"] == "browser.user@mathmax.io"
    assert client.cookies.get("mm_access_token")

    client.cookies.clear()
    login_res = client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://localhost:3000"},
        json={"email": "browser.user@mathmax.io", "password": "Password123!"},
    )
    assert login_res.status_code == 200
    assert "access_token" not in login_res.json()
    assert login_res.json()["user"]["role"] == "student"
    assert client.cookies.get("mm_access_token")


def test_cookie_role_isolation_and_protected_uploads_downloads(client: TestClient, monkeypatch, tmp_path):
    monkeypatch.setenv("ACADEMIC_UPLOAD_DIR", str(tmp_path))

    # Register teacher (cookies stored on client)
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Upload Teacher",
            "email": "upload.teacher@mathmax.io",
            "password": "Password123!",
            "role": "teacher",
        },
    )

    # Teacher cannot access student-only routes
    assert client.get("/api/v1/results").status_code == 403
    assert client.get("/api/v1/papers/deadlines").status_code == 403

    # Teacher creates subject, uploads QP, creates paper using cookie + CSRF
    sub = client.post(
        "/api/v1/subjects",
        json={"name": "Cookie Physics", "color": "#0ea5e9"},
        headers=_cookie_headers(client),
    ).json()["subject"]

    up_res = client.post(
        "/api/v1/upload",
        files={"file": ("qp.pdf", io.BytesIO(b"%PDF-1.4 cookie qp"), "application/pdf")},
        data={"type": "qp"},
        headers=_cookie_headers(client),
    )
    assert up_res.status_code == 201
    qp_path = up_res.json()["filePath"]

    paper_res = client.post(
        "/api/v1/papers",
        json={"subjectId": sub["id"], "title": "Cookie Exam", "deadline": None, "qpPath": qp_path},
        headers=_cookie_headers(client),
    )
    assert paper_res.status_code == 201

    # Teacher can download own QP via cookie
    assert client.get(f"/api/v1/upload/file?path={qp_path}").status_code == 200

    # Switch to student cookie session
    client.cookies.clear()
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Cookie Student",
            "email": "cookie.student@mathmax.io",
            "password": "Password123!",
            "role": "student",
        },
    )

    # Student cannot access teacher-only routes
    assert client.get("/api/v1/subjects").status_code == 403
    assert client.post(
        "/api/v1/subjects",
        json={"name": "Illegal", "color": "#000"},
        headers=_cookie_headers(client),
    ).status_code == 403

    # Un-enrolled student cannot download teacher's QP
    assert client.get(f"/api/v1/upload/file?path={qp_path}").status_code == 403


def test_production_hardening_secure_cookies_docs_disabled_and_cors(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    get_settings.cache_clear()
    try:
        from app.main import create_app
        prod_app = create_app()
        with (
            patch("app.main.connect_to_mongo"),
            patch("app.main.close_mongo_connection"),
            patch("app.main.ensure_indexes"),
            patch("app.main.get_database"),
        ):
            with TestClient(prod_app, raise_server_exceptions=False) as c:
                # Production disables OpenAPI/Swagger/ReDoc
                assert c.get("/docs").status_code == 404
                assert c.get("/redoc").status_code == 404
                assert c.get("/openapi.json").status_code == 404

                # CORS allows configured origin with credentials, rejects untrusted origin
                ok_cors = c.options(
                    "/api/v1/health",
                    headers={
                        "Origin": "http://localhost:3000",
                        "Access-Control-Request-Method": "GET",
                    },
                )
                assert ok_cors.headers.get("access-control-allow-origin") == "http://localhost:3000"
                assert ok_cors.headers.get("access-control-allow-credentials") == "true"

                bad_cors = c.options(
                    "/api/v1/health",
                    headers={
                        "Origin": "http://evil.attacker.example",
                        "Access-Control-Request-Method": "GET",
                    },
                )
                assert "access-control-allow-origin" not in bad_cors.headers

                # cookie_secure is True in production
                assert get_settings().cookie_secure is True
    finally:
        monkeypatch.setenv("ENVIRONMENT", "test")
        get_settings.cache_clear()
