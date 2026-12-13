"""Subdomain-Aware Privacy Policy and Regulatory Resource Discovery Engine."""
import re
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urljoin, urlparse
from pydantic import BaseModel, Field

from app.scanner.url_validator import URLSecurityValidator

# Known external privacy & consent management providers
EXTERNAL_PRIVACY_PLATFORMS = {
    "onetrust.com",
    "cookiebot.com",
    "termly.io",
    "trustarc.com",
    "usercentrics.com",
    "iubenda.com",
    "ketch.com",
    "securiti.ai",
    "didomi.io",
    "osano.com",
}

# Subdomain candidate prefixes ranked by relevance
RANKED_SUBDOMAIN_PREFIXES: List[Tuple[str, float]] = [
    ("privacy", 100.0),
    ("policy", 95.0),
    ("legal", 90.0),
    ("trust", 85.0),
    ("security", 80.0),
    ("compliance", 75.0),
    ("privacy-center", 70.0),
    ("privacycenter", 70.0),
    ("data", 65.0),
    ("support", 60.0),
    ("help", 50.0),
]

POLICY_PATH_CANDIDATES = [
    "/privacy",
    "/privacy-policy",
    "/privacy_policy",
    "/policy/privacy",
    "/legal/privacy",
    "/data-protection",
    "/data-privacy",
    "/privacy-center",
    "/privacy-centre",
    "/data-rights",
    "/your-privacy",
    "/terms",
    "/grievance",
]

PRIVACY_KEYWORDS = {
    "privacy", "privacy policy", "data protection", "data policy", "personal data",
    "cookie policy", "terms", "terms of service", "legal", "trust", "security",
    "grievance", "data principal rights", "privacy center", "privacy centre",
}


class PolicyCandidate(BaseModel):
    url: str
    host: str
    source_url: str
    candidate_type: str = "PRIVACY_POLICY"  # PRIVACY_POLICY, DATA_PROTECTION_POLICY, COOKIE_POLICY, TERMS, GRIEVANCE, DATA_RIGHTS, SECURITY, TRUST_CENTER, UNKNOWN
    score: float = 50.0
    same_registrable_domain: bool = True
    external_provider: bool = False
    discovery_method: str = "MAIN_PAGE_LINK"  # MAIN_PAGE_LINK, SUBDOMAIN_PROBE, PATH_PROBE
    status: str = "discovered"  # discovered, verified, unreachable, rejected


class DiscoveryScope(BaseModel):
    primary_domain: str
    subdomains_inspected: List[str] = Field(default_factory=list)
    external_providers: List[str] = Field(default_factory=list)
    pages_inspected: int = 0
    max_configured_pages: int = 10
    max_subdomains_limit: int = 10


class SubdomainPolicyDiscoverer:
    """Discovers, validates, and ranks first-party subdomains and external privacy policy candidates."""

    def __init__(
        self,
        max_subdomains: int = 10,
        max_subdomain_depth: int = 1,
        max_requests: int = 20,
    ):
        self.max_subdomains = max_subdomains
        self.max_subdomain_depth = max_subdomain_depth
        self.max_requests = max_requests

    def discover_candidates(
        self,
        target_url: str,
        discovered_links: List[Dict[str, str]],
        allow_local: bool = False,
    ) -> Tuple[List[PolicyCandidate], DiscoveryScope]:
        """Discovers, scores, and ranks policy candidates from links and bounded subdomains."""
        parsed_target = urlparse(target_url)
        target_host = parsed_target.hostname or ""
        registrable_domain = URLSecurityValidator.get_registrable_domain(target_host)

        candidates: List[PolicyCandidate] = []
        seen_urls: Set[str] = {target_url.rstrip("/")}
        subdomains_found: Set[str] = set()
        external_providers: Set[str] = set()

        scope = DiscoveryScope(
            primary_domain=registrable_domain or target_host,
            max_subdomains_limit=self.max_subdomains,
        )

        # 1. Inspect links discovered on the main website
        for link in discovered_links:
            href = link.get("href", "").strip()
            text = (link.get("text") or "").strip().lower()
            if not href or href.startswith("javascript:") or href.startswith("#") or href.startswith("mailto:"):
                continue

            # Resolve relative link
            full_url = urljoin(target_url, href).split("#")[0].rstrip("/")
            if full_url in seen_urls:
                continue

            parsed_link = urlparse(full_url)
            link_host = (parsed_link.hostname or "").lower()
            if not link_host or parsed_link.scheme.lower() not in ("http", "https"):
                continue

            # SSRF Gatekeeper
            is_safe, _ = URLSecurityValidator.is_safe_url(full_url, allow_local=allow_local)
            if not is_safe:
                continue

            link_reg = URLSecurityValidator.get_registrable_domain(link_host)
            is_same_domain = (link_reg == registrable_domain)
            is_external_plat = any(plat in link_reg for plat in EXTERNAL_PRIVACY_PLATFORMS)

            # Check if this link is privacy-relevant
            combined_context = f"{text} {parsed_link.path.lower()}"
            is_privacy_relevant = any(kw in combined_context for kw in PRIVACY_KEYWORDS)

            if not is_same_domain and not is_external_plat and not is_privacy_relevant:
                continue

            # Classify candidate type & score
            c_type, score = self._classify_and_score(parsed_link.path, text, link_host, is_same_domain)

            if is_same_domain and link_host != target_host:
                subdomains_found.add(link_host)
            elif is_external_plat or not is_same_domain:
                external_providers.add(link_host)

            candidate = PolicyCandidate(
                url=full_url,
                host=link_host,
                source_url=target_url,
                candidate_type=c_type,
                score=score,
                same_registrable_domain=is_same_domain,
                external_provider=not is_same_domain,
                discovery_method="MAIN_PAGE_LINK",
            )
            candidates.append(candidate)
            seen_urls.add(full_url)

        # 2. Add bounded known subdomain candidates if under quota
        if len(subdomains_found) < self.max_subdomains and registrable_domain and "." in registrable_domain:
            scheme = parsed_target.scheme or "https"
            for prefix, base_score in RANKED_SUBDOMAIN_PREFIXES:
                if len(subdomains_found) >= self.max_subdomains:
                    break
                subdomain_host = f"{prefix}.{registrable_domain}"
                if subdomain_host == target_host or subdomain_host in subdomains_found:
                    continue

                probe_url = f"{scheme}://{subdomain_host}/"
                is_safe, _ = URLSecurityValidator.is_safe_url(probe_url, allow_local=allow_local)
                if is_safe:
                    candidates.append(
                        PolicyCandidate(
                            url=probe_url,
                            host=subdomain_host,
                            source_url=target_url,
                            candidate_type=self._type_from_prefix(prefix),
                            score=base_score - 10.0,  # slightly lower than direct links
                            same_registrable_domain=True,
                            external_provider=False,
                            discovery_method="SUBDOMAIN_PROBE",
                        )
                    )
                    subdomains_found.add(subdomain_host)

        # Rank candidates by score descending
        candidates.sort(key=lambda c: c.score, reverse=True)

        scope.subdomains_inspected = sorted(list(subdomains_found))[:self.max_subdomains]
        scope.external_providers = sorted(list(external_providers))
        scope.pages_inspected = min(len(candidates), self.max_requests)

        return candidates[:self.max_requests], scope

    def _classify_and_score(self, path: str, text: str, host: str, is_same_domain: bool) -> Tuple[str, float]:
        """Classifies the type of candidate and assigns priority score (0-100)."""
        p_lower = path.lower()
        t_lower = text.lower()
        h_lower = host.lower()
        combined = f"{p_lower} {t_lower} {h_lower}"

        base_score = 70.0 if is_same_domain else 60.0

        if "cookie" in combined:
            return "COOKIE_POLICY", base_score + 15.0
        elif "grievance" in combined or "dpo" in combined:
            return "GRIEVANCE", base_score + 25.0
        elif "rights" in combined:
            return "DATA_RIGHTS", base_score + 20.0
        elif "trust" in combined or "trust-center" in combined:
            return "TRUST_CENTER", base_score + 15.0
        elif "security" in combined:
            return "SECURITY", base_score + 10.0
        elif "terms" in combined or "tos" in combined:
            return "TERMS", base_score + 10.0
        elif "privacy" in combined or "data-protection" in combined or "data-policy" in combined:
            return "PRIVACY_POLICY", base_score + 30.0

        return "UNKNOWN", base_score

    def _type_from_prefix(self, prefix: str) -> str:
        if prefix in ("privacy", "policy", "privacy-center", "privacycenter", "data"):
            return "PRIVACY_POLICY"
        elif prefix in ("legal", "compliance"):
            return "DATA_PROTECTION_POLICY"
        elif prefix in ("trust",):
            return "TRUST_CENTER"
        elif prefix in ("security",):
            return "SECURITY"
        elif prefix in ("support", "help"):
            return "GRIEVANCE"
        return "PRIVACY_POLICY"
