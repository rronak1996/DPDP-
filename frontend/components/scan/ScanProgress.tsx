import React from "react";
import { ScanStepItem, StepState } from "./ScanStep";
import { SCAN_STEPS_CONFIG } from "@/lib/steps";

interface ScanProgressProps {
  currentStepIndex: number;
  isFailed?: boolean;
  failedStepIndex?: number;
  progressPercent?: number;
}

export const ScanProgress: React.FC<ScanProgressProps> = ({
  currentStepIndex,
  isFailed = false,
  failedStepIndex,
  progressPercent,
}) => {
  return (
    <div className="w-full">
      {/* Progress Bar */}
      <div className="mb-6">
        <div className="flex justify-between items-center text-xs font-medium text-slate-500 mb-2">
          <span>Assessment Progress</span>
          <span>{progressPercent !== undefined ? `${progressPercent}%` : ""}</span>
        </div>
        <div className="h-1.5 w-full rounded-full bg-slate-100 overflow-hidden">
          <div
            className={`h-full transition-all duration-300 ${
              isFailed ? "bg-rose-500" : "bg-slate-900"
            }`}
            style={{ width: `${progressPercent ?? 0}%` }}
          />
        </div>
      </div>

      {/* Step List */}
      <div className="divide-y divide-slate-100 rounded-lg border border-slate-200 bg-white p-4 sm:p-5 shadow-sm">
        {SCAN_STEPS_CONFIG.map((step, idx) => {
          let state: StepState = "pending";

          if (isFailed && failedStepIndex !== undefined && idx === failedStepIndex) {
            state = "failed";
          } else if (idx < currentStepIndex) {
            state = "completed";
          } else if (idx === currentStepIndex) {
            state = isFailed ? "failed" : "running";
          }

          return (
            <ScanStepItem
              key={step.id}
              id={step.id}
              label={step.label}
              description={step.description}
              state={state}
            />
          );
        })}
      </div>
    </div>
  );
};
