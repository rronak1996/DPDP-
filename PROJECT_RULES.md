# Project Rules & Antigravity Master Guidelines

## 1. Antigravity Agent Rules
1. **Read Specifications First:** Always check `PROJECT_SPEC.md`, `PROJECT_RULES.md`, and `API_CONTRACT.md` before implementing.
2. **Minimal Changes:** Make the smallest change necessary. Do not modify unrelated modules.
3. **No Unnecessary Architecture:** Keep the codebase small, clean, and maintainable. No microservices, no unnecessary message queues.
4. **No Premature Feature Creep:** Do not add authentication, billing, multi-tenancy, or external frameworks outside scope.
5. **No Invention of Evidence:** The system must never hallucinate website content or evidence.
6. **No Direct LLM Scoring:** The LLM must NEVER calculate or output the numerical score. Scores are calculated deterministically by `ScoringEngine`.
7. **Verify & Test:** Run tests and verify functionality on sample forms.

---

## 2. Result States & Terminology
Assessments must strictly use one of these three states:
- `PASS` (Icon: ✓)
- `POTENTIAL_GAP` (Icon: ⚠)
- `UNABLE_TO_DETERMINE` (Icon: ?)

> **FORBIDDEN:** Never label an assessment "DPDP VIOLATION".

---

## 3. What NOT to Build
Do **NOT** add:
- ❌ User Login / Sign Up / Auth
- ❌ Payment gateway
- ❌ Admin dashboard
- ❌ Chatbot / Conversational assistant
- ❌ Multi-tenant architecture
- ❌ GDPR / CCPA / ISO 27001 scope expansions
- ❌ Redis, Kafka, Elasticsearch, Neo4j, Vector DBs
- ❌ PDF report generator
- ❌ Mobile app or Browser extension

---

## 4. File Ownership & Boundaries

### Person 1 (Backend & Compliance)
- `backend/`
- `rules/`
- Does not modify frontend UI unless coordinating API contracts.

### Person 2 (Frontend & UX)
- `frontend/`
- Does not modify backend compliance logic or Playwright scanner.

### Shared Files
- `PROJECT_SPEC.md`, `PROJECT_RULES.md`, `API_CONTRACT.md`, `README.md`, `docker-compose.yml`, `.env.example`.
- Changes to API contracts must be agreed upon mutually.

---

## 5. Security & SSRF Protection
- **URL Validation:** Strictly validate URL format and protocol (only `http://` and `https://`).
- **Internal Network Blocking:** Disallow `localhost`, `127.0.0.1`, `10.0.0.0/8`, `192.168.0.0/16`, cloud metadata endpoints (`169.254.169.254`), or private network lookups.
- **Resource Limits:** Limit Playwright page load timeout (e.g. 15-30s max) and max page content size.
- **Sanitization:** Sanitize all extracted text prior to rendering on frontend to prevent XSS.
- **Database:** Always use parameterized SQL queries via ORM / Query Builder.
