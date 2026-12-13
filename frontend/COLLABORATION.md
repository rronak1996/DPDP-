# Collaboration Guide: Person 1 (Backend) & Person 2 (Frontend)

This document establishes the communication contract and remote collaboration workflow for the **DPDP Compliance Self-Check Tool**.

---

## 1. Remote Collaboration Overview

Person 2 (Frontend) and Person 1 (Backend) are developing concurrently. To collaborate effectively without being locked to the same local machine:

1. **Decoupled API Contract**: The frontend uses `frontend/lib/api.ts` as an abstraction. It supports both built-in deterministic mocks and live backend integration.
2. **Remote Backend Integration**: When Person 1 hosts their backend (e.g. on Render, Fly.io, Railway, or an ngrok/Cloudflare tunnel), configure the frontend via:
   ```bash
   NEXT_PUBLIC_API_URL=https://person1-backend.example.com
   NEXT_PUBLIC_USE_MOCK=false
   ```
3. **Remote Frontend Deployment**: The frontend is a Next.js 16 application that can be deployed to Vercel, Netlify, or any Node.js container with zero configuration.

---

## 2. API Contract Specification

All endpoints communicate using JSON over HTTPS/HTTP.

### Scope: Strictly Phase 1 DPDP Pillars
1. **Consent** (affirmative action, clear notice, no pre-ticked boxes)
2. **Purpose Limitation** (fields strictly necessary for stated collection purpose)
3. **Retention** (storage period & erasure disclosures)

---

### Endpoint 1: Start Assessment
- **Method**: `POST`
- **Path**: `/api/scan`
- **Request Body**:
  ```json
  {
    "url": "https://example.com/signup"
  }
  ```
- **Response Status**: `200 OK` (or `202 Accepted`)
- **Response Body**:
  ```json
  {
    "scan_id": "scan_1727330000_abc12",
    "status": "running"
  }
  ```
- **Error Response**:
  ```json
  {
    "error": "Unable to analyze this website."
  }
  ```

---

### Endpoint 2: Get Scan Status (Polling)
- **Method**: `GET`
- **Path**: `/api/scan/{scan_id}/status`
- **Response Status**: `200 OK`
- **Response Body (In Progress)**:
  ```json
  {
    "scan_id": "scan_1727330000_abc12",
    "status": "running",
    "progress": 45,
    "step_index": 2,
    "current_step": "Analyzing consent",
    "url": "https://example.com/signup"
  }
  ```
- **Response Body (Completed)**:
  ```json
  {
    "scan_id": "scan_1727330000_abc12",
    "status": "completed",
    "progress": 100,
    "step_index": 5,
    "current_step": "Preparing report",
    "url": "https://example.com/signup"
  }
  ```
- **Response Body (Failed)**:
  ```json
  {
    "scan_id": "scan_1727330000_abc12",
    "status": "failed",
    "error": "Website cannot be scanned",
    "url": "https://example.com/signup"
  }
  ```

---

### Endpoint 3: Get Final Assessment Result
- **Method**: `GET`
- **Path**: `/api/scan/{scan_id}/result`
- **Response Status**: `200 OK`
- **Response Body**:
  ```json
  {
    "scan_id": "scan_1727330000_abc12",
    "url": "https://example.com/signup",
    "timestamp": "2026-09-26T12:00:00Z",
    "status": "completed",
    "categories": [
      {
        "category": "consent",
        "label": "Consent",
        "score": 65,
        "status": "gap",
        "summary": "Pre-ticked opt-in detected.",
        "findings_count": 1
      },
      {
        "category": "purpose_limitation",
        "label": "Purpose Limitation",
        "score": 85,
        "status": "pass",
        "summary": "Collected fields align with registration purpose.",
        "findings_count": 0
      },
      {
        "category": "retention",
        "label": "Retention",
        "score": 50,
        "status": "review",
        "summary": "No explicit retention period disclosed.",
        "findings_count": 1
      }
    ],
    "findings": [
      {
        "id": "f_1",
        "category": "consent",
        "title": "Pre-ticked Consent Checkbox Detected",
        "description": "Under Section 6(1), consent must be free and unconditional.",
        "status": "gap",
        "element_selector": "input#marketing-opt-in[checked]"
      }
    ]
  }
  ```

---

## 3. CORS Configuration for Person 1 (Backend)

For remote collaboration, Person 1's backend must enable Cross-Origin Resource Sharing (CORS):
- **Allowed Origins**: `http://localhost:3000`, or the deployed frontend domain (e.g. `https://*.vercel.app`)
- **Allowed Methods**: `GET, POST, OPTIONS`
- **Allowed Headers**: `Content-Type, Authorization`

---

## 4. How to Run Locally or in Remote Collaboration

### Option A: Local Dev with Mock (Zero Setup)
```bash
npm run dev
# Open http://localhost:3000
```

### Option B: Connect to Person 1's Remote Backend
1. Copy `.env.example` to `.env.local`
2. Set `NEXT_PUBLIC_API_URL=https://person1-backend-url.com`
3. Run `npm run dev`

### Option C: Share via Tunnel (Localtunnel / Cloudflare / Ngrok)
```bash
# Example with cloudflare tunnel
npx cloudflared tunnel --url http://localhost:3000
```
