import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

import "./globals.css";

export const metadata: Metadata = {
  title: "Sprawdzanie działek",
  description: "Sprawdź działkę przed zakupem. Aplikacja w budowie.",
  robots: { index: false, follow: false },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="pl">
      <body className="flex min-h-dvh flex-col">
        <header className="border-b border-line bg-surface">
          <div className="flex min-h-14 items-center justify-between gap-4 px-4 lg:px-6">
            <Link href="/" className="text-lg font-semibold text-accent">
              Sprawdzanie działek
            </Link>
            <span className="text-sm text-muted">Wersja testowa</span>
          </div>
        </header>
        {children}
      </body>
    </html>
  );
}
