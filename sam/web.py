"""요청 공통 처리: CSRF 보호, 로그인 확인, 템플릿 전역 값."""
from __future__ import annotations

import hmac
import secrets
from functools import wraps
from typing import Optional

from flask import abort, current_app, redirect, request, session, url_for


def csrf_token() -> str:
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


def protect_csrf():
    if request.method != "POST":
        return None
    sent = request.form.get("_csrf", "")
    expected = session.get("_csrf", "")
    if not sent or not expected or not hmac.compare_digest(sent, expected):
        abort(400, "CSRF token mismatch")
    return None


def current_user() -> Optional[str]:
    return session.get("username")


def is_admin() -> bool:
    user = current_user()
    return bool(user) and user in current_app.config["ADMIN_IDS"]


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user():
            return redirect(url_for("auth.signin", next=request.script_root + request.path))
        return view(*args, **kwargs)
    return wrapper


def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user():
            return redirect(url_for("auth.signin", next=request.script_root + request.path))
        if not is_admin():
            abort(403)
        return view(*args, **kwargs)
    return wrapper


def inject_globals():
    return {"current_user": current_user(), "is_admin": is_admin()}
