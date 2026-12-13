import React from "react";
import { PrimaryButton } from "../ui/PrimaryButton";

interface ErrorMessageProps {
  title?: string;
  message: string;
  onRetry?: () => void;
  retryLabel?: string;
  className?: string;
}

export const ErrorMessage: React.FC<ErrorMessageProps> = ({
  title = "Assessment Error",
  message,
  onRetry,
  retryLabel = "Try Again",
  className = "",
}) => {
  return (
    <div
      role="alert"
      className={`rounded-lg border border-rose-200 bg-rose-50/70 p-5 text-slate-800 ${className}`}
    >
      <div className="flex items-start gap-3">
        <div className="flex-shrink-0 text-rose-600 mt-0.5 text-base" aria-hidden="true">
          ⚠
        </div>
        <div className="flex-1">
          <h3 className="text-sm font-semibold text-rose-900">{title}</h3>
          <p className="mt-1 text-sm text-rose-800 leading-relaxed">{message}</p>

          {onRetry && (
            <div className="mt-4">
              <PrimaryButton
                type="button"
                onClick={onRetry}
                variant="secondary"
                className="text-xs px-3 py-1.5 border-rose-300 text-rose-900 hover:bg-rose-100/70"
              >
                {retryLabel}
              </PrimaryButton>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
