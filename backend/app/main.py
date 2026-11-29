"""
RUKO Backend — FastAPI application factory and entry point.

This file should remain small. Responsibilities are delegated to:
  - app.core.lifecycle    — startup/shutdown management
  - app.core.middleware   — request correlation and logging
  - app.api.router        — route registration
  - app.core.exceptions   — exception types
  - app.core.config       — configuration

Same-origin deployment: The FastAPI application serves both the
compiled React frontend (static files) and the API endpoints.
Direct SPA navigation (e.g. /system) is supported via a catch-all
that returns index.html for non-API, non-asset routes.
"""

from __future__ import annotations

import mimetypes
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from app import VERSION
from app.api.router import api_router
from app.communication.websocket_routes import ws_router
from app.core.config import settings
from app.core.exceptions import ErrorCode, RukoError
from app.core.lifecycle import lifespan
from app.core.logging import get_logger
from app.core.middleware import RequestCorrelationMiddleware
from app.guardian.websocket_routes import guardian_ws_router
from app.schemas.common import ErrorDetail, ErrorResponse
from app.voice.websocket_routes import voice_ws_router

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Static frontend path — compiled React dist from Docker multi-stage build
# or local development override.
# ---------------------------------------------------------------------------
_FRONTEND_DIST = Path(__file__).parent.parent / "static" / "dist"


def _get_request_id(request: Request) -> str | None:
    """Extract request ID from state if middleware has set it."""
    return getattr(request.state, "request_id", None)


def create_app() -> FastAPI:
    """
    Construct and configure the FastAPI application.

    Returns the configured FastAPI instance. Called once at import time.
    """
    docs_url = "/docs" if settings.ruko_enable_api_docs else None
    openapi_url = "/openapi.json" if settings.ruko_enable_api_docs else None

    app = FastAPI(
        title="RUKO API",
        description=(
            "Real-time Voice Defence for Bharat — Backend API.\n\n"
            "Module 00: Foundation. Voice, detection and intervention "
            "capabilities are not yet implemented."
        ),
        version=VERSION,
        docs_url=docs_url,
        openapi_url=openapi_url,
        lifespan=lifespan,
    )

    # --- Middleware (order matters: outermost middleware runs first) ----
    app.add_middleware(RequestCorrelationMiddleware)

    if not settings.is_production:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
            allow_headers=["Content-Type", "X-Request-ID", "X-CSRF-Token"],
        )

    # --- API routes & WebSocket signaling --------------------------
    app.include_router(api_router)
    app.include_router(ws_router)
    app.include_router(voice_ws_router)
    app.include_router(guardian_ws_router)

    # --- Exception handlers ----------------------------------------
    @app.exception_handler(RukoError)
    async def handle_ruko_error(request: Request, exc: RukoError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            headers=exc.headers,
            content=ErrorResponse(
                error=ErrorDetail(
                    code=exc.code,
                    message=exc.message,
                    details=exc.details,
                    request_id=_get_request_id(request),
                )
            ).model_dump(mode="json"),
        )

    @app.exception_handler(404)
    async def handle_404(request: Request, exc: HTTPException) -> Response:
        """Return JSON 404 for API routes; plain 404 for missing static assets."""
        if request.url.path.startswith("/api"):
            return JSONResponse(
                status_code=404,
                content=ErrorResponse(
                    error=ErrorDetail(
                        code=ErrorCode.NOT_FOUND,
                        message="The requested API endpoint was not found.",
                        request_id=_get_request_id(request),
                    )
                ).model_dump(mode="json"),
            )
        return PlainTextResponse(str(exc.detail), status_code=404)

    @app.exception_handler(HTTPException)
    async def handle_http_exception(request: Request, exc: HTTPException) -> Response:
        """Handle non-404 HTTP exceptions."""
        if request.url.path.startswith("/api"):
            code = ErrorCode.BAD_REQUEST
            if exc.status_code == 401:
                code = ErrorCode.UNAUTHORIZED
            elif exc.status_code == 403:
                code = ErrorCode.FORBIDDEN
            return JSONResponse(
                status_code=exc.status_code,
                content=ErrorResponse(
                    error=ErrorDetail(
                        code=code,
                        message=str(exc.detail),
                        request_id=_get_request_id(request),
                    )
                ).model_dump(mode="json"),
            )
        return PlainTextResponse(str(exc.detail), status_code=exc.status_code)

    @app.exception_handler(ValidationError)
    async def handle_validation_error(request: Request, exc: ValidationError) -> JSONResponse:
        details = [str(e["msg"]) for e in exc.errors()]
        return JSONResponse(
            status_code=422,
            content=ErrorResponse(
                error=ErrorDetail(
                    code=ErrorCode.VALIDATION_ERROR,
                    message="The submitted request is invalid.",
                    details=details,
                    request_id=_get_request_id(request),
                )
            ).model_dump(mode="json"),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "unhandled_exception",
            extra={
                "request_id": _get_request_id(request),
                "path": request.url.path,
                "exc_type": type(exc).__name__,
            },
            exc_info=exc,
        )
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                error=ErrorDetail(
                    code=ErrorCode.INTERNAL_ERROR,
                    message="An unexpected error occurred.",
                    request_id=_get_request_id(request),
                )
            ).model_dump(mode="json"),
        )

    # --- Static frontend serving -----------------------------------
    if _FRONTEND_DIST.exists():
        _mount_static_frontend(app)
    else:
        # Development mode: no compiled frontend available.
        @app.get("/", include_in_schema=False)
        async def dev_root() -> JSONResponse:
            return JSONResponse(
                {
                    "message": "RUKO API is running.",
                    "note": "Frontend not built. Run the React dev server separately.",
                    "api_docs": "/docs" if settings.ruko_enable_api_docs else "disabled",
                    "version": VERSION,
                }
            )

    return app


_STATIC_ASSET_EXTENSIONS = {
    ".js",
    ".mjs",
    ".css",
    ".map",
    ".svg",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".ico",
    ".woff",
    ".woff2",
    ".json",
    ".txt",
    ".mp3",
    ".wav",
}

_EXPLICIT_MIME_TYPES = {
    ".js": "application/javascript",
    ".mjs": "application/javascript",
    ".css": "text/css",
    ".svg": "image/svg+xml",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".json": "application/json",
}


def _mount_static_frontend(app: FastAPI) -> None:
    """
    Mount the compiled React frontend for same-origin serving.

    - Known static assets (JS, CSS, images) are served directly.
    - SPA routes (e.g. /system) return index.html for client-side routing.
    - Unknown /api/* routes return JSON 404, never the HTML document.
    - Path traversal is prevented by StaticFiles.
    """
    index_html = _FRONTEND_DIST / "index.html"
    assets_dir = _FRONTEND_DIST / "assets"

    # Mount the assets subdirectory at /assets.
    if assets_dir.exists():
        app.mount(
            "/assets",
            StaticFiles(directory=str(assets_dir)),
            name="assets",
        )

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa_fallback(full_path: str, request: Request) -> FileResponse:
        """
        SPA catch-all: return index.html for frontend routes.

        Security:
          - /api/* paths are never served index.html; they raise 404 JSON.
          - Only index.html or verified dist files are returned.
        """
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(
                status_code=404,
                detail="The requested API endpoint was not found.",
            )

        # Attempt to serve a real static file from dist root first.
        candidate = _FRONTEND_DIST / full_path
        if candidate.exists() and candidate.is_file():
            # Prevent path traversal: ensure file is inside dist.
            try:
                candidate.resolve().relative_to(_FRONTEND_DIST.resolve())
            except ValueError as exc:
                raise HTTPException(status_code=404, detail="Not found.") from exc
            suffix = candidate.suffix.lower()
            mime = _EXPLICIT_MIME_TYPES.get(suffix) or mimetypes.guess_type(str(candidate))[0]
            return FileResponse(str(candidate), media_type=mime or "application/octet-stream")

        # Missing static assets should return 404, not index.html.
        if (
            full_path.startswith("assets/")
            or Path(full_path).suffix.lower() in _STATIC_ASSET_EXTENSIONS
        ):
            raise HTTPException(status_code=404, detail="Static asset not found.")

        # Fall back to SPA index for client-side routing.
        return FileResponse(str(index_html), media_type="text/html")


# Application instance — referenced by Uvicorn.
app = create_app()
