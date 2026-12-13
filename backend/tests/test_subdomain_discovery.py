"""Tests for URLSecurityValidator and SubdomainPolicyDiscoverer."""
import pytest
from app.scanner.url_validator import URLSecurityValidator
from app.scanner.subdomain_discoverer import SubdomainPolicyDiscoverer


def test_url_security_validator_blocks_ssrf():
    # Loopback
    safe, reason = URLSecurityValidator.is_safe_url("http://127.0.0.1:8000")
    assert not safe
    assert "blocked" in reason.lower() or "restricted" in reason.lower()

    # Localhost
    safe, reason = URLSecurityValidator.is_safe_url("http://localhost:3000")
    assert not safe
    assert "blocked" in reason.lower() or "restricted" in reason.lower() or "localhost" in reason.lower()

    # Private IP 10.0.0.1
    safe, reason = URLSecurityValidator.is_safe_url("https://10.0.0.1/admin")
    assert not safe

    # Valid Public Domain
    safe, reason = URLSecurityValidator.is_safe_url("https://example.com/privacy")
    assert safe


def test_url_security_validator_domain_extraction():
    assert URLSecurityValidator.get_registrable_domain("privacy.example.com") == "example.com"
    assert URLSecurityValidator.get_registrable_domain("https://sub.portal.example.co.uk/page") == "example.co.uk"
    assert URLSecurityValidator.is_same_registrable_domain("example.com", "privacy.example.com")
    assert not URLSecurityValidator.is_same_registrable_domain("example.com", "malicious.com")


def test_subdomain_policy_discoverer():
    discoverer = SubdomainPolicyDiscoverer(max_subdomains=5)
    links = [
        {"href": "/privacy-policy", "text": "Privacy Policy"},
        {"href": "https://privacy.example.com/", "text": "Privacy Center"},
        {"href": "https://onetrust.com/cookie-notice", "text": "Cookie Preferences"},
        {"href": "https://other.com/blog", "text": "Blog"},
    ]
    candidates, scope = discoverer.discover_candidates("https://example.com/", links, allow_local=False)

    assert scope.primary_domain == "example.com"
    assert len(candidates) > 0
    # Top candidate should be high-ranking privacy link or subdomain
    assert any(c.candidate_type == "PRIVACY_POLICY" for c in candidates)
    # External provider onetrust should be classified as external
    onetrust_candidate = next((c for c in candidates if "onetrust.com" in c.host), None)
    assert onetrust_candidate is not None
    assert onetrust_candidate.external_provider is True
