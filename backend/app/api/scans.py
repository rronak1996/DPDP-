"""API routes for scan creation, status polling, results, and organisation profile updates."""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Dict, Any

from app.core.database import get_db
from app.core.logging import logger
from app.schemas.scan import (
    ScanCreateRequest,
    ScanCreateResponse,
    ScanStatusResponse,
    OrganisationProfileUpdateRequest,
)
from app.schemas.result import ScanResultResponse
from app.services.scan_service import ScanService
from app.compliance.controls import REGULATORY_CONTROLS, RegulatoryVersionService

router = APIRouter()


async def run_scan_pipeline_background(scan_id: str):
    """Background task running the complete scanner and compliance pipeline."""
    logger.info(f"Background scan pipeline triggered for scan_id: {scan_id}")
    await ScanService.execute_scan_pipeline(scan_id)


@router.post("", response_model=ScanCreateResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_scan(
    request: ScanCreateRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> ScanCreateResponse:
    """Submits a target URL to be analyzed by the DPDP self-check scanner."""
    scan = await ScanService.create_scan(
        db,
        url=request.url,
        organisation_profile=request.organisation_profile,
    )
    
    # Enqueue background pipeline execution
    background_tasks.add_task(run_scan_pipeline_background, scan.id)

    status_val = scan.status.value if hasattr(scan.status, "value") else str(scan.status)
    return ScanCreateResponse(scan_id=scan.id, status=status_val)


@router.get("/controls")
async def get_regulatory_controls():
    """Returns the master list of all 13 DPDP statutory controls with Act citations."""
    return [ctrl.model_dump() for ctrl in REGULATORY_CONTROLS]


@router.get("/{scan_id}/status", response_model=ScanStatusResponse)
async def get_scan_status(
    scan_id: str,
    db: AsyncSession = Depends(get_db),
) -> ScanStatusResponse:
    """Polls the status and progress of an ongoing scan."""
    status_resp = await ScanService.get_scan_status(db, scan_id)
    if not status_resp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scan with ID '{scan_id}' not found.",
        )
    return status_resp


@router.get("/{scan_id}/result", response_model=ScanResultResponse, include_in_schema=False)
@router.get("/{scan_id}", response_model=ScanResultResponse)
async def get_scan_result(
    scan_id: str,
    db: AsyncSession = Depends(get_db),
) -> ScanResultResponse:
    """Retrieves full scan result including scorecard, findings, scope, and evidence."""
    result_resp = await ScanService.get_scan_result(db, scan_id)
    if not result_resp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scan with ID '{scan_id}' not found.",
        )
    return result_resp


@router.post("/{scan_id}/profile", response_model=ScanResultResponse)
async def update_scan_profile(
    scan_id: str,
    request: OrganisationProfileUpdateRequest,
    db: AsyncSession = Depends(get_db),
) -> ScanResultResponse:
    """Updates organisation questionnaire responses and dynamically re-evaluates control applicability and score."""
    updated = await ScanService.update_organisation_profile(db, scan_id, request.profile)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unable to update profile for scan '{scan_id}'. Ensure scan is completed.",
        )
    return updated
