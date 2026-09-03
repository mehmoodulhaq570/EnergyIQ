from fastapi import APIRouter

from app.schemas.advisor import AdvisorChatRequest, AdvisorChatResponse
from app.services.advisor import answer_energy_question

router = APIRouter(prefix="/advisor", tags=["advisor"])


@router.post("/chat", response_model=AdvisorChatResponse)
def chat(payload: AdvisorChatRequest) -> AdvisorChatResponse:
    return answer_energy_question(payload)
