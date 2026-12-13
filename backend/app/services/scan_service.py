"""Scan Service orchestrating the scan lifecycle, Playwright scanner, subdomain discovery, and DPDP compliance evaluation."""
import uuid
from typing import Optional, List, Dict, Any
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import AsyncSessionLocal
from app.core.logging import logger
from app.core.config import settings
from app.models.scan import Scan, ScanStatus
from app.models.field import Field, PiiCategory
from app.models.evidence import Evidence
from app.models.finding import Finding
from app.schemas.scan import ScanStatusResponse
from app.schemas.field import FieldResponse
from app.schemas.evidence import EvidenceResponse
from app.schemas.finding import FindingResponse
from app.schemas.result import ScanResultResponse, CategoryScoreDetail, ScanErrorDetail

from app.scanner.playwright_scanner import PlaywrightScanner
from app.scanner.url_validator import URLSecurityValidator
from app.scanner.subdomain_discoverer import SubdomainPolicyDiscoverer, PolicyCandidate, DiscoveryScope
from app.scanner.exceptions import ScannerException, InvalidUrlError, WebsiteUnavailableError
from app.evidence.extractor import extract_evidence
from app.pii.classifier import classify_fields
from app.compliance.controls import REGULATORY_CONTROLS
from app.compliance.applicability import OrganisationProfile, ApplicabilityEngine
from app.compliance.registry import ComplianceRegistry
from app.findings.generator import generate_findings
from app.scoring.calculator import ScoringCalculator


class ScanService:
    """Orchestrates scan persistence, subdomain discovery, and 13-category DPDP evaluation."""

    @staticmethod
    async def create_scan(
        db: AsyncSession,
        url: str,
        organisation_profile: Optional[Dict[str, Any]] = None,
    ) -> Scan:
        """Initializes and persists a new scan job in QUEUED status."""
        scan_id = f"scan_{uuid.uuid4().hex[:12]}"
        default_profile = (
            OrganisationProfile().model_dump()
            if not organisation_profile
            else OrganisationProfile(**organisation_profile).model_dump()
        )
        scan = Scan(
            id=scan_id,
            url=url,
            status=ScanStatus.QUEUED,
            current_step="Queued for analysis",
            step_index=0,
            progress=0,
            organisation_profile=default_profile,
        )
        db.add(scan)
        await db.flush()
        logger.info(f"[SCAN] created scan_id={scan_id} url={url}")
        return scan

    @staticmethod
    async def get_scan(db: AsyncSession, scan_id: str) -> Optional[Scan]:
        """Retrieves scan record with all associated relationships loaded."""
        stmt = (
            select(Scan)
            .where(Scan.id == scan_id)
            .options(
                selectinload(Scan.fields),
                selectinload(Scan.evidence),
                selectinload(Scan.findings),
            )
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_scan_status(db: AsyncSession, scan_id: str) -> Optional[ScanStatusResponse]:
        """Retrieves lightweight progress status of a scan."""
        stmt = select(Scan).where(Scan.id == scan_id)
        result = await db.execute(stmt)
        scan = result.scalar_one_or_none()
        if not scan:
            return None

        return ScanStatusResponse(
            scan_id=scan.id,
            status=scan.status.value if hasattr(scan.status, "value") else str(scan.status),
            current_step=scan.current_step or "",
            step_index=getattr(scan, "step_index", 0) or 0,
            progress=scan.progress,
            url=scan.url,
            error=scan.error_message,
            error_code=getattr(scan, "error_code", None),
        )

    @staticmethod
    async def get_scan_result(db: AsyncSession, scan_id: str) -> Optional[ScanResultResponse]:
        """Constructs the comprehensive result scorecard response."""
        scan = await ScanService.get_scan(db, scan_id)
        if not scan:
            return None

        status_str = scan.status.value if hasattr(scan.status, "value") else str(scan.status)

        if scan.status == ScanStatus.FAILED:
            return ScanResultResponse(
                scan_id=scan.id,
                url=scan.url,
                status=status_str,
                error=ScanErrorDetail(
                    code=getattr(scan, "error_code", None) or "SCAN_FAILED",
                    message=scan.error_message or "The website could not be analyzed.",
                ),
            )

        categories = None
        if scan.status == ScanStatus.COMPLETED and scan.overall_score is not None:
            categories = {
                "consent": CategoryScoreDetail(
                    score=scan.consent_score or 0,
                    status=scan.consent_status or "unable_to_determine",
                ),
                "purpose_limitation": CategoryScoreDetail(
                    score=scan.purpose_score or 0,
                    status=scan.purpose_status or "unable_to_determine",
                ),
                "retention": CategoryScoreDetail(
                    score=scan.retention_score or 0,
                    status=scan.retention_status or "unable_to_determine",
                ),
            }

        return ScanResultResponse(
            scan_id=scan.id,
            url=scan.url,
            status=status_str,
            evidence_score=scan.evidence_score if scan.evidence_score is not None else scan.overall_score,
            assessment_coverage=scan.assessment_coverage,
            determination_status=scan.determination_status,
            assessment_confidence=scan.assessment_confidence,
            scope_metadata=scan.scope_metadata,
            organisation_profile=scan.organisation_profile,
            control_results=scan.control_results,
            overall_score=scan.overall_score,
            categories=categories,
            findings=[FindingResponse.model_validate(f) for f in scan.findings],
            fields_detected=[FieldResponse.model_validate(fld) for fld in scan.fields],
            evidence=[EvidenceResponse.model_validate(ev) for ev in scan.evidence],
        )

    @staticmethod
    async def update_organisation_profile(
        db: AsyncSession,
        scan_id: str,
        profile_data: Dict[str, Any],
    ) -> Optional[ScanResultResponse]:
        """Re-evaluates an existing completed scan against an updated organisation questionnaire."""
        scan = await ScanService.get_scan(db, scan_id)
        if not scan or scan.status != ScanStatus.COMPLETED:
            return None

        # Validate profile data
        updated_profile = OrganisationProfile(**profile_data)
        scan.organisation_profile = updated_profile.model_dump()

        # Re-run compliance engines using existing evidence and fields
        evidence_items = [
            # Reconstruct domain EvidenceItem from ORM
            ev for ev in scan.evidence
        ]
        # Build classified fields
        from app.pii.models import ClassifiedField
        cfields = [
            ClassifiedField(
                id=f.id,
                name=f.name,
                type=f.type,
                label=f.label or "",
                placeholder=f.placeholder or "",
                required=f.required,
                pii_category=f.pii_category,
            )
            for f in scan.fields
        ]
        # Minimal page snapshot
        from app.scanner.models import PageSnapshot
        snapshot = PageSnapshot(url=scan.url)
        for ev in scan.evidence:
            snapshot.page_text_snippets.append(ev.text)

        engines = ComplianceRegistry.get_active_engines()
        from app.evidence.models import EvidenceItem
        domain_evidence = [
            EvidenceItem(
                id=ev.id,
                control_id=getattr(ev, "control_id", "") or "",
                category=ev.category,
                type=ev.type if hasattr(ev, "type") else "TEXT_SNIPPET",
                source=ev.source,
                original_text=ev.text,
                confidence=ev.confidence,
            )
            for ev in scan.evidence
        ]

        eval_results = [
            engine.evaluate(domain_evidence, cfields, snapshot, updated_profile)
            for engine in engines
        ]

        # Regenerate findings
        await db.execute(delete(Finding).where(Finding.scan_id == scan.id))
        new_findings = generate_findings(scan.id, eval_results)
        for f in new_findings:
            db.add(f)
        await db.flush()

        # Recalculate scores
        scores = ScoringCalculator.calculate(eval_results)
        scan.evidence_score = scores.evidence_score
        scan.assessment_coverage = scores.assessment_coverage
        scan.determination_status = scores.determination_status
        scan.assessment_confidence = scores.assessment_confidence
        scan.control_results = scores.category_scores
        scan.overall_score = scores.overall_score
        scan.consent_score = scores.consent_score
        scan.consent_status = scores.consent_status
        scan.purpose_score = scores.purpose_score
        scan.purpose_status = scores.purpose_status
        scan.retention_score = scores.retention_score
        scan.retention_status = scores.retention_status

        await db.commit()
        return await ScanService.get_scan_result(db, scan_id)

    @staticmethod
    async def execute_scan_pipeline(scan_id: str) -> None:
        """Executes the end-to-end scanner, subdomain discovery, and compliance pipeline in the background."""
        logger.info(f"[SCAN] starting pipeline execution for scan_id={scan_id}")
        
        async with AsyncSessionLocal() as session:
            stmt = select(Scan).where(Scan.id == scan_id)
            res = await session.execute(stmt)
            scan = res.scalar_one_or_none()
            if not scan:
                logger.error(f"[SCAN] scan {scan_id} not found in database for execution.")
                return

            try:
                # Security Gate: SSRF Prevention
                is_safe, ssrf_reason = URLSecurityValidator.is_safe_url(
                    scan.url, allow_local=settings.ALLOW_LOCAL_URLS
                )
                if not is_safe:
                    raise InvalidUrlError(f"Target URL rejected by security policy: {ssrf_reason}")

                # Step 1: Loading website & Browser Rendering
                scan.status = ScanStatus.RUNNING
                scan.current_step = "Rendering website & discovering subdomains"
                scan.step_index = 0
                scan.progress = 15
                await session.commit()

                logger.info(f"[SCAN] scan_id={scan_id} target={scan.url} navigating...")
                scanner = PlaywrightScanner()
                snapshot = await scanner.scan_url(scan.url)

                total_fields = sum(len(f.fields) for f in snapshot.forms)
                logger.info(f"[SCAN] page loaded: forms={len(snapshot.forms)}, fields={total_fields}, links={len(snapshot.links)}")

                # Subdomain Policy & Regulatory Resource Discovery
                discoverer = SubdomainPolicyDiscoverer(max_subdomains=10, max_requests=20)
                link_dicts = [{"href": lk.href, "text": lk.text or ""} for lk in snapshot.links]
                candidates, scope = discoverer.discover_candidates(
                    scan.url, link_dicts, allow_local=settings.ALLOW_LOCAL_URLS
                )
                scan.scope_metadata = {
                    "primary_domain": scope.primary_domain,
                    "subdomains_inspected": scope.subdomains_inspected,
                    "external_providers": scope.external_providers,
                    "candidates_discovered": [c.model_dump() for c in candidates[:10]],
                }
                logger.info(f"[DISCOVERY] domain={scope.primary_domain}, subdomains={scope.subdomains_inspected}, candidates={len(candidates)}")

                # Step 2: Form fields & PII Classification
                scan.current_step = "Detecting form fields & classifying PII"
                scan.step_index = 1
                scan.progress = 35
                await session.commit()

                all_field_snapshots = []
                for form in snapshot.forms:
                    all_field_snapshots.extend(form.fields)

                classified_fields = classify_fields(all_field_snapshots)
                logger.info(f"[PII] classified fields={len(classified_fields)}")

                for cf in classified_fields:
                    field_model = Field(
                        id=cf.id,
                        scan_id=scan.id,
                        name=cf.name,
                        type=cf.type,
                        label=cf.label,
                        placeholder=cf.placeholder,
                        required=cf.required,
                        pii_category=cf.pii_category,
                    )
                    session.add(field_model)
                await session.flush()

                # Step 3: Extract Evidence across all 13 categories
                scan.current_step = "Extracting regulatory evidence & policy snippets"
                scan.step_index = 2
                scan.progress = 55
                await session.commit()

                evidence_items = extract_evidence(snapshot)
                logger.info(f"[EVIDENCE] extracted {len(evidence_items)} evidence items")

                for ev in evidence_items:
                    ev_model = Evidence(
                        id=ev.id,
                        scan_id=scan.id,
                        control_id=ev.control_id,
                        category=ev.category,
                        type=ev.type if hasattr(ev, "type") else "TEXT_SNIPPET",
                        evidence_type=ev.evidence_type,
                        source=ev.source,
                        source_url=ev.source_url or scan.url,
                        page_url=ev.page_url or scan.url,
                        source_type=ev.source_type,
                        dom_selector=ev.dom_selector,
                        extraction_method=ev.extraction_method,
                        text=ev.original_text,
                        confidence=ev.confidence,
                    )
                    session.add(ev_model)
                await session.flush()

                # Step 4: Compliance Evaluation across 13 DPDP Categories
                scan.current_step = "Evaluating DPDP statutory controls"
                scan.step_index = 3
                scan.progress = 75
                await session.commit()

                # Parse organisation profile
                profile_dict = scan.organisation_profile or {}
                profile = OrganisationProfile(**profile_dict)

                engines = ComplianceRegistry.get_active_engines()
                eval_results = [
                    engine.evaluate(evidence_items, classified_fields, snapshot, profile)
                    for engine in engines
                ]

                # Step 5: Generate Traceable Findings & Calculate Scores
                scan.current_step = "Generating audit findings & calculating evidence score"
                scan.step_index = 4
                scan.progress = 90
                await session.commit()

                findings = generate_findings(scan.id, eval_results)
                for finding in findings:
                    session.add(finding)
                await session.flush()

                scores = ScoringCalculator.calculate(eval_results)

                # Step 6: Finalize Completion
                scan.evidence_score = scores.evidence_score
                scan.assessment_coverage = scores.assessment_coverage
                scan.determination_status = scores.determination_status
                scan.assessment_confidence = scores.assessment_confidence
                scan.control_results = scores.category_scores

                # Legacy fields for backward compatibility
                scan.overall_score = scores.overall_score
                scan.consent_score = scores.consent_score
                scan.consent_status = scores.consent_status
                scan.purpose_score = scores.purpose_score
                scan.purpose_status = scores.purpose_status
                scan.retention_score = scores.retention_score
                scan.retention_status = scores.retention_status

                scan.status = ScanStatus.COMPLETED
                scan.current_step = "Completed"
                scan.step_index = 5
                scan.progress = 100
                await session.commit()

                logger.info(
                    f"[SCAN] completed scan_id={scan_id} "
                    f"evidence_score={scores.evidence_score} "
                    f"coverage={scores.assessment_coverage}% "
                    f"determination={scores.determination_status}"
                )

            except ScannerException as e:
                logger.error(f"[SCAN] failed scan_id={scan_id} code={e.code}: {e.message}")
                await session.rollback()
                scan.status = ScanStatus.FAILED
                scan.error_code = e.code
                scan.error_message = e.message
                scan.progress = 100
                scan.current_step = f"Failed ({e.code})"
                await session.commit()

            except Exception as e:
                logger.error(f"[SCAN] failed scan_id={scan_id} unexpected error: {str(e)}", exc_info=True)
                await session.rollback()
                scan.status = ScanStatus.FAILED
                scan.error_code = "ANALYSIS_FAILED"
                scan.error_message = "The website analysis could not be completed."
                scan.progress = 100
                scan.current_step = "Failed (ANALYSIS_FAILED)"
                await session.commit()
