"""HTML and DOM observation extractor."""
import re
from typing import List, Tuple
from bs4 import BeautifulSoup
from app.scanner.models import (
    PageSnapshot,
    FormSnapshot,
    FieldSnapshot,
    LinkSnapshot,
    ConsentControlSnapshot,
)

PRIVACY_KEYWORDS = {"privacy", "privacy policy", "data protection", "data policy", "terms", "terms of service"}
CONSENT_KEYWORDS = {"agree", "consent", "accept", "authorize", "permission", "i agree", "i consent", "opt-in"}
PURPOSE_KEYWORDS = {"purpose", "collect your", "we use this", "information is used", "used to", "for the purpose of"}
RETENTION_KEYWORDS = {"retain", "retention", "stored", "storage", "delete", "deletion", "erase", "destroy", "months", "years", "days"}


def extract_page_snapshot(url: str, html_content: str, title: str = "") -> PageSnapshot:
    """Parses raw HTML into a structured PageSnapshot domain model."""
    soup = BeautifulSoup(html_content, "html.parser")
    
    # 1. Clean script/style tags for visible text
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()

    visible_text = soup.get_text(separator=" ", strip=True)

    # 2. Extract forms and form fields
    forms = []
    form_tags = soup.find_all("form")
    for form_el in form_tags:
        form_id = form_el.get("id") or form_el.get("name")
        action = form_el.get("action", "")
        method = (form_el.get("method") or "POST").upper()
        
        fields = []
        # Find all inputs, textareas, selects
        input_elements = form_el.find_all(["input", "textarea", "select"])
        for el in input_elements:
            tag_type = el.name
            el_type = el.get("type", "text").lower() if tag_type == "input" else tag_type
            name = el.get("name") or el.get("id") or ""
            
            # Skip hidden, submit buttons from field classification
            if el_type in ("hidden", "submit", "button", "reset"):
                continue

            placeholder = el.get("placeholder")
            required = el.has_attr("required")
            is_checkbox = el_type == "checkbox"
            is_checked = el.has_attr("checked")
            
            # Label discovery logic
            label = _find_label_for_element(el, soup)
            nearby_text = _find_nearby_text(el)

            fields.append(
                FieldSnapshot(
                    name=name,
                    type=el_type,
                    label=label,
                    placeholder=placeholder,
                    required=required,
                    is_checkbox=is_checkbox,
                    is_checked=is_checked,
                    nearby_text=nearby_text,
                )
            )
        
        forms.append(FormSnapshot(form_id=form_id, action=action, method=method, fields=fields))

    # Also handle standalone inputs not inside any <form> tag
    form_input_ids = {id(el) for form_el in form_tags for el in form_el.find_all(["input", "textarea", "select"])}
    standalone_elements = [el for el in soup.find_all(["input", "textarea", "select"]) if id(el) not in form_input_ids]
    if standalone_elements:
        standalone_fields = []
        for el in standalone_elements:
            tag_type = el.name
            el_type = el.get("type", "text").lower() if tag_type == "input" else tag_type
            if el_type in ("hidden", "submit", "button", "reset"):
                continue
            name = el.get("name") or el.get("id") or ""
            label = _find_label_for_element(el, soup)
            standalone_fields.append(
                FieldSnapshot(
                    name=name,
                    type=el_type,
                    label=label,
                    placeholder=el.get("placeholder"),
                    required=el.has_attr("required"),
                    is_checkbox=(el_type == "checkbox"),
                    is_checked=el.has_attr("checked"),
                    nearby_text=_find_nearby_text(el),
                )
            )
        if standalone_fields:
            forms.append(FormSnapshot(form_id="implicit_form", action="", method="POST", fields=standalone_fields))

    # 3. Extract Links
    links = []
    for a in soup.find_all("a", href=True):
        link_text = a.get_text(strip=True)
        href = a.get("href", "").strip()
        aria_label = a.get("aria-label", "")
        combined = f"{link_text} {href} {aria_label}".lower()

        is_privacy = any(kw in combined for kw in PRIVACY_KEYWORDS)
        links.append(
            LinkSnapshot(
                text=link_text,
                href=href,
                aria_label=aria_label,
                is_privacy_related=is_privacy,
            )
        )

    # 4. Extract Consent Controls
    consent_controls = []
    for checkbox in soup.find_all("input", {"type": "checkbox"}):
        name = checkbox.get("name") or checkbox.get("id") or ""
        is_checked = checkbox.has_attr("checked")
        text = _find_nearby_text(checkbox) or _find_label_for_element(checkbox, soup) or ""
        combined_text = f"{name} {text}".lower()
        if (
            any(kw in combined_text for kw in CONSENT_KEYWORDS)
            or "privacy" in combined_text
            or "terms" in combined_text
        ):
            consent_controls.append(
                ConsentControlSnapshot(
                    control_type="checkbox",
                    name=name,
                    is_checked=is_checked,
                    associated_text=text or name,
                    is_affirmative_opt_in=(not is_checked),
                )
            )

    # 5. Extract Text Snippets
    page_snippets = _extract_relevant_snippets(visible_text)

    return PageSnapshot(
        url=url,
        title=title or (soup.title.string.strip() if soup.title and soup.title.string else ""),
        visible_text=visible_text,
        forms=forms,
        links=links,
        consent_controls=consent_controls,
        page_text_snippets=page_snippets,
    )


def _find_label_for_element(el, soup: BeautifulSoup) -> str:
    """Finds associated label using multi-signal precedence."""
    # 1. <label for="id">
    el_id = el.get("id")
    if el_id:
        lbl = soup.find("label", attrs={"for": el_id})
        if lbl:
            return lbl.get_text(strip=True)

    # 2. Parent <label>
    parent_lbl = el.find_parent("label")
    if parent_lbl:
        return parent_lbl.get_text(strip=True)

    # 3. aria-label or aria-labelledby
    if el.get("aria-label"):
        return el.get("aria-label").strip()

    # 4. Preceding or succeeding text in parent container
    parent = el.parent
    if parent:
        # Check text in container excluding the element itself
        texts = [t.strip() for t in parent.find_all(string=True, recursive=False) if t.strip()]
        if texts:
            return " ".join(texts)

    return ""


def _find_nearby_text(el) -> str:
    """Extracts text immediately adjacent to the form control."""
    parent = el.parent
    if parent:
        return parent.get_text(separator=" ", strip=True)
    return ""


def _extract_relevant_snippets(text: str) -> List[str]:
    """Extracts sentences containing privacy, purpose, or retention cues."""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    matches = []
    keywords = CONSENT_KEYWORDS | PURPOSE_KEYWORDS | RETENTION_KEYWORDS | PRIVACY_KEYWORDS
    for sent in sentences:
        s_lower = sent.lower()
        if any(kw in s_lower for kw in keywords) and len(sent) > 15:
            matches.append(sent.strip())
    return matches
