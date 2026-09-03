"""Supabase client singleton for EnergyIQ AI backend.

Uses the service-role key for full database access from server-side code.
The anon key client is available for operations that should respect RLS policies.
"""

from __future__ import annotations

from functools import lru_cache

from supabase import Client, create_client

from app.core.config import get_settings


@lru_cache
def get_supabase_client() -> Client:
    """Return a Supabase client authenticated with the service-role key.

    This client bypasses Row-Level Security and is intended for
    server-side operations only.  Never expose it to the frontend.
    """
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise RuntimeError(
            "Supabase is not configured. "
            "Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in .env"
        )
    return create_client(settings.supabase_url, settings.supabase_service_role_key)


@lru_cache
def get_supabase_anon_client() -> Client:
    """Return a Supabase client authenticated with the anon key.

    Useful when you want RLS policies to apply (e.g. user-scoped queries
    that mirror what the frontend would see).
    """
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise RuntimeError(
            "Supabase is not configured. "
            "Set SUPABASE_URL and SUPABASE_ANON_KEY in .env"
        )
    return create_client(settings.supabase_url, settings.supabase_anon_key)


def is_supabase_configured() -> bool:
    """Check whether Supabase credentials are available."""
    settings = get_settings()
    return bool(settings.supabase_url and settings.supabase_service_role_key)
