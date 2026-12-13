"""Critical Acceptance Tests verifying dynamic scanning, no static/mock data, and varied results."""
import asyncio
import functools
import http.server
import os
import socket
import socketserver
import threading
from pathlib import Path
import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core.database import init_db, AsyncSessionLocal
from app.core.config import settings
from app.services.scan_service import ScanService
from app.models.scan import Scan, ScanStatus


# Helper to run a local HTTP server serving the samples directory
class QuietSimpleHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # Suppress server logs during test


def find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def samples_server():
    """Spins up a lightweight HTTP server serving the samples/ directory on localhost."""
    port = find_free_port()
    samples_dir = str(Path(__file__).parent.parent.parent / "samples")
    handler = functools.partial(QuietSimpleHTTPRequestHandler, directory=samples_dir)
    
    server = socketserver.TCPServer(("127.0.0.1", port), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    # Temporarily allow local URLs in settings for this test module
    original_allow = settings.ALLOW_LOCAL_URLS
    settings.ALLOW_LOCAL_URLS = True

    base_url = f"http://127.0.0.1:{port}"
    yield base_url

    # Cleanup
    settings.ALLOW_LOCAL_URLS = original_allow
    server.shutdown()
    server.server_close()


@pytest.mark.asyncio
async def test_dynamic_scans_produce_different_results(samples_server):
    """Test 1: Scan 4 different sample pages; verify fields, evidence, findings, and scores change dynamically."""
    await init_db()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Scan Compliant Form
        url_a = f"{samples_server}/compliant-form.html"
        resp_a = await client.post("/api/scans", json={"url": url_a})
        assert resp_a.status_code == 202
        scan_id_a = resp_a.json()["scan_id"]

        result_a_resp = await client.get(f"/api/scans/{scan_id_a}")
        assert result_a_resp.status_code == 200
        res_a = result_a_resp.json()
        assert res_a["status"] == "completed"

        # 2. Scan Consent Gap Form
        url_b = f"{samples_server}/consent-gap.html"
        resp_b = await client.post("/api/scans", json={"url": url_b})
        assert resp_b.status_code == 202
        scan_id_b = resp_b.json()["scan_id"]

        result_b_resp = await client.get(f"/api/scans/{scan_id_b}")
        assert result_b_resp.status_code == 200
        res_b = result_b_resp.json()
        assert res_b["status"] == "completed"

        # 3. Scan Purpose Gap Form
        url_c = f"{samples_server}/purpose-gap.html"
        resp_c = await client.post("/api/scans", json={"url": url_c})
        assert resp_c.status_code == 202
        scan_id_c = resp_c.json()["scan_id"]

        result_c_resp = await client.get(f"/api/scans/{scan_id_c}")
        assert result_c_resp.status_code == 200
        res_c = result_c_resp.json()
        assert res_c["status"] == "completed"

        # 4. Scan Retention Gap Form
        url_d = f"{samples_server}/retention-gap.html"
        resp_d = await client.post("/api/scans", json={"url": url_d})
        assert resp_d.status_code == 202
        scan_id_d = resp_d.json()["scan_id"]

        result_d_resp = await client.get(f"/api/scans/{scan_id_d}")
        assert result_d_resp.status_code == 200
        res_d = result_d_resp.json()
        assert res_d["status"] == "completed"

        # VERIFICATIONS:
        # Scan IDs must all be unique
        scan_ids = {scan_id_a, scan_id_b, scan_id_c, scan_id_d}
        assert len(scan_ids) == 4

        # Overall scores must NOT be identical hardcoded static numbers
        scores = [res_a["overall_score"], res_b["overall_score"], res_c["overall_score"], res_d["overall_score"]]
        assert len(set(scores)) > 1, f"Expected varied scores but got identical: {scores}"

        # Fields detected must correspond to actual DOM elements
        fields_a_names = {f["name"] for f in res_a["fields_detected"]}
        assert "full_name" in fields_a_names
        assert "email" in fields_a_names

        fields_c_names = {f["name"] for f in res_c["fields_detected"]}
        assert "aadhaar_number" in fields_c_names
        assert "income" in fields_c_names

        # Purpose Gap should flag disproportionate fields
        purpose_findings_c = [f for f in res_c["findings"] if f["category"] == "purpose_limitation" and f["status"] == "potential_gap"]
        assert len(purpose_findings_c) > 0

        # Retention Gap should flag vague retention
        retention_findings_d = [f for f in res_d["findings"] if f["category"] == "retention" and f["status"] == "potential_gap"]
        assert len(retention_findings_d) > 0


@pytest.mark.asyncio
async def test_duplicate_scan_is_materially_consistent_with_different_id(samples_server):
    """Test 2: Scanning same URL twice generates distinct scan records with consistent scores."""
    await init_db()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        url = f"{samples_server}/compliant-form.html"
        
        # Scan 1
        resp_1 = await client.post("/api/scans", json={"url": url})
        scan_id_1 = resp_1.json()["scan_id"]
        result_1 = (await client.get(f"/api/scans/{scan_id_1}")).json()

        # Scan 2
        resp_2 = await client.post("/api/scans", json={"url": url})
        scan_id_2 = resp_2.json()["scan_id"]
        result_2 = (await client.get(f"/api/scans/{scan_id_2}")).json()

        assert scan_id_1 != scan_id_2
        assert result_1["overall_score"] == result_2["overall_score"]
        assert len(result_1["fields_detected"]) == len(result_2["fields_detected"])


@pytest.mark.asyncio
async def test_invalid_urls_rejected_without_starting_scan():
    """Test 4: Unsupported schemes are rejected at request validation."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        for bad_url in ["file:///etc/passwd", "javascript:alert(1)", "data:text/html,test", "ftp://example.com"]:
            resp = await client.post("/api/scans", json={"url": bad_url})
            assert resp.status_code == 422


@pytest.mark.asyncio
async def test_unavailable_website_returns_failed_status_and_honest_error(samples_server):
    """Test 5: An unreachable / 404 URL fails honestly without producing a fake successful scorecard."""
    await init_db()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Request a non-existent path on the server
        url_404 = f"{samples_server}/does-not-exist-page.html"
        resp = await client.post("/api/scans", json={"url": url_404})
        scan_id = resp.json()["scan_id"]

        result = (await client.get(f"/api/scans/{scan_id}")).json()
        assert result["status"] == "failed"
        assert result["overall_score"] is None
        assert result["categories"] is None
        assert result["error"] is not None
        assert result["error"]["code"] == "WEBSITE_UNAVAILABLE"
