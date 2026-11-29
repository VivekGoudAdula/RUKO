"""RUKO API — Authentication routes (/api/auth/*)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.exceptions import ErrorCode
from app.core.features import is_phase3_enabled, require_phase3_feature
from app.database.session import get_db
from app.domains.authentication.schemas import (
    CsrfResponse,
    LoginRequest,
    LogoutResponse,
)
from app.domains.authentication.service import (
    issue_fresh_csrf_token,
    login_user,
    logout_all_sessions,
    logout_session,
)
from app.domains.identity.schemas import RegisterRequest, UserPublicResponse
from app.domains.identity.service import register_user, to_public_user
from app.security.authorization import (
    AuthenticatedContext,
    get_current_auth,
    require_csrf,
)
from app.security.cookies import clear_session_cookie, set_session_cookie
from app.security.csrf import validate_request_origin
from app.security.rate_limiting import get_client_key, rate_limiter

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _request_id(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)


@router.post("/register", response_model=UserPublicResponse, status_code=201)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> UserPublicResponse:
    """Register a new elder or guardian account."""
    validate_request_origin(request)
    if getattr(payload.role, "value", payload.role) == "guardian" and not is_phase3_enabled():
        require_phase3_feature("guardian_experience")
    rate_limiter.check_and_record(
        f"register:{get_client_key(request)}",
        limit=20,
        window_seconds=300,
    )
    user = register_user(db, payload, request_id=_request_id(request))
    response.headers["Cache-Control"] = "no-store"
    return to_public_user(user)


@router.post("/login", response_model=UserPublicResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> UserPublicResponse:
    """Authenticate credentials and issue an HttpOnly session cookie."""
    validate_request_origin(request)
    client_ip = get_client_key(request)
    rate_limiter.check_and_record(
        f"login:ip:{client_ip}",
        limit=30,
        window_seconds=300,
        error_code=ErrorCode.RATE_LIMITED,
    )
    rate_limiter.check_and_record(
        f"login:user:{client_ip}:{payload.username}",
        limit=10,
        window_seconds=300,
        error_code=ErrorCode.RATE_LIMITED,
    )
    user, raw_session_token, _raw_csrf = login_user(
        db,
        username=payload.username,
        password=payload.password,
        request_id=_request_id(request),
    )
    set_session_cookie(response, raw_session_token)
    response.headers["Cache-Control"] = "no-store"
    return to_public_user(user)


@router.get("/me", response_model=UserPublicResponse)
def get_me(
    response: Response,
    auth: AuthenticatedContext = Depends(get_current_auth),
) -> UserPublicResponse:
    """Return the currently authenticated user profile."""
    response.headers["Cache-Control"] = "no-store"
    return to_public_user(auth.user)


@router.get("/csrf", response_model=CsrfResponse)
def get_csrf_token(
    response: Response,
    auth: AuthenticatedContext = Depends(get_current_auth),
    db: Session = Depends(get_db),
) -> CsrfResponse:
    """Issue a fresh session-bound CSRF token for in-memory frontend use."""
    token = issue_fresh_csrf_token(db, auth.session)
    response.headers["Cache-Control"] = "no-store"
    return CsrfResponse(csrf_token=token)


@router.post("/logout", response_model=LogoutResponse)
def logout(
    request: Request,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> LogoutResponse:
    """Revoke the current authentication session and clear cookie."""
    logout_session(db, auth.session, request_id=_request_id(request))
    clear_session_cookie(response)
    response.headers["Cache-Control"] = "no-store"
    return LogoutResponse(logged_out=True)


@router.post("/logout-all", response_model=LogoutResponse)
def logout_all(
    request: Request,
    response: Response,
    auth: AuthenticatedContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> LogoutResponse:
    """Revoke all active authentication sessions for the current user."""
    logout_all_sessions(db, auth.user.id, request_id=_request_id(request))
    clear_session_cookie(response)
    response.headers["Cache-Control"] = "no-store"
    return LogoutResponse(logged_out=True)
