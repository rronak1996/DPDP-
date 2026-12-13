"use client";

import React, { useEffect, useState, useRef, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { PageContainer } from "@/components/layout/PageContainer";
import { ScanProgress } from "@/components/scan/ScanProgress";
import { ErrorMessage } from "@/components/common/ErrorMessage";
import { PrimaryButton } from "@/components/ui/PrimaryButton";
import { getScanStatus } from "@/lib/api";
import { ScanStatus } from "@/lib/types";

function ScanContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const scanId = searchParams.get("id");
  const initialUrl = searchParams.get("url") || "";

  const [status, setStatus] = useState<ScanStatus | null>(null);
  const [currentStepIndex, setCurrentStepIndex] = useState(0);
  const [progressPercent, setProgressPercent] = useState(5);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isFailed, setIsFailed] = useState(false);
  const [failedStepIndex, setFailedStepIndex] = useState<number | undefined>();
  const [isTimeout, setIsTimeout] = useState(false);

  const startTimeRef = useRef<number>(Date.now());
  const timerRef = useRef<NodeJS.Timeout | null>(null);
  const pollingActiveRef = useRef<boolean>(true);

  // Guard against missing scan ID
  if (!scanId) {
    return (
      <PageContainer className="flex items-center justify-center">
        <div className="w-full max-w-md py-12">
          <ErrorMessage
            title="Missing Assessment Identifier"
            message="No scan ID was found in the request. Please start an assessment from the home page."
            onRetry={() => router.push("/")}
            retryLabel="Back to Home"
          />
        </div>
      </PageContainer>
    );
  }

  // Polling loop
  useEffect(() => {
    pollingActiveRef.current = true;
    startTimeRef.current = Date.now();

    const TIMEOUT_MS = 60000; // 60s timeout guard
    const POLL_INTERVAL = 800; // 800ms poll interval

    const poll = async () => {
      if (!pollingActiveRef.current) return;

      // Timeout check
      if (Date.now() - startTimeRef.current > TIMEOUT_MS) {
        setIsTimeout(true);
        setIsFailed(true);
        setErrorMessage("The assessment took too long to complete.");
        pollingActiveRef.current = false;
        return;
      }

      try {
        const res = await getScanStatus(scanId);
        setStatus(res);

        if (res.step_index !== undefined) {
          setCurrentStepIndex(res.step_index);
        }
        if (res.progress !== undefined) {
          setProgressPercent(res.progress);
        }

        if (res.status === "completed") {
          setProgressPercent(100);
          pollingActiveRef.current = false;
          // Smooth transition to results page
          setTimeout(() => {
            const destUrl = res.url || initialUrl;
            router.push(`/results?id=${encodeURIComponent(scanId)}&url=${encodeURIComponent(destUrl)}`);
          }, 800);
          return;
        }

        if (res.status === "failed") {
          setIsFailed(true);
          setFailedStepIndex(res.step_index ?? currentStepIndex);
          setErrorMessage(res.error || "The assessment could not be completed.");
          pollingActiveRef.current = false;
          return;
        }

        // Continue polling
        timerRef.current = setTimeout(poll, POLL_INTERVAL);
      } catch (err: unknown) {
        setIsFailed(true);
        const msg = err instanceof Error ? err.message : "Unable to connect to the assessment service.";
        setErrorMessage(msg);
        pollingActiveRef.current = false;
      }
    };

    poll();

    return () => {
      pollingActiveRef.current = false;
      if (timerRef.current) {
        clearTimeout(timerRef.current);
      }
    };
  }, [scanId, initialUrl, router]);

  const handleRetry = () => {
    router.push("/");
  };

  const displayTarget = status?.url || initialUrl || "Website";

  return (
    <PageContainer>
      <div className="mx-auto max-w-2xl py-6 sm:py-10">
        {/* Header Section */}
        <div className="mb-6">
          <div className="flex items-center justify-between text-xs text-slate-500 mb-2">
            <span className="font-mono">Scan ID: {scanId}</span>
            <Link
              href="/"
              className="text-slate-600 hover:text-slate-900 underline transition-colors"
            >
              Cancel
            </Link>
          </div>

          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            {isFailed ? "Assessment Interrupted" : "Analyzing Website"}
          </h1>

          <p className="mt-1 font-mono text-sm text-slate-600 truncate" title={displayTarget}>
            {displayTarget}
          </p>

          <p className="mt-2 text-xs font-medium text-slate-500">
            {isFailed ? "Assessment encountered an issue" : "Assessment in progress"}
          </p>
        </div>

        {/* Error State Banner */}
        {isFailed && errorMessage && (
          <div className="mb-6">
            <ErrorMessage
              title="Assessment Failed"
              message={errorMessage}
              onRetry={handleRetry}
              retryLabel="Try Again"
            />
          </div>
        )}

        {/* Progress & Steps */}
        <ScanProgress
          currentStepIndex={currentStepIndex}
          isFailed={isFailed}
          failedStepIndex={failedStepIndex}
          progressPercent={progressPercent}
        />

        {/* Back navigation option */}
        {isFailed && (
          <div className="mt-6 flex justify-start">
            <PrimaryButton
              type="button"
              variant="secondary"
              onClick={handleRetry}
            >
              Return to Website Input
            </PrimaryButton>
          </div>
        )}
      </div>
    </PageContainer>
  );
}

export default function ScanPage() {
  return (
    <Suspense
      fallback={
        <PageContainer className="flex items-center justify-center py-20">
          <div className="text-center text-sm text-slate-500">Loading scan session...</div>
        </PageContainer>
      }
    >
      <ScanContent />
    </Suspense>
  );
}
