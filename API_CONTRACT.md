# API Contract: DPDP Self-Check

## Base URL
- **Local Dev:** `http://localhost:8000`
- **Prefix:** `/api`

---

## Endpoints

### 1. Health Check
Checks if backend service and database are operational.

- **URL:** `GET /api/health`
- **Response:** `200 OK`
```json
{
  "status": "ok"
}
```

---

### 2. Create Scan
Submits a target URL to be analyzed by the scanner.

- **URL:** `POST /api/scans`
- **Request Body:**
```json
{
  "url": "https://example.com/signup"
}
```
- **Responses:**
  - `202 Accepted`
```json
{
  "scan_id": "scan_a1b2c3d4",
  "status": "queued"
}
```
  - `400 Bad Request` (Invalid URL or blocked IP / SSRF attempt)
```json
{
  "error": "INVALID_URL",
  "message": "URL must use http or https and cannot resolve to a private or local IP."
}
```

---

### 3. Scan Status
Polls the execution state of an ongoing scan.

- **URL:** `GET /api/scans/{scan_id}/status`
- **Path Parameters:**
  - `scan_id` (string): Unique scan identifier
- **Response:** `200 OK`
```json
{
  "scan_id": "scan_a1b2c3d4",
  "status": "running",
  "current_step": "Analyzing consent mechanism",
  "progress": 45
}
```
*Possible `status` values:* `queued` | `running` | `completed` | `failed`

---

### 4. Scan Result
Retrieves the finalized self-assessment scorecard, category breakdowns, findings, and linked evidence.

- **URL:** `GET /api/scans/{scan_id}`
- **Path Parameters:**
  - `scan_id` (string): Unique scan identifier
- **Response:** `200 OK`
```json
{
  "scan_id": "scan_a1b2c3d4",
  "url": "https://example.com/signup",
  "status": "completed",
  "overall_score": 72,
  "categories": {
    "consent": {
      "score": 75,
      "status": "potential_gap"
    },
    "purpose_limitation": {
      "score": 82,
      "status": "pass"
    },
    "retention": {
      "score": 59,
      "status": "potential_gap"
    }
  },
  "findings": [
    {
      "id": "finding_001",
      "category": "retention",
      "status": "potential_gap",
      "title": "Retention period not clearly identified",
      "description": "No specific retention period was identified in the scanned information.",
      "recommendation": "Review and clearly document the applicable retention period.",
      "confidence": 0.91,
      "evidence": [
        {
          "id": "ev_001",
          "type": "page_text",
          "source": "https://example.com/privacy",
          "text": "We retain your information as long as necessary for business purposes.",
          "category": "retention",
          "confidence": 0.96
        }
      ]
    }
  ],
  "fields_detected": [
    {
      "id": "fld_001",
      "name": "email",
      "type": "email",
      "label": "Email Address",
      "pii_category": "CONTACT",
      "required": true
    }
  ]
}
```

---

## Result States
- `"pass"`
- `"potential_gap"`
- `"unable_to_determine"`

## PII Categories
- `IDENTITY`
- `CONTACT`
- `ADDRESS`
- `DATE_OF_BIRTH`
- `GOVERNMENT_ID`
- `FINANCIAL`
- `HEALTH`
- `AUTHENTICATION`
- `OTHER`
- `UNKNOWN`
