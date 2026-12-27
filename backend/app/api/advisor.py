import json
from collections.abc import Iterator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.core.auth import CurrentUser, get_optional_user, require_user
from app.core.logging import get_logger
from app.schemas.advisor import AdvisorChatRequest, AdvisorChatResponse, ChatTurn
from app.services.advisor import answer_energy_question, stream_energy_answer
from app.services.repository import Repository, get_repository

router = APIRouter(prefix="/advisor", tags=["advisor"])
logger = get_logger("advisor_api")


def _save(repo: Repository | None, user: CurrentUser | None, payload: AdvisorChatRequest, answer: str) -> str | None:
    if user is None or repo is None:
        return payload.session_id
    try:
        return repo.add_chat_messages(
            user,
            payload.analysis_id,
            payload.session_id,
            [{"role": "user", "content": payload.question}, {"role": "assistant", "content": answer}],
        )
    except Exception:
        logger.exception("Saving chat failed")
        return payload.session_id


@router.post("/chat", response_model=AdvisorChatResponse)
def chat(
    payload: AdvisorChatRequest,
    user: CurrentUser | None = Depends(get_optional_user),
    repo: Repository | None = Depends(get_repository),
) -> AdvisorChatResponse:
    response = answer_energy_question(payload)
    response.session_id = _save(repo, user, payload, response.answer)
    return response


@router.post("/chat/stream")
def chat_stream(
    payload: AdvisorChatRequest,
    user: CurrentUser | None = Depends(get_optional_user),
    repo: Repository | None = Depends(get_repository),
) -> StreamingResponse:
    """Server-sent events: `meta`, many `token`, then `done` with the checked answer."""

    def events() -> Iterator[str]:
        for event in stream_energy_answer(payload):
            if event["event"] == "done":
                event["session_id"] = _save(repo, user, payload, event["answer"])
            yield f"event: {event['event']}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/sessions/{session_id}", response_model=list[ChatTurn])
def get_session(
    session_id: str, user: CurrentUser = Depends(require_user), repo: Repository | None = Depends(get_repository)
) -> list[ChatTurn]:
    if repo is None:
        return []
    return [
        ChatTurn(role=m["role"], content=m["content"]) for m in repo.get_chat(user, session_id) if m["role"] != "system"
    ]
