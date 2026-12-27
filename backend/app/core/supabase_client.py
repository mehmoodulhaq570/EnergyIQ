"""Supabase clients for server-side code.

User data is written with the anon key plus the user's own JWT, so Row-Level
Security applies. The service-role client is only for admin scripts such as seeding.
"""

from __future__ import annotations

from functools import lru_cache

from app.core.config import get_settings
from supabase import Client, create_client


def is_supabase_configured() -> bool:
    settings = get_settings()
    return bool(settings.supabase_url and settings.supabase_anon_key)


@lru_cache
def get_supabase_client() -> Client:
    """Anon-key client (RLS applies). Used for public reads and health checks."""
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise RuntimeError("Supabase is not configured. Set SUPABASE_URL and SUPABASE_ANON_KEY in .env")
    return create_client(settings.supabase_url, settings.supabase_anon_key)


def get_user_client(access_token: str) -> Client:
    """A client that acts as the signed-in user."""
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise RuntimeError("Supabase is not configured")
    client = create_client(settings.supabase_url, settings.supabase_anon_key)
    client.postgrest.auth(access_token)
    return client


def get_service_client() -> Client:
    """Bypasses RLS. Admin scripts only; never use it for user requests."""
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise RuntimeError("Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in .env")
    return create_client(settings.supabase_url, settings.supabase_service_role_key)
