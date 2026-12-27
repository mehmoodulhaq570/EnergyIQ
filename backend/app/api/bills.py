from fastapi import APIRouter

from app.schemas.bill import (
    BillEstimateRequest,
    BillEstimateResponse,
    BillFromAmountRequest,
    BillFromAmountResponse,
)
from app.services.bill import estimate_bill, estimate_kwh_from_bill

router = APIRouter(prefix="/bills", tags=["bills"])


@router.post("/estimate", response_model=BillEstimateResponse)
def estimate(payload: BillEstimateRequest) -> BillEstimateResponse:
    return estimate_bill(payload)


@router.post("/reverse", response_model=BillFromAmountResponse)
def reverse(payload: BillFromAmountRequest) -> BillFromAmountResponse:
    """Estimate monthly kWh from a bill amount."""
    return estimate_kwh_from_bill(payload)
