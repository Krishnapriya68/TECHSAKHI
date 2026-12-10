"""Token auth and role checks. Tokens are bearer headers, not cookies."""

from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, jsonify, request

from .models import User, db


def fail(message, code):
    return jsonify(error=message), code


def make_token(user):
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": now + timedelta(days=7),
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm="HS256")


def load_user():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header[7:].strip()
    if not token:
        return None
    try:
        payload = jwt.decode(
            token,
            current_app.config["JWT_SECRET"],
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError, TypeError):
        return None
    return db.session.get(User, user_id)


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = load_user()
        if not user:
            return fail("Please sign in to continue.", 401)
        if user.role != "admin":
            return fail("This area is limited to the GDGC core team.", 403)
        g.user = user
        return fn(*args, **kwargs)

    return wrapper


def student_required(completed=True):
    def decorate(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = load_user()
            if not user:
                return fail("Please sign in to continue.", 401)
            if user.role != "student":
                return fail("This action is available on student accounts.", 403)
            if completed and not user.is_onboarded():
                return fail("Finish onboarding to use this part of TechSakhi.", 403)
            g.user = user
            return fn(*args, **kwargs)

        return wrapper

    return decorate


def signed_in(fn):
    """Either role. Used for shared reads such as the resource catalogue."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = load_user()
        if not user:
            return fail("Please sign in to continue.", 401)
        g.user = user
        return fn(*args, **kwargs)

    return wrapper
