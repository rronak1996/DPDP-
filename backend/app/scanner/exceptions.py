"""Custom exception hierarchy for the Playwright scanner and pipeline."""


class ScannerException(Exception):
    """Base exception for scanning errors with code and human-readable message."""
    def __init__(self, message: str, code: str = "SCAN_FAILED"):
        super().__init__(message)
        self.message = message
        self.code = code


class ScanTimeoutError(ScannerException):
    """Raised when page navigation or resource loading times out."""
    def __init__(self, message: str = "The target website took too long to respond."):
        super().__init__(message=message, code="SCAN_TIMEOUT")


class WebsiteUnavailableError(ScannerException):
    """Raised when the target website is offline, DNS fails, or returns 404/5xx."""
    def __init__(self, message: str = "The target website is unavailable or could not be reached."):
        super().__init__(message=message, code="WEBSITE_UNAVAILABLE")


class ScanBlockedError(ScannerException):
    """Raised when access to target website is blocked (HTTP 401/403/CAPTCHA)."""
    def __init__(self, message: str = "Access to the target website was blocked by server security controls."):
        super().__init__(message=message, code="SCAN_BLOCKED")


class AnalysisFailedError(ScannerException):
    """Raised when pipeline parsing or rule analysis fails internally."""
    def __init__(self, message: str = "Analysis of the website content failed."):
        super().__init__(message=message, code="ANALYSIS_FAILED")


class InvalidUrlError(ScannerException):
    """Raised when URL scheme is invalid or targets restricted network addresses."""
    def __init__(self, message: str = "The provided URL is invalid or not supported."):
        super().__init__(message=message, code="INVALID_URL")
