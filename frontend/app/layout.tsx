import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { Header } from "@/components/layout/Header";

const inter = Inter({
  subsets: ["latin"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "DPDP Self-Check | Digital Personal Data Protection Assessment",
  description: "Check a web form for basic DPDP compliance gaps across Consent, Purpose Limitation, and Retention.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={inter.className}>
      <body className="flex min-h-screen flex-col bg-slate-50 text-slate-900 antialiased">
        <Header />
        <div className="flex-1 flex flex-col">{children}</div>
        <footer className="border-t border-slate-200 bg-white py-4 text-center text-xs text-slate-500">
          <div className="mx-auto max-w-5xl px-4 flex flex-col sm:flex-row items-center justify-between gap-2">
            <span>DPDP Self-Check Tool • Hackathon MVP</span>
            <span className="text-slate-400">Section 6, 8(7) DPDP Act 2023 Focus: Consent • Purpose • Retention</span>
          </div>
        </footer>
      </body>
    </html>
  );
}
