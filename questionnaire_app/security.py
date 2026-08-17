"""Session identity, role checks, and CSRF protection."""

from __future__ import annotations

import secrets
from functools import wraps
from typing import Callable, ParamSpec, TypeVar

from flask import Flask, abort, g, redirect, request, session, url_for

from questionnaire_app.persistence.database import open_database_session
from questionnaire_app.services.accounts import find_user_by_id


P = ParamSpec("P")
R = TypeVar("R")


def _csrf_token() -> str:
    token = session.get("_csrf_token")
    if not isinstance(token, str):
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def _validate_csrf_token() -> None:
    expected_token = session.get("_csrf_token")
    submitted_token = request.form.get("csrf_token", "")
    if not isinstance(expected_token, str) or not secrets.compare_digest(
        expected_token, submitted_token
    ):
        abort(400, "无效或缺失的 CSRF 令牌。请刷新页面后重试。")


def register_security(application: Flask) -> None:
    """Register request identity loading and CSRF validation hooks."""

    @application.context_processor
    def provide_security_context() -> dict[str, object]:
        return {"csrf_token": _csrf_token, "current_user": getattr(g, "current_user", None)}

    @application.before_request
    def load_identity_and_validate_mutation() -> None:
        g.current_user = None
        user_id = session.get("user_id")
        if isinstance(user_id, int):
            database_session = open_database_session()
            try:
                user = find_user_by_id(database_session, user_id)
            finally:
                database_session.close()
            if user is None:
                session.clear()
            else:
                g.current_user = user

        if request.method not in {"GET", "HEAD", "OPTIONS", "TRACE"}:
            _validate_csrf_token()


def login_required(view: Callable[P, R]) -> Callable[P, R]:
    """Require a valid authenticated session."""

    @wraps(view)
    def wrapped(*args: P.args, **kwargs: P.kwargs):
        if getattr(g, "current_user", None) is None:
            return redirect(url_for("sign_in"))
        return view(*args, **kwargs)

    return wrapped


def role_required(role: str) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Require an authenticated account with exactly the specified role."""

    def decorator(view: Callable[P, R]) -> Callable[P, R]:
        @wraps(view)
        def wrapped(*args: P.args, **kwargs: P.kwargs):
            user = getattr(g, "current_user", None)
            if user is None:
                return redirect(url_for("sign_in"))
            if user.role != role:
                abort(403, "您没有访问此功能的权限。")
            return view(*args, **kwargs)

        return wrapped

    return decorator
