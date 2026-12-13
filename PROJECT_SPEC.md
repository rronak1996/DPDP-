# DPDP SELF-CHECK: Master Project Specification

**Project Type:** International Hackathon MVP  
**Primary Goal:** DPDP compliance self-check for a sample website/web form  
**Initial Compliance Scope:** Consent, Purpose Limitation, Retention  
**Development Team:** 2 people using Antigravity AI coding agents  

---

## 1. Project Vision

DPDP Self-Check is a lightweight, evidence-driven tool that analyzes a sample website or web form and generates a basic self-assessment against selected DPDP requirements.

The product answers:
> *"Based on the information visible in the supplied website/form and linked privacy information, what potential DPDP gaps can be identified?"*

The system must **NOT** claim to perform a complete legal compliance audit.
It is a **DPDP compliance self-check tool**, not a **complete legal compliance certification platform**.

---

## 2. Core User Workflow

```text
User enters URL
       │
       ▼
Frontend (Next.js)
       │ POST /api/scans
       ▼
Backend API (FastAPI)
       │
       ▼
Web Scanner (Playwright)
       │ renders website & extracts DOM
       ▼
Evidence Extraction (Forms, Fields, Consent text, Privacy policy, Purpose & Retention statements)
       │
       ▼
PII Classifier (Identity, Contact, Auth, Gov ID, etc.)
       │
       ▼
Compliance Engines
 ├── Consent Engine
 ├── Purpose Limitation Engine
 └── Retention Engine
       │
       ▼
Finding Generator
       │
       ▼
Scoring Engine (Deterministic: 0-100, average of categories)
       │
       ▼
Database (PostgreSQL)
       │
       ▼
Frontend Scorecard & Evidence Inspector
```

---

## 3. Initial MVP Scope

### A. Consent
Checks:
- Consent mechanism detected
- Checkbox / affirmative action presence
- Consent wording clarity
- Purpose disclosure alongside consent
- Withdrawal information where detectable

### B. Purpose Limitation
Checks:
- What personal data is collected
- What purpose is declared
- Whether collected fields appear reasonably connected to the declared purpose
- Flag when purpose cannot be determined

### C. Retention
Checks:
- Whether retention information exists
- Whether a retention period is identifiable (`EXPLICIT_PERIOD`)
- Whether the retention statement is vague (`VAGUE_RETENTION`)
- Whether no retention information can be detected (`NO_RETENTION_EVIDENCE`)

---

## 4. Result States

Every assessment and finding MUST use one of three primary states:
- `PASS`: Available evidence supports the expected condition.
- `POTENTIAL_GAP`: Available evidence suggests something may require attention.
- `UNABLE_TO_DETERMINE`: The supplied website/form does not provide enough evidence.

> **CRITICAL:** Never automatically call something "DPDP VIOLATION".

---

## 5. System Principles

- **Evidence-first:** Every finding links to extracted page text, form field, or policy excerpt.
- **Rule-driven:** Rules separated in YAML (`rules/consent.yaml`, `rules/purpose.yaml`, `rules/retention.yaml`).
- **Explainable:** Answers what was detected, why it was flagged, what evidence supports it, and what to review.
- **Deterministic Scoring:** The LLM does NOT assign scores. The scoring engine calculates scores deterministically from findings.

---

## 6. High-Level Architecture & Tech Stack

- **Frontend:** Next.js (App Router), TypeScript, Vanilla CSS / Tailwind (if needed), centralized `lib/api.ts`.
- **Backend:** FastAPI (Python 3.10+), SQLAlchemy / asyncpg, Playwright (headless browser).
- **Database:** PostgreSQL.
- **Rules:** YAML configuration files in `rules/`.
- **LLM Role:** Structured text interpretation (ambiguous fields, consent/retention clauses). Never assigns scores or invents evidence.

---

## 7. Role Ownership

### Person 1 (Backend & Compliance)
- `backend/` (FastAPI, Scanner, Evidence, PII, Compliance Engines, Findings, Scoring, DB models)
- `rules/` (YAML rule definitions)
- Backend tests

### Person 2 (Frontend & User Experience)
- `frontend/` (Next.js, UI components, URL input, Scan progress, Scorecard, Findings & Evidence UI)
- Frontend API client (`lib/api.ts`)
- Frontend tests

---

## 8. Definition of Complete Product

1. User enters URL in Frontend.
2. System validates URL and posts to `/api/scans`.
3. Playwright renders website and captures forms, fields, links, and text.
4. Structured evidence is extracted and normalized.
5. PII fields are classified.
6. Consent, Purpose, and Retention engines evaluate evidence against rules.
7. Findings are generated with confidence and evidence citations.
8. Deterministic score is calculated.
9. Results are stored in PostgreSQL.
10. Frontend displays scorecard, category ratings, findings, and evidence panel.
