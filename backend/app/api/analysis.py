from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Response

from app.core.auth import CurrentUser, get_optional_user, require_user
from app.core.logging import get_logger
from app.schemas.analysis import (
    AnalysisRequest,
    AnalysisResponse,
    AnalysisResult,
    AnalysisSummary,
    ShareResponse,
)
from app.services.analysis import default_title, run_analysis
from app.services.repository import Repository, get_repository, new_share_token

router = APIRouter(tags=["analysis"])
logger = get_logger("analysis")


def _repo_or_503(repo: Repository | None = Depends(get_repository)) -> Repository:
    if repo is None:
        raise HTTPException(status_code=503, detail="Saving is not configured on this server")
    return repo


@router.post("/analysis", response_model=AnalysisResponse)
def create_analysis(
    payload: AnalysisRequest,
    user: CurrentUser | None = Depends(get_optional_user),
    repo: Repository | None = Depends(get_repository),
) -> AnalysisResponse:
    """Run consumption, bill, solar and recommendation engines in one call."""
    result = run_analysis(payload)
    title = default_title(payload, result.consumption.location_city)
    response = AnalysisResponse(
        **result.model_dump(),
        title=title,
        created_at=datetime.now(UTC),
        request=payload,
    )

    if user and payload.save and repo is not None:
        rec = result.recommendation
        record = {
            "title": title,
            "profile": payload.profile.model_dump(mode="json"),
            "location_city": result.consumption.location_city,
            "province": result.consumption.location.province,
            "latitude": result.consumption.location.latitude,
            "longitude": result.consumption.location.longitude,
            "monthly_kwh": result.consumption.estimated_monthly_kwh,
            "monthly_bill_pkr": result.average_monthly_bill_pkr,
            "recommended_kw": rec.recommended_system_kw,
            "monthly_savings_pkr": rec.monthly_savings_pkr,
            "payback_years": rec.payback_years,
            "request": payload.model_dump(mode="json"),
            "result": result.model_dump(mode="json"),
        }
        try:
            response.id = repo.save_analysis(user, record)
            response.saved = True
        except Exception:
            logger.exception("Saving analysis failed for user %s", user.id)
            response.notes.append("Your results could not be saved this time. They are still shown below.")
    elif payload.save and user is None:
        response.notes.append("Sign in to save this analysis to your history.")
    return response


def _to_response(row: dict[str, Any]) -> AnalysisResponse:
    result = AnalysisResult.model_validate(row["result"])
    return AnalysisResponse(
        **result.model_dump(),
        id=row.get("id"),
        title=row["title"],
        saved=True,
        share_token=row.get("share_token"),
        created_at=row["created_at"],
        request=AnalysisRequest.model_validate(row["request"]),
    )


@router.get("/analyses", response_model=list[AnalysisSummary])
def list_analyses(
    user: CurrentUser = Depends(require_user), repo: Repository = Depends(_repo_or_503)
) -> list[AnalysisSummary]:
    return [
        AnalysisSummary(**{k: v for k, v in row.items() if k != "share_token"}, shared=bool(row.get("share_token")))
        for row in repo.list_analyses(user)
    ]


@router.get("/analyses/{analysis_id}", response_model=AnalysisResponse)
def get_analysis(
    analysis_id: str, user: CurrentUser = Depends(require_user), repo: Repository = Depends(_repo_or_503)
) -> AnalysisResponse:
    return _to_response(repo.get_analysis(user, analysis_id))


@router.delete("/analyses/{analysis_id}", status_code=204)
def delete_analysis(
    analysis_id: str, user: CurrentUser = Depends(require_user), repo: Repository = Depends(_repo_or_503)
) -> Response:
    repo.delete_analysis(user, analysis_id)
    return Response(status_code=204)


@router.post("/analyses/{analysis_id}/share", response_model=ShareResponse)
def share_analysis(
    analysis_id: str, user: CurrentUser = Depends(require_user), repo: Repository = Depends(_repo_or_503)
) -> ShareResponse:
    existing = repo.get_analysis(user, analysis_id).get("share_token")
    token = existing or new_share_token()
    if not existing:
        repo.set_share_token(user, analysis_id, token)
    return ShareResponse(share_token=token)


@router.delete("/analyses/{analysis_id}/share", status_code=204)
def unshare_analysis(
    analysis_id: str, user: CurrentUser = Depends(require_user), repo: Repository = Depends(_repo_or_503)
) -> Response:
    repo.set_share_token(user, analysis_id, None)
    return Response(status_code=204)


@router.get("/shared/{token}", response_model=AnalysisResponse)
def get_shared(token: str, repo: Repository = Depends(_repo_or_503)) -> AnalysisResponse:
    """Read-only view of an analysis its owner chose to share."""
    if len(token) < 16 or len(token) > 64:
        raise HTTPException(status_code=404, detail="Not found")
    response = _to_response(repo.get_shared(token))
    response.id = None  # don't reveal the owner's record id
    return response
