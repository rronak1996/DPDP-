import React from "react";

export type StepState = "pending" | "running" | "completed" | "failed";

interface ScanStepProps {
  id: number;
  label: string;
  description?: string;
  state: StepState;
}

export const ScanStepItem: React.FC<ScanStepProps> = ({ label, description, state }) => {
  const renderIndicator = () => {
    switch (state) {
      case "completed":
        return (
          <span
            className="flex h-6 w-6 items-center justify-center rounded-full bg-slate-900 text-white text-xs font-bold"
            aria-label="Completed"
          >
            ✓
          </span>
        );
      case "running":
        return (
          <span
            className="flex h-6 w-6 items-center justify-center rounded-full border-2 border-slate-900 bg-white"
            aria-label="In progress"
          >
            <span className="h-2 w-2 rounded-full bg-slate-900 animate-pulse" />
          </span>
        );
      case "failed":
        return (
          <span
            className="flex h-6 w-6 items-center justify-center rounded-full bg-rose-600 text-white text-xs font-bold"
            aria-label="Failed"
          >
            ✕
          </span>
        );
      case "pending":
      default:
        return (
          <span
            className="flex h-6 w-6 items-center justify-center rounded-full border border-slate-300 bg-slate-50 text-slate-400 text-xs"
            aria-label="Pending"
          >
            ○
          </span>
        );
    }
  };

  const getTextColor = () => {
    switch (state) {
      case "completed":
        return "text-slate-900 font-medium";
      case "running":
        return "text-slate-900 font-semibold";
      case "failed":
        return "text-rose-700 font-medium";
      case "pending":
      default:
        return "text-slate-400";
    }
  };

  return (
    <div className="flex items-start gap-3.5 py-3">
      <div className="flex-shrink-0 mt-0.5">{renderIndicator()}</div>
      <div className="flex-1">
        <p className={`text-sm ${getTextColor()}`}>{label}</p>
        {description && (
          <p className="text-xs text-slate-500 mt-0.5 leading-relaxed">{description}</p>
        )}
      </div>
    </div>
  );
};
