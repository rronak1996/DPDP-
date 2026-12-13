# DPDP Self-Check

> **DPDP Self-Check is an evidence-driven tool that analyzes a sample web form or application and generates a focused DPDP self-assessment covering consent, purpose limitation, and retention.**

An International Hackathon MVP built with **Next.js**, **FastAPI**, **Playwright**, and **PostgreSQL**.

---

## Key Features

- **Evidence-Driven Self-Assessment:** Analyzes web forms and privacy links for visible compliance signals.
- **Three Focused Pillars:**
  1. **Consent:** Affirmative action, wording, purpose disclosure, withdrawal info.
  2. **Purpose Limitation:** Field inventory vs. declared processing purpose.
  3. **Retention:** Explicit period vs. conditional or vague retention statements.
- **Standardized Result States:** `PASS` (✓), `POTENTIAL_GAP` (⚠), `UNABLE_TO_DETERMINE` (?).
- **Deterministic Scoring:** Category scores (0–100) and overall score calculated via explicit rule engine deductions.
- **Explainable Findings:** Every finding clearly presents what was detected, why it was flagged, and links directly to supporting extracted evidence.

---

## Project Structure

```text
dpdp-self-check/
├── README.md
├── PROJECT_SPEC.md       # Master specification & architecture
├── PROJECT_RULES.md      # Development rules, ownership, and scope boundaries
├── API_CONTRACT.md       # REST API endpoints and data schemas
├── docker-compose.yml    # Container orchestration for local dev
├── .env.example          # Environment variables template
│
├── backend/              # FastAPI, Playwright scanner, PII classifier, engines
├── frontend/             # Next.js app, UI scorecard, progress, evidence view
├── rules/                # YAML rule definitions (consent, purpose, retention)
├── samples/              # Sample test HTML forms (compliant & gap scenarios)
└── docs/                 # Documentation (architecture, scoring, demo)
```

---

## Development Phases

- **Phase 0:** Architecture & Contract Alignment *(Current)*
- **Phase 1:** Backend & Frontend Foundations
- **Phase 2:** Playwright Scanner & Real API Integration
- **Phase 3:** Compliance Engines (Consent, Purpose, Retention) & Scorecard UI
- **Phase 4:** End-to-End Integration
- **Phase 5:** Hardening, Edge Cases & Verification
