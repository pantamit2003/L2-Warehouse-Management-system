
"""
db/supabase_client.py
----------------------
Central Supabase client.
Reuses authenticated client and refreshes expired JWT.
"""

import time
import streamlit as st

from supabase import Client
from auth import get_client as _get_auth_client


def get_client() -> Client:
    """
    Reuse the authenticated Supabase client.
    Refresh access token before expiry.
    """

    client = _get_auth_client()

    try:
        # Get the current session maintained by Supabase Auth
        session = client.auth.get_session()

        if session:
            # Keep Streamlit session state updated
            st.session_state["session"] = session

            expires_at = getattr(session, "expires_at", None)
            refresh_token = getattr(session, "refresh_token", None)

            # Refresh 60 seconds before token expiry
            if (
                expires_at
                and int(expires_at) <= int(time.time()) + 60
            ):
                if not refresh_token:
                    raise RuntimeError("Refresh token unavailable.")

                response = client.auth.refresh_session(refresh_token)

                if not response.session:
                    raise RuntimeError("Token refresh failed.")

                # Save the new session
                st.session_state["session"] = response.session

        return client

    except Exception as e:
        st.error(f"Supabase Authentication Error: {e}")
        raise
