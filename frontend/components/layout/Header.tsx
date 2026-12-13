import React from "react";
import Link from "next/link";

export const Header: React.FC = () => {
  return (
    <header className="w-full border-b border-slate-200 bg-white">
      <div className="mx-auto flex h-14 max-w-5xl items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-2">
          <Link
            href="/"
            className="flex items-center gap-2 text-base font-semibold text-slate-900 transition-colors hover:text-slate-700"
          >
            <span className="flex h-7 w-7 items-center justify-center rounded border border-slate-300 bg-slate-100 text-xs font-bold text-slate-800">
              DP
            </span>
            <span>DPDP Self-Check</span>
          </Link>
        </div>

        <div className="flex items-center gap-3 text-xs text-slate-500">
          <span className="inline-flex items-center rounded-full bg-slate-100 px-2.5 py-0.5 font-medium text-slate-700">
            Phase 1 • MVP
          </span>
          <span className="hidden sm:inline text-slate-400">|</span>
          <span className="hidden sm:inline font-mono">Consent • Purpose • Retention</span>
        </div>
      </div>
    </header>
  );
};
