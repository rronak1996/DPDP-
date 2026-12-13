# DPDP Self-Check Tool - Frontend (Phase 1)

This is the frontend for the DPDP compliance self-check hackathon project, implementing the clean Phase 1 foundation.

## Scope (Strictly Phase 1)
Evaluates web forms against the initial three DPDP pillars:
1. **Consent** (affirmative action, itemized notice, no pre-ticked boxes)
2. **Purpose Limitation** (data fields strictly necessary for stated purpose)
3. **Retention** (storage period and erasure disclosures)

## Key Technical Decisions & Architecture
- **Framework**: Next.js (App Router), TypeScript, React, Tailwind CSS.
- **Design**: Clean, trustworthy, light background, restrained status indicators, highly accessible.
- **API Abstraction (`lib/api.ts`)**: Decoupled from React UI. All UI components call `startScan`, `getScanStatus`, and `getScanResult`.
- **Mock Layer (`lib/mock-api.ts`)**: Built-in deterministic mock progression for development and testing. Can be switched to Person 1's backend via `NEXT_PUBLIC_API_URL`.
- **URL Validation (`lib/validation.ts`)**: Client-side format checks (empty, invalid protocol, missing host) with helpful messages.
- **Error States**: Handled explicitly (invalid URL, cannot scan, backend unavailable, scan failed, timeout).
- **Scan Identifier**: State is keyed by scan ID (`/scan?id=...`), preserving reliability across reloads.

## Development

```bash
# Install dependencies
npm install

# Run development server
npm run dev
```

Visit [http://localhost:3000](http://localhost:3000) to view the application.

## Testing Mock States
- Enter any standard URL (e.g. `https://example.com/signup`) to observe the 6-step scan progression and navigation to the results placeholder.
- Enter a URL containing `fail` (e.g. `https://fail.example.com`) to observe the failure state, error banner, and retry flow.
