
"""
auth.py
--------
Central authentication layer.
Username -> Email mapping
Supabase Login / Logout
Session management
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone

import streamlit as st
from supabase import Client, create_client


DEFAULT_IDENTITY_DOMAIN = "emiza.local"


@dataclass
class AuthResult:
    ok: bool
    username: str | None = None
    session: object | None = None
    user: object | None = None
    error: str | None = None


def _get_secret(key: str) -> str | None:
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass

    return os.environ.get(key)


# =========================================================
# SHARED SUPABASE CLIENT
# =========================================================

def get_client() -> Client:

    if "_supabase_client" not in st.session_state:

        url = _get_secret("SUPABASE_URL")
        key = _get_secret("SUPABASE_ANON_KEY")

        if not url or not key:
            raise RuntimeError(
                "SUPABASE_URL / SUPABASE_ANON_KEY missing."
            )

        st.session_state["_supabase_client"] = create_client(
            url, key
        )

    return st.session_state["_supabase_client"]


# =========================================================
# USERNAME MAPPING
# =========================================================

def username_to_identity(username: str) -> str:

    username = (username or "").strip().lower()

    if not username:
        return ""

    if "@" in username:
        return username

    domain = (
        _get_secret("IDENTITY_DOMAIN")
        or DEFAULT_IDENTITY_DOMAIN
    )

    return f"{username}@{domain}"


def display_username(identity: str) -> str:

    if not identity:
        return ""

    domain = (
        _get_secret("IDENTITY_DOMAIN")
        or DEFAULT_IDENTITY_DOMAIN
    )

    if identity.endswith(f"@{domain}"):
        return identity.split("@", 1)[0]

    return identity


# =========================================================
# LOGIN
# =========================================================

def sign_in(username: str, password: str) -> AuthResult:

    generic = "Invalid username or password"

    if not username or not password:
        return AuthResult(ok=False, error=generic)

    identity = username_to_identity(username)

    try:
        client = get_client()

        res = client.auth.sign_in_with_password({
            "email": identity,
            "password": password
        })

        if not res.session or not res.user:
            return AuthResult(ok=False, error=generic)

        # Save the latest authenticated session
        session = res.session

        # Synchronize PostgREST with logged-in user's token
        client.postgrest.auth(session.access_token)

        user_name = display_username(
            getattr(res.user, "email", identity)
        )

        st.session_state["session"] = session
        st.session_state["authenticated"] = True
        st.session_state["username"] = user_name

        return AuthResult(
            ok=True,
            username=user_name,
            session=session,
            user=res.user,
        )

    except Exception as e:
        print("LOGIN ERROR:", repr(e))
        return AuthResult(ok=False, error=generic)


# =========================================================
# LOGOUT
# =========================================================

def sign_out() -> None:

    try:
        client = get_client()
        client.auth.sign_out()

    except Exception as e:
        print("LOGOUT ERROR:", repr(e))

    finally:
        st.session_state["authenticated"] = False
        st.session_state["username"] = ""
        st.session_state["session"] = None


# =========================================================
# SESSION RESTORE
# =========================================================

def restore_session() -> bool:

    try:
        client = get_client()
        session = client.auth.get_session()

        if not session or not session.user:
            return False

        # Restore latest token in PostgREST
        client.postgrest.auth(session.access_token)

        email = getattr(session.user, "email", "") or ""
        username = display_username(email)

        st.session_state["authenticated"] = True
        st.session_state["username"] = username or email
        st.session_state["session"] = session

        return True

    except Exception as e:
        print("SESSION RESTORE ERROR:", repr(e))
        return False


# =========================================================
# ACTIVITY TRACKING
# =========================================================

def update_activity(username: str) -> None:

    try:
        from db.supabase_client import get_client as db_get_client

        db_get_client().table("user_sessions").upsert({
            "username": username,
            "last_active": datetime.now(
                timezone.utc
            ).isoformat(),
        }).execute()

    except Exception as e:
        print("ACTIVITY UPDATE ERROR:", repr(e))


def is_session_expired(
    username: str,
    limit_seconds: int = 600
) -> bool:

    try:
        from db.supabase_client import get_client as db_get_client

        res = (
            db_get_client()
            .table("user_sessions")
            .select("last_active")
            .eq("username", username)
            .single()
            .execute()
        )

        if not res.data:
            return True

        last = datetime.fromisoformat(
            res.data["last_active"]
        )

        if last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)

        diff = (
            datetime.now(timezone.utc) - last
        ).total_seconds()

        return diff > limit_seconds

    except Exception as e:
        print("SESSION CHECK ERROR:", repr(e))
        return False
