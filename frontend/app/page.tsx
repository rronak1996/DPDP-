"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { PageContainer } from "@/components/layout/PageContainer";
import { URLInput } from "@/components/ui/URLInput";
import { PrimaryButton } from "@/components/ui/PrimaryButton";
import { validateUrl } from "@/lib/validation";
import { startScan } from "@/lib/api";

export default function LandingPage() {
  const router = useRouter();
  const [url, setUrl] = useState("");
  const [validationError, setValidationError] = useState<string | undefined>();
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [apiError, setApiError] = useState<string | undefined>();

  const handleStartAssessment = async () => {
    setApiError(undefined);

    // 1. Client-side URL validation
    const validation = validateUrl(url);
    if (!validation.isValid) {
      setValidationError(validation.error);
      return;
    }

    setValidationError(undefined);
    setIsSubmitting(true);

    try {
      const targetUrl = validation.normalizedUrl || url.trim();

      // 2. Start scan through API abstraction layer
      const response = await startScan(targetUrl);

      // 3. Navigate to scan page with scan identifier
      router.push(`/scan?id=${encodeURIComponent(response.scan_id)}&url=${encodeURIComponent(targetUrl)}`);
    } catch (err: unknown) {
      setIsSubmitting(false);
      const message = err instanceof Error ? err.message : "Unable to connect to the assessment service.";
      setApiError(message);
    }
  };

  const handleUrlChange = (newVal: string) => {
    setUrl(newVal);
    if (validationError) {
      setValidationError(undefined);
    }
    if (apiError) {
      setApiError(undefined);
    }
  };

  return (
    <PageContainer className="flex flex-col justify-center">
      <div className="mx-auto w-full max-w-2xl py-6 sm:py-12">
        {/* Hero Section */}
        <div className="text-center sm:text-left mb-8">
          <div className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-medium text-slate-600 mb-4 shadow-xs">
            <span className="h-1.5 w-1.5 rounded-full bg-slate-900" />
            <span>Digital Personal Data Protection Act, 2023</span>
          </div>

          <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
            DPDP Self-Check
          </h1>

          <p className="mt-3 text-base text-slate-700 font-medium">
            Check a web form for basic DPDP compliance gaps.
          </p>

          <p className="mt-1 text-sm text-slate-500 leading-relaxed max-w-xl">
            Analyze consent, purpose limitation, and retention using evidence from the supplied website.
          </p>
        </div>

        {/* Input Card */}
        <div className="rounded-xl border border-slate-200 bg-white p-6 sm:p-8 shadow-sm">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleStartAssessment();
            }}
            noValidate
          >
            <URLInput
              value={url}
              onChange={handleUrlChange}
              onSubmit={handleStartAssessment}
              placeholder="https://example.com or choose a sample below"
              error={validationError}
              disabled={isSubmitting}
            />

            {/* Quick Test Samples */}
            <div className="mt-4 pt-3 border-t border-slate-100">
              <div className="text-[11px] font-medium text-slate-500 mb-2">
                Quick test with built-in DPDP compliance test scenarios:
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => setUrl("http://localhost:8000/samples/compliant-form.html")}
                  className="rounded-md border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-800 hover:bg-emerald-100 transition-colors"
                >
                  ✓ Compliant Form
                </button>
                <button
                  type="button"
                  onClick={() => setUrl("http://localhost:8000/samples/consent-gap.html")}
                  className="rounded-md border border-amber-200 bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-800 hover:bg-amber-100 transition-colors"
                >
                  ⚠ Consent Gap
                </button>
                <button
                  type="button"
                  onClick={() => setUrl("http://localhost:8000/samples/purpose-gap.html")}
                  className="rounded-md border border-rose-200 bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-800 hover:bg-rose-100 transition-colors"
                >
                  ⚠ Purpose Gap
                </button>
                <button
                  type="button"
                  onClick={() => setUrl("http://localhost:8000/samples/retention-gap.html")}
                  className="rounded-md border border-purple-200 bg-purple-50 px-2.5 py-1 text-xs font-medium text-purple-800 hover:bg-purple-100 transition-colors"
                >
                  ⚠ Retention Gap
                </button>
              </div>
            </div>

            {apiError && (
              <div className="mt-4 rounded-md border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800 flex items-center gap-2">
                <span aria-hidden="true">⚠</span>
                <span>{apiError}</span>
              </div>
            )}

            <div className="mt-6 flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4">
              <div className="text-xs text-slate-500">
                <span>Phase 1 Scope: </span>
                <span className="font-medium text-slate-700">Consent • Purpose Limitation • Retention</span>
              </div>

              <PrimaryButton
                type="submit"
                isLoading={isSubmitting}
                className="w-full sm:w-auto"
              >
                Start Assessment
              </PrimaryButton>
            </div>
          </form>
        </div>

        {/* Informational Guidance */}
        <div className="mt-8 grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="rounded-lg border border-slate-200 bg-white/70 p-4">
            <div className="text-xs font-semibold text-slate-900">1. Consent</div>
            <p className="text-xs text-slate-500 mt-1 leading-relaxed">
              Verifies unconditional notice, pre-ticked opt-in detection, and affirmative choice.
            </p>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white/70 p-4">
            <div className="text-xs font-semibold text-slate-900">2. Purpose Limitation</div>
            <p className="text-xs text-slate-500 mt-1 leading-relaxed">
              Assesses whether data collected is strictly necessary for specified purposes.
            </p>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white/70 p-4">
            <div className="text-xs font-semibold text-slate-900">3. Retention</div>
            <p className="text-xs text-slate-500 mt-1 leading-relaxed">
              Checks disclosures on storage duration and erasure once purpose is fulfilled.
            </p>
          </div>
        </div>
      </div>
    </PageContainer>
  );
}
