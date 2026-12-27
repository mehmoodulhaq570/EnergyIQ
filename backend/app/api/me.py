from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.auth import CurrentUser, require_user

router = APIRouter(tags=["account"])


class Me(BaseModel):
    id: str
    email: str | None


@router.get("/me", response_model=Me)
def me(user: CurrentUser = Depends(require_user)) -> Me:
    return Me(id=user.id, email=user.email)
