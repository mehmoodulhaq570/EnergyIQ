"""Storage for saved analyses and chats.

SupabaseRepository acts as the signed-in user (RLS applies). InMemoryRepository has
the same behaviour and is used by the tests and by local runs without Supabase.
"""

from __future__ import annotations

import secrets
import uuid
from datetime import UTC, datetime
from typing import Any, Protocol

from fastapi import HTTPException

from app.core.auth import CurrentUser
from app.core.supabase_client import get_supabase_client, get_user_client, is_supabase_configured


class Repository(Protocol):
    def save_analysis(self, user: CurrentUser, record: dict[str, Any]) -> str: ...
    def list_analyses(self, user: CurrentUser) -> list[dict[str, Any]]: ...
    def get_analysis(self, user: CurrentUser, analysis_id: str) -> dict[str, Any]: ...
    def delete_analysis(self, user: CurrentUser, analysis_id: str) -> None: ...
    def set_share_token(self, user: CurrentUser, analysis_id: str, token: str | None) -> None: ...
    def get_shared(self, token: str) -> dict[str, Any]: ...
    def add_chat_messages(
        self, user: CurrentUser, analysis_id: str | None, session_id: str | None, messages: list[dict[str, str]]
    ) -> str: ...
    def get_chat(self, user: CurrentUser, session_id: str) -> list[dict[str, Any]]: ...


def _not_found() -> HTTPException:
    return HTTPException(status_code=404, detail="Not found")


def new_share_token() -> str:
    return secrets.token_urlsafe(18)


SUMMARY_COLUMNS = (
    "id,title,location_city,property_type,monthly_kwh,monthly_bill_pkr,recommended_kw,"
    "monthly_savings_pkr,payback_years,share_token,created_at"
)


class SupabaseRepository:
    def _client(self, user: CurrentUser):
        return get_user_client(user.token)

    def save_analysis(self, user: CurrentUser, record: dict[str, Any]) -> str:
        sb = self._client(user)
        profile = record["profile"]
        profile_row = (
            sb.table("energy_profiles")
            .insert(
                {
                    "user_id": user.id,
                    "location_city": record["location_city"],
                    "province": record["province"],
                    "latitude": record["latitude"],
                    "longitude": record["longitude"],
                    "property_type": profile["property_type"],
                    "input_mode": profile["input_mode"],
                    "monthly_bill_pkr": profile.get("monthly_bill_pkr"),
                    "monthly_kwh": profile.get("monthly_kwh"),
                    "input": profile,
                }
            )
            .execute()
        )
        profile_id = profile_row.data[0]["id"]

        appliances = [
            {
                "energy_profile_id": profile_id,
                "appliance_key": a["appliance_key"],
                "quantity": a["quantity"],
                "hours_per_day": a["hours_per_day"],
                "power_w": a.get("power_w"),
            }
            for a in profile.get("appliances", [])
            if a["quantity"] > 0
        ]
        if appliances:
            sb.table("energy_profile_appliances").insert(appliances).execute()

        analysis = (
            sb.table("analyses")
            .insert(
                {
                    "user_id": user.id,
                    "energy_profile_id": profile_id,
                    "title": record["title"],
                    "location_city": record["location_city"],
                    "property_type": profile["property_type"],
                    "monthly_kwh": record["monthly_kwh"],
                    "monthly_bill_pkr": record["monthly_bill_pkr"],
                    "recommended_kw": record["recommended_kw"],
                    "monthly_savings_pkr": record["monthly_savings_pkr"],
                    "payback_years": record["payback_years"],
                    "request": record["request"],
                    "result": record["result"],
                }
            )
            .execute()
        )
        return analysis.data[0]["id"]

    def list_analyses(self, user: CurrentUser) -> list[dict[str, Any]]:
        rows = (
            self._client(user)
            .table("analyses")
            .select(SUMMARY_COLUMNS)
            .eq("user_id", user.id)
            .order("created_at", desc=True)
            .limit(100)
            .execute()
        )
        return rows.data or []

    def get_analysis(self, user: CurrentUser, analysis_id: str) -> dict[str, Any]:
        rows = self._client(user).table("analyses").select("*").eq("id", analysis_id).limit(1).execute()
        if not rows.data:
            raise _not_found()
        return rows.data[0]

    def delete_analysis(self, user: CurrentUser, analysis_id: str) -> None:
        rows = self._client(user).table("analyses").delete().eq("id", analysis_id).execute()
        if not rows.data:
            raise _not_found()

    def set_share_token(self, user: CurrentUser, analysis_id: str, token: str | None) -> None:
        rows = self._client(user).table("analyses").update({"share_token": token}).eq("id", analysis_id).execute()
        if not rows.data:
            raise _not_found()

    def get_shared(self, token: str) -> dict[str, Any]:
        rows = get_supabase_client().rpc("get_shared_analysis", {"token": token}).execute()
        data = rows.data
        if isinstance(data, list):
            data = data[0] if data else None
        if not data:
            raise _not_found()
        return data

    def add_chat_messages(
        self, user: CurrentUser, analysis_id: str | None, session_id: str | None, messages: list[dict[str, str]]
    ) -> str:
        sb = self._client(user)
        if not session_id:
            created = (
                sb.table("chat_sessions")
                .insert({"user_id": user.id, "analysis_id": analysis_id, "title": messages[0]["content"][:80]})
                .execute()
            )
            session_id = created.data[0]["id"]
        sb.table("chat_messages").insert(
            [{"chat_session_id": session_id, "role": m["role"], "content": m["content"]} for m in messages]
        ).execute()
        return session_id

    def get_chat(self, user: CurrentUser, session_id: str) -> list[dict[str, Any]]:
        rows = (
            self._client(user)
            .table("chat_messages")
            .select("role,content,created_at")
            .eq("chat_session_id", session_id)
            .order("created_at")
            .execute()
        )
        return rows.data or []


class InMemoryRepository:
    def __init__(self) -> None:
        self.analyses: dict[str, dict[str, Any]] = {}
        self.chats: dict[str, dict[str, Any]] = {}

    def _owned(self, user: CurrentUser, analysis_id: str) -> dict[str, Any]:
        row = self.analyses.get(analysis_id)
        if row is None or row["user_id"] != user.id:
            raise _not_found()
        return row

    def save_analysis(self, user: CurrentUser, record: dict[str, Any]) -> str:
        analysis_id = str(uuid.uuid4())
        self.analyses[analysis_id] = {
            **{
                k: record[k]
                for k in (
                    "title",
                    "location_city",
                    "monthly_kwh",
                    "monthly_bill_pkr",
                    "recommended_kw",
                    "monthly_savings_pkr",
                    "payback_years",
                    "request",
                    "result",
                )
            },
            "property_type": record["profile"]["property_type"],
            "id": analysis_id,
            "user_id": user.id,
            "share_token": None,
            "created_at": datetime.now(UTC).isoformat(),
        }
        return analysis_id

    def list_analyses(self, user: CurrentUser) -> list[dict[str, Any]]:
        rows = [r for r in self.analyses.values() if r["user_id"] == user.id]
        return sorted(rows, key=lambda r: r["created_at"], reverse=True)

    def get_analysis(self, user: CurrentUser, analysis_id: str) -> dict[str, Any]:
        return self._owned(user, analysis_id)

    def delete_analysis(self, user: CurrentUser, analysis_id: str) -> None:
        self._owned(user, analysis_id)
        del self.analyses[analysis_id]

    def set_share_token(self, user: CurrentUser, analysis_id: str, token: str | None) -> None:
        self._owned(user, analysis_id)["share_token"] = token

    def get_shared(self, token: str) -> dict[str, Any]:
        for row in self.analyses.values():
            if row["share_token"] and secrets.compare_digest(row["share_token"], token):
                return row
        raise _not_found()

    def add_chat_messages(
        self, user: CurrentUser, analysis_id: str | None, session_id: str | None, messages: list[dict[str, str]]
    ) -> str:
        if session_id is None:
            session_id = str(uuid.uuid4())
            self.chats[session_id] = {"user_id": user.id, "analysis_id": analysis_id, "messages": []}
        chat = self.chats.get(session_id)
        if chat is None or chat["user_id"] != user.id:
            raise _not_found()
        now = datetime.now(UTC).isoformat()
        chat["messages"] += [{**m, "created_at": now} for m in messages]
        return session_id

    def get_chat(self, user: CurrentUser, session_id: str) -> list[dict[str, Any]]:
        chat = self.chats.get(session_id)
        if chat is None or chat["user_id"] != user.id:
            raise _not_found()
        return chat["messages"]


_memory = InMemoryRepository()


def get_repository() -> Repository | None:
    """Supabase when configured; the in-memory store only in development."""
    from app.core.config import get_settings

    if is_supabase_configured():
        return SupabaseRepository()
    if get_settings().environment == "development":
        return _memory
    return None
