from fastapi import APIRouter

from app.schemas.bill import BillEstimateRequest, BillEstimateResponse
from app.services.bill import estimate_bill

router = APIRouter(prefix="/bills", tags=["bills"])


@router.post("/estimate", response_model=BillEstimateResponse)
def estimate(payload: BillEstimateRequest) -> BillEstimateResponse:
    return estimate_bill(payload)
