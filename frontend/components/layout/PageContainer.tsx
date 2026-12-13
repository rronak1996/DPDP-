import React from "react";

interface PageContainerProps {
  children: React.ReactNode;
  className?: string;
}

export const PageContainer: React.FC<PageContainerProps> = ({ children, className = "" }) => {
  return (
    <main className={`mx-auto w-full max-w-5xl flex-1 px-4 py-8 sm:px-6 sm:py-12 ${className}`}>
      {children}
    </main>
  );
};
