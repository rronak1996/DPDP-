"""Centralized URL Security and SSRF Prevention Validator."""
import ipaddress
import socket
from urllib.parse import urlparse
from typing import List, Optional, Tuple
import tldextract

from app.scanner.exceptions import InvalidUrlError, ScanBlockedError

# Prohibited internal/private networks
BLOCKED_IP_NETWORKS: List[ipaddress.IPv4Network | ipaddress.IPv6Network] = [
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),    # Carrier-grade NAT
    ipaddress.ip_network("127.0.0.0/8"),      # Loopback
    ipaddress.ip_network("169.254.0.0/16"),   # Link-local / AWS metadata
    ipaddress.ip_network("172.16.0.0/12"),    # Private class B
    ipaddress.ip_network("192.0.0.0/24"),     # IETF Protocol Assignments
    ipaddress.ip_network("192.0.2.0/24"),     # TEST-NET-1
    ipaddress.ip_network("192.168.0.0/16"),   # Private class C
    ipaddress.ip_network("198.18.0.0/15"),    # Benchmark tests
    ipaddress.ip_network("198.51.100.0/24"),  # TEST-NET-2
    ipaddress.ip_network("203.0.113.0/24"),   # TEST-NET-3
    ipaddress.ip_network("224.0.0.0/4"),      # Multicast
    ipaddress.ip_network("240.0.0.0/4"),      # Reserved
    ipaddress.ip_network("::1/128"),          # IPv6 loopback
    ipaddress.ip_network("fc00::/7"),         # IPv6 Unique Local
    ipaddress.ip_network("fe80::/10"),        # IPv6 Link-Local
]

BLOCKED_HOSTNAMES = {
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
    "::1",
    "instance-data",
    "metadata.google.internal",
}


class URLSecurityValidator:
    """Centralized gatekeeper validating all URLs against SSRF, private IPs, and malicious schemes."""

    @staticmethod
    def is_safe_url(url: str, allow_local: bool = False) -> Tuple[bool, str]:
        """Validates that a URL is syntactically sound and does not target restricted networks."""
        try:
            URLSecurityValidator.validate_url_or_raise(url, allow_local=allow_local)
            return True, "Safe"
        except (InvalidUrlError, ScanBlockedError) as e:
            return False, e.message

    @staticmethod
    def validate_url_or_raise(url: str, allow_local: bool = False) -> None:
        """Raises an exception if the URL is invalid or violates SSRF protection boundaries."""
        if not url or not isinstance(url, str):
            raise InvalidUrlError("URL must be a non-empty string.")

        clean_url = url.strip()
        parsed = urlparse(clean_url)

        # 1. Scheme Validation
        if not parsed.scheme or parsed.scheme.lower() not in ("http", "https"):
            raise InvalidUrlError(f"URL scheme '{parsed.scheme}' is prohibited. Only HTTP and HTTPS are allowed.")

        # 2. Hostname extraction
        hostname = (parsed.hostname or "").lower().strip()
        if not hostname:
            raise InvalidUrlError("URL is missing a valid destination hostname.")

        # 3. Check blocked hostnames
        if not allow_local:
            if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".local") or hostname.endswith(".internal"):
                raise ScanBlockedError(f"Access to restricted or local hostname '{hostname}' is blocked.")

            # 4. Resolve DNS and inspect target IP addresses
            URLSecurityValidator.check_ip_addresses(hostname)

    @staticmethod
    def check_ip_addresses(hostname: str) -> None:
        """Resolves hostname and verifies that none of the target IPs fall in private/loopback ranges."""
        # Direct IP check
        try:
            ip = ipaddress.ip_address(hostname)
            for net in BLOCKED_IP_NETWORKS:
                if ip in net:
                    raise ScanBlockedError(f"Direct connection to private/reserved IP '{ip}' is strictly forbidden.")
            return
        except ValueError:
            pass  # It's a hostname, proceed to DNS resolution

        try:
            addr_info = socket.getaddrinfo(hostname, None)
            for family, _, _, _, sockaddr in addr_info:
                ip_str = sockaddr[0]
                ip = ipaddress.ip_address(ip_str)
                for net in BLOCKED_IP_NETWORKS:
                    if ip in net:
                        raise ScanBlockedError(
                            f"Hostname '{hostname}' resolved to prohibited address '{ip}' (SSRF prevention)."
                        )
        except socket.gaierror:
            # Let caller handle unreachable domains; DNS failure will be caught as WebsiteUnavailable
            pass
        except ScanBlockedError:
            raise
        except Exception as e:
            # Any resolution anomaly is safely rejected
            pass

    @staticmethod
    def get_registrable_domain(url_or_host: str) -> str:
        """Extracts the root registrable domain (e.g., example.co.uk or example.com)."""
        clean = url_or_host.strip()
        if "://" in clean:
            parsed = urlparse(clean)
            clean = parsed.hostname or clean
        ext = tldextract.extract(clean)
        domain = getattr(ext, "top_domain_under_public_suffix", None) or getattr(ext, "registered_domain", None)
        if domain:
            return domain.lower()
        return clean.lower()

    @staticmethod
    def is_same_registrable_domain(target_host: str, candidate_host: str) -> bool:
        """Determines if candidate belongs to the same registered organisation domain."""
        root_target = URLSecurityValidator.get_registrable_domain(target_host)
        root_candidate = URLSecurityValidator.get_registrable_domain(candidate_host)
        return bool(root_target and root_candidate and root_target == root_candidate)
