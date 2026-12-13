"""Extracts and normalizes evidence items from a page snapshot across all DPDP categories."""
import re
from typing import List, Optional
from urllib.parse import urlparse
from app.scanner.models import PageSnapshot
from app.models.evidence import EvidenceType
from app.evidence.models import EvidenceItem
from app.evidence.normalizer import normalize_text
from app.scanner.url_validator import URLSecurityValidator

CONSENT_RE = re.compile(r"\b(consent|agree|accept|authorization|permission|opt-in|withdraw|data principal)\b", re.I)
PURPOSE_RE = re.compile(r"\b(purpose|collect|used to|use this information|processed for|in order to|we collect|for the purpose)\b", re.I)
RETENTION_RE = re.compile(r"\b(retain|retention|stored?|storage|delete|deletion|erased?|destroy|keep your data|months?|years?|days?|how long|erasure)\b", re.I)
PRIVACY_POLICY_RE = re.compile(r"\b(privacy policy|privacy notice|data protection|cookie policy|personal data policy)\b", re.I)
RIGHTS_RE = re.compile(r"\b(right to access|right to correction|right to erasure|data principal rights|access your data|correct your data|nomination|delete your data|exercise your rights)\b", re.I)
GRIEVANCE_RE = re.compile(r"\b(grievance|grievance officer|data protection officer|\bdpo\b|privacy officer|redressal|contact our privacy|dpo@|privacy@)\b", re.I)
SECURITY_RE = re.compile(r"\b(encryption|ssl|tls|reasonable security|safeguards|access controls|iso 27001|security practices|vulnerability)\b", re.I)
CHILD_RE = re.compile(r"\b(children|minors?|under 18|parental consent|guardian|child's personal data)\b", re.I)
PROCESSOR_RE = re.compile(r"\b(third-party|third party|processors?|vendors?|service providers?|share your personal data|disclose to third parties)\b", re.I)


def extract_evidence(snapshot: PageSnapshot) -> List[EvidenceItem]:
    """Generates traceable, normalized evidence items from PageSnapshot with full provenance."""
    evidence_list: List[EvidenceItem] = []
    seen_texts = set()

    target_domain = URLSecurityValidator.get_registrable_domain(snapshot.url)

    def determine_source_type(source_url: str) -> str:
        s_domain = URLSecurityValidator.get_registrable_domain(source_url)
        parsed_src = urlparse(source_url)
        parsed_snap = urlparse(snapshot.url)
        if parsed_src.netloc == parsed_snap.netloc:
            return "PRIMARY_DOMAIN"
        elif s_domain == target_domain:
            return "FIRST_PARTY_SUBDOMAIN"
        return "EXTERNAL_PRIVACY_PROVIDER"

    def add_evidence(
        cat: str,
        ev_type: EvidenceType,
        text: str,
        conf: float = 1.0,
        control_id: Optional[str] = None,
        source_url: Optional[str] = None,
        method: str = "DOM_TEXT",
        classification: str = "AUTOMATED_OBSERVATION",
        selector: Optional[str] = None,
    ):
        norm = normalize_text(text)
        if not norm or norm in seen_texts or len(norm) < 5:
            return
        seen_texts.add(norm)
        src_url = source_url or snapshot.url
        src_type = determine_source_type(src_url)

        evidence_list.append(
            EvidenceItem(
                category=cat,
                control_id=control_id,
                type=ev_type,
                evidence_type=classification,
                source=src_url,
                source_url=src_url,
                page_url=snapshot.url,
                source_type=src_type,
                original_text=text.strip(),
                normalized_text=norm,
                dom_selector=selector,
                extraction_method=method,
                confidence=conf,
            )
        )

    # 1. Evidence from Form Fields & Labels
    for form in snapshot.forms:
        for field in form.fields:
            if field.label:
                add_evidence(
                    "data_minimisation",
                    EvidenceType.FORM_LABEL,
                    f"Label for '{field.name}': {field.label}",
                    conf=0.95,
                    control_id="DPDP-MINM-001",
                    method="FORM_ANALYSIS",
                    selector=f"input[name='{field.name}']",
                )
            if field.placeholder:
                add_evidence(
                    "data_minimisation",
                    EvidenceType.FORM_FIELD,
                    f"Placeholder for '{field.name}': {field.placeholder}",
                    conf=0.90,
                    control_id="DPDP-MINM-001",
                    method="FORM_ANALYSIS",
                    selector=f"input[name='{field.name}']",
                )

    # 2. Evidence from Consent Controls
    for control in snapshot.consent_controls:
        opt_in_desc = "un-ticked (affirmative opt-in)" if control.is_affirmative_opt_in else "pre-ticked"
        add_evidence(
            "consent",
            EvidenceType.CONSENT_TEXT,
            f"Consent Control ({opt_in_desc}): {control.associated_text}",
            conf=0.98,
            control_id="DPDP-CONS-001",
            method="FORM_ANALYSIS",
            classification="AUTOMATED_OBSERVATION",
            selector=control.name,
        )

    # 3. Evidence from Privacy Policy / Terms Links
    for link in snapshot.links:
        if link.is_privacy_related:
            add_evidence(
                "notice_transparency",
                EvidenceType.PRIVACY_POLICY,
                f"Privacy Document Link: '{link.text}' pointing to {link.href}",
                conf=0.98,
                control_id="DPDP-NOTC-001",
                method="LINK_ANALYSIS",
                classification="WEBSITE_DECLARATION",
            )

    # 4. Evidence from Page Text Snippets
    for snippet in snapshot.page_text_snippets:
        s_lower = snippet.lower()
        if GRIEVANCE_RE.search(s_lower):
            add_evidence("grievance", EvidenceType.GRIEVANCE_TEXT, snippet, conf=0.94, control_id="DPDP-GRIEV-001", classification="WEBSITE_DECLARATION")
        elif RIGHTS_RE.search(s_lower):
            add_evidence("rights", EvidenceType.RIGHTS_TEXT, snippet, conf=0.92, control_id="DPDP-RGHT-001", classification="WEBSITE_DECLARATION")
        elif RETENTION_RE.search(s_lower):
            add_evidence("retention", EvidenceType.RETENTION_TEXT, snippet, conf=0.92, control_id="DPDP-RETN-001", classification="WEBSITE_DECLARATION")
        elif PURPOSE_RE.search(s_lower):
            add_evidence("purpose_limitation", EvidenceType.PURPOSE_TEXT, snippet, conf=0.90, control_id="DPDP-PURP-001", classification="WEBSITE_DECLARATION")
        elif CONSENT_RE.search(s_lower):
            add_evidence("consent", EvidenceType.CONSENT_TEXT, snippet, conf=0.90, control_id="DPDP-CONS-001", classification="WEBSITE_DECLARATION")
        elif SECURITY_RE.search(s_lower):
            add_evidence("security", EvidenceType.SECURITY_TEXT, snippet, conf=0.88, control_id="DPDP-SECU-001", classification="WEBSITE_DECLARATION")

    # 5. Evidence from linked privacy page text (high-confidence policy disclosures)
    for linked_text in snapshot.linked_privacy_texts:
        sentences = re.split(r"(?<=[.!?])\s+", linked_text)
        for sent in sentences:
            if len(sent) < 20:
                continue
            s_lower = sent.lower()
            if GRIEVANCE_RE.search(s_lower):
                add_evidence("grievance", EvidenceType.GRIEVANCE_TEXT, sent.strip(), conf=0.96, control_id="DPDP-GRIEV-001", classification="WEBSITE_DECLARATION")
            elif RIGHTS_RE.search(s_lower):
                add_evidence("rights", EvidenceType.RIGHTS_TEXT, sent.strip(), conf=0.95, control_id="DPDP-RGHT-001", classification="WEBSITE_DECLARATION")
            elif RETENTION_RE.search(s_lower):
                add_evidence("retention", EvidenceType.RETENTION_TEXT, sent.strip(), conf=0.95, control_id="DPDP-RETN-001", classification="WEBSITE_DECLARATION")
            elif PURPOSE_RE.search(s_lower):
                add_evidence("purpose_limitation", EvidenceType.PURPOSE_TEXT, sent.strip(), conf=0.94, control_id="DPDP-PURP-001", classification="WEBSITE_DECLARATION")
            elif SECURITY_RE.search(s_lower):
                add_evidence("security", EvidenceType.SECURITY_TEXT, sent.strip(), conf=0.92, control_id="DPDP-SECU-001", classification="WEBSITE_DECLARATION")
            elif CHILD_RE.search(s_lower):
                add_evidence("children", EvidenceType.PAGE_TEXT, sent.strip(), conf=0.92, control_id="DPDP-CHLD-001", classification="WEBSITE_DECLARATION")
            elif PROCESSOR_RE.search(s_lower):
                add_evidence("processor", EvidenceType.PAGE_TEXT, sent.strip(), conf=0.90, control_id="DPDP-PROC-001", classification="WEBSITE_DECLARATION")
            elif CONSENT_RE.search(s_lower):
                add_evidence("consent", EvidenceType.CONSENT_TEXT, sent.strip(), conf=0.92, control_id="DPDP-CONS-001", classification="WEBSITE_DECLARATION")

    return evidence_list
