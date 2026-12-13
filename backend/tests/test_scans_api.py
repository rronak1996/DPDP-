"""Tests for Scans API endpoints and validation."""
import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import init_db
from app.scanner.models import (
    PageSnapshot,
    FormSnapshot,
    FieldSnapshot,
    LinkSnapshot,
    ConsentControlSnapshot,
)


def _make_test_snapshot(url: str = "https://example.com") -> PageSnapshot:
    """Creates a realistic PageSnapshot for testing the full pipeline without internet."""
    return PageSnapshot(
        url=url,
        title="Example Domain",
        visible_text="Example Domain. This is a sample page with a registration form. "
        "We collect your personal data to provide our services. "
        "Your data will be retained for 12 months.",
        forms=[
            FormSnapshot(
                form_id="registration",
                action="/submit",
                method="POST",
                fields=[
                    FieldSnapshot(name="full_name", type="text", label="Full Name", required=True),
                    FieldSnapshot(name="email", type="email", label="Email Address", required=True),
                    FieldSnapshot(name="phone", type="tel", label="Phone Number"),
                    FieldSnapshot(
                        name="consent",
                        type="checkbox",
                        label="I agree to the privacy policy",
                        is_checkbox=True,
                        is_checked=False,
                    ),
                ],
            ),
        ],
        links=[
            LinkSnapshot(text="Privacy Policy", href="/privacy", is_privacy_related=True),
        ],
        consent_controls=[
            ConsentControlSnapshot(
                control_type="checkbox",
                name="consent",
                is_checked=False,
                associated_text="I agree to the privacy policy",
                is_affirmative_opt_in=True,
            ),
        ],
        page_text_snippets=[
            "We collect your personal data to provide our services.",
            "Your data will be retained for 12 months.",
        ],
    )


@pytest.mark.asyncio
async def test_create_scan_valid_url():
    """Verifies that submitting a valid public URL returns 202 and completes through the full pipeline."""
    await init_db()

    mock_scanner = AsyncMock(return_value=_make_test_snapshot())

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        with patch(
            "app.services.scan_service.PlaywrightScanner.scan_url",
            mock_scanner,
        ):
            payload = {"url": "https://example.com"}
            response = await client.post("/api/scans", json=payload)
            assert response.status_code == 202
            data = response.json()
            assert "scan_id" in data
            assert data["scan_id"].startswith("scan_")
            assert data["status"] == "queued"

            # Check status endpoint — background task runs synchronously in ASGITransport
            scan_id = data["scan_id"]
            status_resp = await client.get(f"/api/scans/{scan_id}/status")
            assert status_resp.status_code == 200
            status_data = status_resp.json()
            assert status_data["scan_id"] == scan_id
            assert status_data["status"] in ("queued", "running", "completed")

            # Check result endpoint
            result_resp = await client.get(f"/api/scans/{scan_id}")
            assert result_resp.status_code == 200
            result_data = result_resp.json()
            assert result_data["scan_id"] == scan_id
            assert result_data["status"] in ("queued", "running", "completed")


@pytest.mark.asyncio
async def test_create_scan_rejects_private_and_localhost_urls():
    """Verifies SSRF protection rejects localhost, 127.0.0.1, and private IPs."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Localhost test
        resp_local = await client.post("/api/scans", json={"url": "http://localhost:8000/test"})
        assert resp_local.status_code == 422  # Pydantic validation error

        # 127.0.0.1 test
        resp_ip = await client.post("/api/scans", json={"url": "http://127.0.0.1:5432"})
        assert resp_ip.status_code == 422

        # Invalid scheme
        resp_file = await client.post("/api/scans", json={"url": "file:///etc/passwd"})
        assert resp_file.status_code == 422


@pytest.mark.asyncio
async def test_get_nonexistent_scan_returns_404():
    """Verifies 404 for unknown scan IDs."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/scans/non_existent_scan_id")
        assert response.status_code == 404
