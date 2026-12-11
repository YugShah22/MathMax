"""
Authentication routes — registration, login, logout, and current-user introspection.

Session model (Phase 3.3):
  - Browser clients receive an HttpOnly JWT cookie (`mm_access_token`) plus a
    same-origin readable CSRF cookie (`mm_csrf_token`) on login/register.
  - `POST /api/v1/auth/logout` clears both cookies. Because JWTs are stateless,
    clearing cookies removes the browser session but does not server-side revoke
    an already-issued raw token prior to its `exp` timestamp.
"""
from __future__ import annotations

import logging
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse

from app.api.dependencies.auth import get_current_user, get_user_repo
from app.core.config import get_settings
from app.models.user import User
from app.repositories.protocols import UserRepositoryProtocol
from app.schemas.user import (
    LoginRequest,
    MeResponse,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import AuthError, AuthService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _user_to_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        status=user.status,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def _set_auth_cookies(response: Response, token: str) -> None:
    settings = get_settings()
    max_age = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    cookie_kwargs: dict = {
        "max_age": max_age,
        "path": "/",
        "secure": settings.cookie_secure,
        "samesite": settings.COOKIE_SAMESITE,
    }
    if settings.COOKIE_DOMAIN:
        cookie_kwargs["domain"] = settings.COOKIE_DOMAIN

    response.set_cookie(
        key=settings.AUTH_COOKIE_NAME,
        value=token,
        httponly=True,
        **cookie_kwargs,
    )
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=secrets.token_urlsafe(32),
        httponly=False,
        **cookie_kwargs,
    )


def _clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    delete_kwargs: dict = {
        "path": "/",
        "secure": settings.cookie_secure,
        "samesite": settings.COOKIE_SAMESITE,
    }
    if settings.COOKIE_DOMAIN:
        delete_kwargs["domain"] = settings.COOKIE_DOMAIN

    response.delete_cookie(key=settings.AUTH_COOKIE_NAME, **delete_kwargs)
    response.delete_cookie(key=settings.CSRF_COOKIE_NAME, **delete_kwargs)


def _is_browser_cookie_request(request: Request) -> bool:
    return (
        request.headers.get("x-auth-mode", "").lower() == "cookie"
        or "origin" in request.headers
    )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    description=(
        "Creates a new teacher, student, or admin account, sets HttpOnly "
        "authentication cookies, and returns the user payload."
    ),
)
def register(
    body: RegisterRequest,
    request: Request,
    response: Response,
    repo: UserRepositoryProtocol = Depends(get_user_repo),
) -> TokenResponse | JSONResponse:
    service = AuthService(repo)
    try:
        user, token = service.register(body)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    user_resp = _user_to_response(user)
    if _is_browser_cookie_request(request):
        json_res = JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content={"user": user_resp.model_dump(mode="json")},
        )
        _set_auth_cookies(json_res, token)
        return json_res

    _set_auth_cookies(response, token)
    return TokenResponse(access_token=token, user=user_resp)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate and establish an HttpOnly session cookie",
    description=(
        "Validates email and password, sets HttpOnly authentication cookies, "
        "and returns the authenticated user."
    ),
)
def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    repo: UserRepositoryProtocol = Depends(get_user_repo),
) -> TokenResponse | JSONResponse:
    service = AuthService(repo)
    try:
        user, token = service.login(body)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    user_resp = _user_to_response(user)
    if _is_browser_cookie_request(request):
        json_res = JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"user": user_resp.model_dump(mode="json")},
        )
        _set_auth_cookies(json_res, token)
        return json_res

    _set_auth_cookies(response, token)
    return TokenResponse(access_token=token, user=user_resp)


@router.post(
    "/logout",
    summary="Clear authentication session cookies",
    description=(
        "Clears the HttpOnly JWT cookie and CSRF cookie. Note: JWTs are stateless; "
        "clearing the browser cookie ends the browser session without server-side revocation."
    ),
)
def logout(response: Response) -> dict:
    _clear_auth_cookies(response)
    return {"ok": True, "detail": "Logged out."}


@router.get(
    "/me",
    response_model=MeResponse,
    summary="Get the currently authenticated user",
    description="Returns profile information for the user identified by the Bearer token or HttpOnly cookie.",
)
def me(current_user: User = Depends(get_current_user)) -> MeResponse:
    return MeResponse(user=_user_to_response(current_user))
