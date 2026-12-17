
"""
db/supabase_client.py
----------------------
Central Supabase client.
Automatic JWT refresh and token synchronization.
"""

import time
import streamlit as st

from supabase import Client
from auth import get_client as _get_auth_client


def get_client() -> Client:
    """
    Return the shared authenticated client.
    Refresh access token before expiry.
    Synchronize latest token with PostgREST.
    """

    client = _get_auth_client()

    try:
        session = client.auth.get_session()

        if not session:
            raise RuntimeError(
                "No active Supabase session. Please login again."
            )

        expires_at = getattr(session, "expires_at", None)
        refresh_token = getattr(session, "refresh_token", None)

        # Refresh 2 minutes before expiry
        if expires_at and int(expires_at) <= int(time.time()) + 120:

            if not refresh_token:
                raise RuntimeError(
                    "Refresh token unavailable. Please login again."
                )

            response = client.auth.refresh_session(refresh_token)

            if not response.session:
                raise RuntimeError(
                    "Supabase token refresh failed."
                )

            session = response.session

            print("SUPABASE TOKEN REFRESHED SUCCESSFULLY")

        # Always synchronize the latest access token
        client.postgrest.auth(session.access_token)

        # Update Streamlit session state
        st.session_state["session"] = session

        return client

    except Exception as e:
        print("SUPABASE AUTH ERROR:", repr(e))
        raise
