"use client";

import React, { useEffect, useState, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { PageContainer } from "@/components/layout/PageContainer";
import { PrimaryButton } from "@/components/ui/PrimaryButton";
import { LoadingIndicator } from "@/components/common/LoadingIndicator";
import { ErrorMessage } from "@/components/common/ErrorMessage";
import { getScanResult, updateScanProfile } from "@/lib/api";
import {
  ScanResult,
  Finding,
  FieldDetected,
  EvidenceItem,
  OrganisationProfile,
  ScopeMetadata,
} from "@/lib/types";

// Category title mapping
const CATEGORY_NAMES: Record<string, string> = {
  notice_transparency: "Notice & Transparency",
  consent: "Consent",
  purpose_limitation: "Purpose Limitation",
  data_minimisation: "Data Minimisation",
  retention: "Retention & Erasure",
  data_principal_rights: "Data Principal Rights",
  grievance_redressal: "Grievance Redressal",
  security_safeguards: "Security Safeguards",
  breach_readiness: "Data Breach Readiness",
  childrens_data: "Children's Data Protection",
  processor_governance: "Processor Governance",
  significant_data_fiduciary: "Significant Data Fiduciary",
  organisational_governance: "Organisational Governance",
};

// Regulatory Act citations for controls
const CONTROL_CITATIONS: Record<string, { title: string; provision: string }> = {
  "DPDP-NOTC-001": { title: "Privacy Notice Accessibility", provision: "Section 5(1)" },
  "DPDP-NOTC-002": { title: "Multilingual Language Option", provision: "Section 5(3)" },
  "DPDP-CONS-001": { title: "Affirmative Opt-in Mechanism", provision: "Section 6(1)" },
  "DPDP-CONS-002": { title: "Unbundled Specific Consent", provision: "Section 6(1) & 6(2)" },
  "DPDP-CONS-003": { title: "Consent Withdrawal Notice", provision: "Section 6(4)" },
  "DPDP-PURP-001": { title: "Processing Purpose Clarity", provision: "Section 6(1)" },
  "DPDP-MINM-001": { title: "Data Necessity & Proportionality", provision: "Section 6(1)" },
  "DPDP-RETN-001": { title: "Retention Schedule Disclosure", provision: "Section 8(7)" },
  "DPDP-RETN-002": { title: "Automated Erasure Implementation", provision: "Section 8(7)(a)" },
  "DPDP-RGHT-001": { title: "Right to Correction & Erasure", provision: "Sections 11 & 12" },
  "DPDP-RGHT-002": { title: "Right of Nomination", provision: "Section 14" },
  "DPDP-GRIEV-001": { title: "Grievance Redressal Officer", provision: "Section 8(9) & 13" },
  "DPDP-SECU-001": { title: "Reasonable Security Safeguards", provision: "Section 8(5)" },
  "DPDP-BRCH-001": { title: "Breach Notification Response Plan", provision: "Section 8(6)" },
  "DPDP-CHLD-001": { title: "Verifiable Parental Consent", provision: "Section 9" },
  "DPDP-PROC-001": { title: "Processor Contract Obligations", provision: "Section 8(2)" },
  "DPDP-SDF-001": { title: "Significant Data Fiduciary Measures", provision: "Section 10" },
  "DPDP-GOVN-001": { title: "Fiduciary Accountability & Training", provision: "Section 8(1)" },
};

function getStatusBadge(status: string) {
  const norm = status?.toLowerCase() || "";
  if (norm === "pass" || norm === "compliant") {
    return {
      label: "PASS",
      classes: "bg-emerald-50 text-emerald-800 border-emerald-300",
      icon: "✓",
    };
  }
  if (norm === "potential_gap" || norm === "gap") {
    return {
      label: "POTENTIAL GAP",
      classes: "bg-rose-50 text-rose-800 border-rose-300",
      icon: "⚠",
    };
  }
  if (norm === "review_required" || norm === "review" || norm === "warning") {
    return {
      label: "REVIEW REQUIRED",
      classes: "bg-amber-50 text-amber-800 border-amber-300",
      icon: "📋",
    };
  }
  if (norm === "not_applicable") {
    return {
      label: "NOT APPLICABLE",
      classes: "bg-slate-100 text-slate-600 border-slate-300",
      icon: "—",
    };
  }
  return {
    label: "UNABLE TO DETERMINE",
    classes: "bg-slate-50 text-slate-600 border-slate-200",
    icon: "?",
  };
}

function getDeterminationBadge(determination: string) {
  const norm = determination?.toUpperCase() || "INSUFFICIENT EVIDENCE";
  if (norm.includes("SUBSTANTIALLY")) {
    return {
      label: "SUBSTANTIALLY EVIDENCED",
      classes: "bg-emerald-100 text-emerald-900 border-emerald-400",
      desc: "Controls evaluated have positive statutory evidence on public surfaces.",
    };
  }
  if (norm.includes("POTENTIAL GAPS")) {
    return {
      label: "POTENTIAL GAPS DETECTED",
      classes: "bg-rose-100 text-rose-900 border-rose-400",
      desc: "One or more statutory controls exhibit evidence of non-alignment.",
    };
  }
  if (norm.includes("REVIEW")) {
    return {
      label: "REVIEW REQUIRED",
      classes: "bg-amber-100 text-amber-900 border-amber-400",
      desc: "Internal operational policies or technical controls require human attestation.",
    };
  }
  return {
    label: "INSUFFICIENT EVIDENCE",
    classes: "bg-slate-200 text-slate-800 border-slate-400",
    desc: "Observable web surface provides insufficient verifiable data for determination.",
  };
}

function getScoreColor(score: number | null | undefined) {
  if (score === null || score === undefined) return "text-slate-700 border-slate-300 bg-slate-50";
  if (score >= 80) return "text-emerald-700 border-emerald-500 bg-emerald-50";
  if (score >= 60) return "text-amber-700 border-amber-500 bg-amber-50";
  return "text-rose-700 border-rose-500 bg-rose-50";
}

function ResultsContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const scanId = searchParams.get("id");
  const targetUrl = searchParams.get("url") || "";

  const [result, setResult] = useState<ScanResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"controls" | "findings" | "evidence" | "fields">("controls");
  const [categoryFilter, setCategoryFilter] = useState<string>("all");

  // Questionnaire Modal State
  const [isQuestionnaireOpen, setIsQuestionnaireOpen] = useState(false);
  const [isUpdatingProfile, setIsUpdatingProfile] = useState(false);
  const [profileForm, setProfileForm] = useState<OrganisationProfile>({
    org_name: "Target Organisation",
    processes_children_data: false,
    targets_children: false,
    uses_third_party_processors: true,
    approx_data_principals: "under_100k",
    is_significant_data_fiduciary: false,
    has_dpo_or_officer: false,
  });

  useEffect(() => {
    if (!scanId) {
      setLoading(false);
      return;
    }

    getScanResult(scanId)
      .then((res) => {
        setResult(res);
        if (res.organisation_profile) {
          setProfileForm(res.organisation_profile);
        }
        setLoading(false);
      })
      .catch((err) => {
        console.error("Error loading scan result:", err);
        setFetchError(err instanceof Error ? err.message : "Unable to load scan results.");
        setLoading(false);
      });
  }, [scanId]);

  const handleProfileSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!scanId) return;
    setIsUpdatingProfile(true);
    try {
      const updated = await updateScanProfile(scanId, profileForm);
      setResult(updated);
      setIsQuestionnaireOpen(false);
    } catch (err) {
      alert("Failed to update profile: " + (err instanceof Error ? err.message : String(err)));
    } finally {
      setIsUpdatingProfile(false);
    }
  };

  if (!scanId) {
    return (
      <PageContainer className="flex items-center justify-center py-16">
        <div className="text-center max-w-md mx-auto">
          <h2 className="text-xl font-bold text-slate-900">No Assessment Selected</h2>
          <p className="mt-2 text-sm text-slate-500">Please provide a website URL to run a DPDP compliance self-check.</p>
          <div className="mt-6">
            <PrimaryButton onClick={() => router.push("/")}>Start New Assessment</PrimaryButton>
          </div>
        </div>
      </PageContainer>
    );
  }

  if (loading) {
    return (
      <PageContainer className="flex items-center justify-center py-24">
        <LoadingIndicator label="Loading DPDP compliance assessment scorecard..." />
      </PageContainer>
    );
  }

  if (fetchError) {
    return (
      <PageContainer className="flex items-center justify-center py-16">
        <div className="w-full max-w-lg mx-auto">
          <ErrorMessage
            title="Assessment Result Unavailable"
            message={fetchError}
            onRetry={() => router.push("/")}
            retryLabel="Start New Assessment"
          />
        </div>
      </PageContainer>
    );
  }

  if (result?.status === "failed" || result?.error) {
    const errCode = typeof result.error === "object" ? result.error.code : "SCAN_FAILED";
    const errMsg = typeof result.error === "object" ? result.error.message : (typeof result.error === "string" ? result.error : "Unable to complete the scan. The target website could not be analyzed.");
    return (
      <PageContainer className="flex items-center justify-center py-16">
        <div className="w-full max-w-lg mx-auto">
          <ErrorMessage
            title={`Assessment Failed (${errCode})`}
            message={errMsg}
            onRetry={() => router.push("/")}
            retryLabel="Scan Another Website"
          />
        </div>
      </PageContainer>
    );
  }

  const displayUrl = result?.url || targetUrl || "Target Website";
  const evidenceScore = result?.evidence_score ?? result?.overall_score ?? 0;
  const coverage = result?.assessment_coverage ?? 100.0;
  const determination = result?.determination_status ?? (evidenceScore >= 80 ? "SUBSTANTIALLY EVIDENCED" : "POTENTIAL GAPS DETECTED");
  const confidencePercent = Math.round((result?.assessment_confidence ?? 0.85) * 100);

  const findings: Finding[] = result?.findings || [];
  const fieldsDetected: FieldDetected[] = result?.fields_detected || [];
  const evidenceList: EvidenceItem[] = result?.evidence || [];
  const scope: ScopeMetadata | null = result?.scope_metadata || null;

  // Granular counts
  const passedCount = findings.filter((f) => f.status?.toLowerCase() === "pass").length;
  const gapCount = findings.filter((f) => f.status?.toLowerCase() === "potential_gap").length;
  const reviewCount = findings.filter((f) => f.status?.toLowerCase() === "review_required").length;
  const notAppCount = findings.filter((f) => f.status?.toLowerCase() === "not_applicable").length;

  const detBadge = getDeterminationBadge(determination);

  // Filter findings
  const filteredFindings = categoryFilter === "all"
    ? findings
    : findings.filter((f) => {
        const catNorm = (f.category || "").toLowerCase();
        return catNorm === categoryFilter.toLowerCase() || catNorm.includes(categoryFilter.toLowerCase());
      });

  return (
    <PageContainer>
      <div className="mx-auto max-w-6xl py-6 sm:py-10">
        {/* Navigation Breadcrumb & Actions */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-slate-500 mb-4 pb-3 border-b border-slate-200">
          <div className="flex items-center gap-2">
            <Link href="/" className="text-slate-600 hover:text-slate-900 font-medium">← Back to Scanner</Link>
            <span>/</span>
            <span className="font-mono text-slate-700">Scan ID: {scanId}</span>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={() => setIsQuestionnaireOpen(true)}
              className="inline-flex items-center gap-1.5 rounded border border-blue-300 bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-800 hover:bg-blue-100 transition-colors"
            >
              <span>⚙</span>
              <span>Edit Organisation Profile</span>
            </button>
            <button
              onClick={() => window.print()}
              className="text-slate-600 hover:text-slate-900 border border-slate-200 bg-white px-2.5 py-1 rounded text-xs transition-colors"
            >
              Print Report
            </button>
            <PrimaryButton
              type="button"
              variant="secondary"
              onClick={() => router.push("/")}
              className="text-xs py-1 px-3"
            >
              New Assessment
            </PrimaryButton>
          </div>
        </div>

        {/* Permanent Legal Disclaimer Notice */}
        <div className="rounded-lg border border-amber-200 bg-amber-50/70 p-4 text-xs text-amber-900 mb-6 flex items-start gap-3">
          <span className="text-base leading-none">⚖</span>
          <div>
            <span className="font-bold">Self-Assessment & Methodology Disclaimer: </span>
            This assessment provides automated evidence collection from public web surfaces and declared fiduciary profiles.
            Under the Digital Personal Data Protection Act, 2023, automated external scans cannot verify internal technical controls,
            database-level encryption, or offline procedures. This report serves as a self-assessment guide and does NOT constitute
            legal advice, regulatory certification, or statutory immunity.
          </div>
        </div>

        {/* Master Scorecard & 3 Core Metrics Header */}
        <div className="rounded-xl border border-slate-200 bg-white p-6 sm:p-8 shadow-xs mb-8">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-8">
            <div className="max-w-xl">
              <div className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-semibold text-slate-800 mb-3">
                <span className="h-2 w-2 rounded-full bg-emerald-500"></span>
                <span>DPDP Act 2023 Statutory Assessment</span>
              </div>
              <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900">
                Compliance Assessment Report
              </h1>
              <p className="mt-1 font-mono text-sm text-slate-600 break-all">
                {displayUrl}
              </p>
              <div className="mt-4 flex flex-wrap gap-2 text-xs">
                <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full font-bold border ${detBadge.classes}`}>
                  <span>●</span>
                  <span>{detBadge.label}</span>
                </span>
                <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full border border-slate-200 bg-slate-50 text-slate-700">
                  <span className="text-slate-400">Target:</span>
                  <span className="font-semibold">{result?.organisation_profile?.org_name || "General Entity"}</span>
                </span>
              </div>
              <p className="mt-2 text-xs text-slate-500">
                {detBadge.desc}
              </p>
            </div>

            {/* 3 Core Platform Metrics */}
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 self-stretch lg:self-center">
              {/* Metric 1: Evidence Score */}
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-center flex flex-col justify-center">
                <div className="text-[11px] font-semibold text-slate-600 uppercase tracking-wider">Evidence Score</div>
                <div className="mt-1 flex items-baseline justify-center gap-1">
                  <span className={`text-3xl font-extrabold ${getScoreColor(evidenceScore).split(" ")[0]}`}>
                    {evidenceScore}
                  </span>
                  <span className="text-xs text-slate-400">/ 100</span>
                </div>
                <div className="text-[10px] text-slate-500 mt-1">Excludes non-penalized controls</div>
              </div>

              {/* Metric 2: Assessment Coverage */}
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-center flex flex-col justify-center">
                <div className="text-[11px] font-semibold text-slate-600 uppercase tracking-wider">Assessment Coverage</div>
                <div className="mt-1 text-3xl font-extrabold text-blue-700">
                  {coverage}%
                </div>
                <div className="text-[10px] text-slate-500 mt-1">Applicable controls evaluated</div>
              </div>

              {/* Metric 3: Confidence Level */}
              <div className="col-span-2 sm:col-span-1 rounded-lg border border-slate-200 bg-slate-50 p-4 text-center flex flex-col justify-center">
                <div className="text-[11px] font-semibold text-slate-600 uppercase tracking-wider">Evidence Confidence</div>
                <div className="mt-1 text-3xl font-extrabold text-purple-700">
                  {confidencePercent}%
                </div>
                <div className="text-[10px] text-slate-500 mt-1">Automated observation strength</div>
              </div>
            </div>
          </div>

          {/* Granular Control Status Counter */}
          <div className="mt-6 pt-6 border-t border-slate-100 grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
            <div className="bg-emerald-50/60 border border-emerald-100 rounded-md py-2 px-3">
              <span className="text-lg font-bold text-emerald-800">{passedCount}</span>
              <span className="block text-[11px] font-medium text-emerald-700">Controls Passed</span>
            </div>
            <div className="bg-rose-50/60 border border-rose-100 rounded-md py-2 px-3">
              <span className="text-lg font-bold text-rose-800">{gapCount}</span>
              <span className="block text-[11px] font-medium text-rose-700">Potential Gaps</span>
            </div>
            <div className="bg-amber-50/60 border border-amber-100 rounded-md py-2 px-3">
              <span className="text-lg font-bold text-amber-800">{reviewCount}</span>
              <span className="block text-[11px] font-medium text-amber-700">Review Required</span>
            </div>
            <div className="bg-slate-50 border border-slate-200 rounded-md py-2 px-3">
              <span className="text-lg font-bold text-slate-700">{notAppCount}</span>
              <span className="block text-[11px] font-medium text-slate-600">Not Applicable</span>
            </div>
          </div>
        </div>

        {/* Discovery & Scope Boundary Summary */}
        {scope && (
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs mb-8">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <span>🌐</span>
              <span>Assessment Scope & Subdomain Discovery</span>
            </h2>
            <div className="mt-3 grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
              <div className="bg-slate-50 rounded-lg p-3 border border-slate-100">
                <span className="text-slate-500 block font-medium">Primary Domain</span>
                <span className="font-mono font-bold text-slate-900 text-sm mt-0.5 block">{scope.primary_domain}</span>
              </div>
              <div className="bg-slate-50 rounded-lg p-3 border border-slate-100">
                <span className="text-slate-500 block font-medium">First-Party Subdomains Probed</span>
                <span className="font-semibold text-slate-800 mt-0.5 block">
                  {scope.subdomains_inspected && scope.subdomains_inspected.length > 0
                    ? `${scope.subdomains_inspected.length} subdomains (${scope.subdomains_inspected.slice(0, 3).join(", ")}${scope.subdomains_inspected.length > 3 ? "..." : ""})`
                    : "Root domain evaluated"}
                </span>
              </div>
              <div className="bg-slate-50 rounded-lg p-3 border border-slate-100">
                <span className="text-slate-500 block font-medium">External Privacy Platforms</span>
                <span className="font-semibold text-slate-800 mt-0.5 block">
                  {scope.external_providers && scope.external_providers.length > 0
                    ? scope.external_providers.join(", ")
                    : "No third-party consent providers detected"}
                </span>
              </div>
            </div>
          </div>
        )}

        {/* Tab Navigation */}
        <div className="flex border-b border-slate-200 mb-6 gap-2">
          <button
            onClick={() => setActiveTab("controls")}
            className={`pb-3 px-3 text-xs sm:text-sm font-semibold border-b-2 transition-colors ${
              activeTab === "controls"
                ? "border-slate-900 text-slate-900"
                : "border-transparent text-slate-500 hover:text-slate-700"
            }`}
          >
            Statutory Controls Matrix ({findings.length})
          </button>
          <button
            onClick={() => setActiveTab("findings")}
            className={`pb-3 px-3 text-xs sm:text-sm font-semibold border-b-2 transition-colors ${
              activeTab === "findings"
                ? "border-slate-900 text-slate-900"
                : "border-transparent text-slate-500 hover:text-slate-700"
            }`}
          >
            Detailed Findings ({filteredFindings.length})
          </button>
          <button
            onClick={() => setActiveTab("evidence")}
            className={`pb-3 px-3 text-xs sm:text-sm font-semibold border-b-2 transition-colors ${
              activeTab === "evidence"
                ? "border-slate-900 text-slate-900"
                : "border-transparent text-slate-500 hover:text-slate-700"
            }`}
          >
            Evidence Artifacts ({evidenceList.length})
          </button>
          <button
            onClick={() => setActiveTab("fields")}
            className={`pb-3 px-3 text-xs sm:text-sm font-semibold border-b-2 transition-colors ${
              activeTab === "fields"
                ? "border-slate-900 text-slate-900"
                : "border-transparent text-slate-500 hover:text-slate-700"
            }`}
          >
            Detected PII Fields ({fieldsDetected.length})
          </button>
        </div>

        {/* Tab 1: Statutory Controls Matrix */}
        {activeTab === "controls" && (
          <div className="space-y-4">
            <div className="rounded-xl border border-slate-200 bg-white shadow-xs overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="bg-slate-50 text-slate-700 font-semibold border-b border-slate-200">
                      <th className="py-3 px-4">Control ID</th>
                      <th className="py-3 px-4">Statutory Provision</th>
                      <th className="py-3 px-4">Requirement / Control Title</th>
                      <th className="py-3 px-4">Determination</th>
                      <th className="py-3 px-4">Evidence Source</th>
                      <th className="py-3 px-4 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {findings.map((finding) => {
                      const cid = finding.control_id || "DPDP-GEN";
                      const citation = CONTROL_CITATIONS[cid] || {
                        title: finding.title,
                        provision: "General Obligation",
                      };
                      const badge = getStatusBadge(finding.status);
                      return (
                        <tr key={finding.id} className="hover:bg-slate-50/70 transition-colors">
                          <td className="py-3 px-4 font-mono font-bold text-slate-800">
                            {cid}
                          </td>
                          <td className="py-3 px-4 text-slate-600 font-medium">
                            {citation.provision}
                          </td>
                          <td className="py-3 px-4">
                            <div className="font-semibold text-slate-900">{finding.title}</div>
                            <div className="text-[11px] text-slate-500 line-clamp-1">{finding.description}</div>
                          </td>
                          <td className="py-3 px-4">
                            <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded font-medium border text-[10px] ${badge.classes}`}>
                              <span>{badge.icon}</span>
                              <span>{badge.label}</span>
                            </span>
                          </td>
                          <td className="py-3 px-4 text-slate-600 font-mono text-[10px]">
                            {finding.evidence_type || "AUTOMATED_OBSERVATION"}
                          </td>
                          <td className="py-3 px-4 text-right">
                            <button
                              onClick={() => {
                                setCategoryFilter(finding.category);
                                setActiveTab("findings");
                              }}
                              className="text-blue-600 hover:text-blue-800 font-medium text-xs"
                            >
                              View Details →
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Detailed Findings */}
        {activeTab === "findings" && (
          <div className="space-y-4">
            {/* Filter Bar */}
            <div className="flex flex-wrap items-center gap-2 mb-4 text-xs">
              <span className="font-semibold text-slate-700">Filter Category:</span>
              <button
                onClick={() => setCategoryFilter("all")}
                className={`px-2.5 py-1 rounded-full border transition-colors ${
                  categoryFilter === "all" ? "bg-slate-900 text-white border-slate-900" : "bg-white text-slate-600 border-slate-200"
                }`}
              >
                All ({findings.length})
              </button>
              {Array.from(new Set(findings.map((f) => f.category))).map((cat) => (
                <button
                  key={cat}
                  onClick={() => setCategoryFilter(cat)}
                  className={`px-2.5 py-1 rounded-full border transition-colors ${
                    categoryFilter === cat ? "bg-slate-900 text-white border-slate-900" : "bg-white text-slate-600 border-slate-200"
                  }`}
                >
                  {CATEGORY_NAMES[cat] || cat}
                </button>
              ))}
            </div>

            {filteredFindings.map((finding) => {
              const b = getStatusBadge(finding.status);
              const cid = finding.control_id || "DPDP-GEN";
              const citation = CONTROL_CITATIONS[cid];
              return (
                <div key={finding.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-slate-100">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className={`rounded px-2 py-0.5 text-xs font-bold border ${b.classes}`}>
                        {b.icon} {b.label}
                      </span>
                      <span className="font-mono text-xs font-bold text-slate-700 bg-slate-100 px-2 py-0.5 rounded">
                        {cid}
                      </span>
                      {citation && (
                        <span className="text-xs text-slate-500 font-medium">
                          ({citation.provision})
                        </span>
                      )}
                      <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                        {CATEGORY_NAMES[finding.category] || finding.category}
                      </span>
                    </div>
                    {finding.severity && (
                      <span className="text-[11px] font-bold text-slate-600 bg-slate-50 border border-slate-200 px-2 py-0.5 rounded">
                        Severity: {finding.severity}
                      </span>
                    )}
                  </div>

                  <h3 className="text-base font-bold text-slate-900 mt-3">{finding.title}</h3>
                  <p className="mt-1 text-xs sm:text-sm text-slate-600 leading-relaxed">{finding.description}</p>

                  {finding.impact && (
                    <div className="mt-3 rounded-md bg-rose-50/60 border border-rose-100 p-2.5 text-xs text-rose-900">
                      <span className="font-bold">Regulatory Impact: </span>
                      {finding.impact}
                    </div>
                  )}

                  {finding.recommendation && (
                    <div className="mt-3 rounded-md bg-emerald-50/60 border border-emerald-100 p-2.5 text-xs text-emerald-900">
                      <span className="font-bold">Statutory Remediation: </span>
                      {finding.recommendation}
                    </div>
                  )}

                  <div className="mt-4 pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
                    <span>Verification: {finding.verification_method || "AUTOMATED_ANALYSIS"}</span>
                    <span>Evidence Confidence: {Math.round((finding.confidence || 1.0) * 100)}%</span>
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {/* Tab 3: Evidence Artifacts */}
        {activeTab === "evidence" && (
          <div className="space-y-3">
            {evidenceList.length === 0 ? (
              <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-xs text-slate-500">
                No policy text or consent controls were captured on this page.
              </div>
            ) : (
              evidenceList.map((ev) => (
                <div key={ev.id} className="rounded-lg border border-slate-200 bg-white p-4 shadow-2xs">
                  <div className="flex items-center justify-between text-xs text-slate-500 mb-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-slate-800 font-semibold">{ev.id}</span>
                      {ev.control_id && (
                        <span className="bg-slate-100 px-1.5 py-0.5 rounded text-[10px] font-mono">{ev.control_id}</span>
                      )}
                      <span className="capitalize text-slate-600 font-medium">({ev.category})</span>
                    </div>
                    <span className="text-[10px] bg-slate-50 border px-1.5 py-0.5 rounded">
                      Confidence: {Math.round(ev.confidence * 100)}%
                    </span>
                  </div>
                  <blockquote className="rounded border-l-2 border-slate-400 bg-slate-50 p-2.5 font-mono text-xs text-slate-800 break-words whitespace-pre-wrap">
                    {ev.text}
                  </blockquote>
                  {ev.source_url && (
                    <div className="mt-2 text-[10px] text-slate-400 truncate">
                      Source: {ev.source_url}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        )}

        {/* Tab 4: Detected PII Fields */}
        {activeTab === "fields" && (
          <div className="rounded-xl border border-slate-200 bg-white shadow-xs overflow-hidden">
            {fieldsDetected.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-500">
                No interactive data collection form fields were detected on the scanned page.
              </div>
            ) : (
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="bg-slate-50 text-slate-700 font-semibold border-b border-slate-200">
                    <th className="py-3 px-4">Field Name</th>
                    <th className="py-3 px-4">Input Type</th>
                    <th className="py-3 px-4">Label / Prompt</th>
                    <th className="py-3 px-4">Mandatory</th>
                    <th className="py-3 px-4">PII Category</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {fieldsDetected.map((fld) => (
                    <tr key={fld.id} className="hover:bg-slate-50/50">
                      <td className="py-3 px-4 font-mono font-bold text-slate-900">{fld.name}</td>
                      <td className="py-3 px-4 text-slate-500 font-mono">{fld.type}</td>
                      <td className="py-3 px-4 text-slate-700">{fld.label || fld.placeholder || "—"}</td>
                      <td className="py-3 px-4">
                        {fld.required ? (
                          <span className="text-rose-600 font-bold">Yes</span>
                        ) : (
                          <span className="text-slate-400">Optional</span>
                        )}
                      </td>
                      <td className="py-3 px-4 font-semibold text-slate-800 capitalize">
                        {fld.pii_category}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        )}
      </div>

      {/* Interactive Organisation Profile Questionnaire Modal */}
      {isQuestionnaireOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs">
          <div className="w-full max-w-xl rounded-xl border border-slate-200 bg-white p-6 shadow-xl max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200">
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <span>⚙</span>
                <span>Organisation Context & Applicability Profile</span>
              </h2>
              <button
                onClick={() => setIsQuestionnaireOpen(false)}
                className="text-slate-400 hover:text-slate-600 font-bold text-lg"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleProfileSubmit} className="mt-4 space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Organisation Name</label>
                <input
                  type="text"
                  value={profileForm.org_name || ""}
                  onChange={(e) => setProfileForm({ ...profileForm, org_name: e.target.value })}
                  className="w-full rounded border border-slate-300 p-2 text-xs focus:outline-blue-500"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-700 mb-1">Approximate Data Principals Volume</label>
                <select
                  value={profileForm.approx_data_principals || "under_100k"}
                  onChange={(e) => setProfileForm({ ...profileForm, approx_data_principals: e.target.value })}
                  className="w-full rounded border border-slate-300 p-2 text-xs focus:outline-blue-500"
                >
                  <option value="under_10k">Under 10,000</option>
                  <option value="under_100k">10,000 to 100,000</option>
                  <option value="100k_to_1m">100,000 to 1 Million</option>
                  <option value="over_1m">Over 1 Million</option>
                </select>
              </div>

              <div className="space-y-3 pt-2 border-t border-slate-100">
                <label className="flex items-start gap-2.5 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={profileForm.processes_children_data || false}
                    onChange={(e) =>
                      setProfileForm({
                        ...profileForm,
                        processes_children_data: e.target.checked,
                        targets_children: e.target.checked,
                      })
                    }
                    className="mt-0.5 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                  />
                  <div>
                    <span className="font-semibold text-slate-800 block">Children's Data Processing (Section 9)</span>
                    <span className="text-slate-500 block text-[11px]">
                      Check if your services knowingly collect data of minors under 18 or are targeted at children.
                    </span>
                  </div>
                </label>

                <label className="flex items-start gap-2.5 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={profileForm.uses_third_party_processors ?? true}
                    onChange={(e) => setProfileForm({ ...profileForm, uses_third_party_processors: e.target.checked })}
                    className="mt-0.5 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                  />
                  <div>
                    <span className="font-semibold text-slate-800 block">Third-Party Data Processors (Section 8(2))</span>
                    <span className="text-slate-500 block text-[11px]">
                      Check if you engage external cloud hosting, SaaS analytics, or billing processors.
                    </span>
                  </div>
                </label>

                <label className="flex items-start gap-2.5 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={profileForm.is_significant_data_fiduciary || false}
                    onChange={(e) => setProfileForm({ ...profileForm, is_significant_data_fiduciary: e.target.checked })}
                    className="mt-0.5 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                  />
                  <div>
                    <span className="font-semibold text-slate-800 block">Significant Data Fiduciary (Section 10)</span>
                    <span className="text-slate-500 block text-[11px]">
                      Check if designated as a Significant Data Fiduciary requiring resident DPO & mandatory DPIA.
                    </span>
                  </div>
                </label>

                <label className="flex items-start gap-2.5 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={profileForm.has_dpo_or_officer || false}
                    onChange={(e) => setProfileForm({ ...profileForm, has_dpo_or_officer: e.target.checked })}
                    className="mt-0.5 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                  />
                  <div>
                    <span className="font-semibold text-slate-800 block">Designated DPO / Grievance Officer</span>
                    <span className="text-slate-500 block text-[11px]">
                      Check if your organisation has designated a Data Protection Officer or Grievance Officer.
                    </span>
                  </div>
                </label>
              </div>

              <div className="pt-4 border-t border-slate-200 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setIsQuestionnaireOpen(false)}
                  className="rounded border border-slate-300 px-3 py-1.5 text-xs text-slate-700 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <PrimaryButton type="submit" disabled={isUpdatingProfile} className="text-xs py-1.5 px-4">
                  {isUpdatingProfile ? "Recalculating..." : "Save & Recalculate Assessment"}
                </PrimaryButton>
              </div>
            </form>
          </div>
        </div>
      )}
    </PageContainer>
  );
}

export default function ResultsPage() {
  return (
    <Suspense fallback={
      <PageContainer className="flex items-center justify-center py-24">
        <LoadingIndicator label="Initializing assessment scorecard..." />
      </PageContainer>
    }>
      <ResultsContent />
    </Suspense>
  );
}
