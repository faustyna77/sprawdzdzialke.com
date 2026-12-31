import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

import { hasSession } from "@/lib/server/session";

import "./globals.css";

export const metadata: Metadata = {
  title: "Sprawdzanie działek",
  description: "Sprawdź działkę przed zakupem. Wersja testowa.",
  robots: { index: false, follow: false },
};

export default async function RootLayout({ children }: { children: ReactNode }) {
  const loggedIn = await hasSession();
  return (
    <html lang="pl">
      <body className="flex min-h-dvh flex-col">
        <header className="border-b border-line bg-surface">
          <div className="flex min-h-14 flex-wrap items-center justify-between gap-x-4 px-4 lg:px-6">
            <Link href="/" className="text-lg font-semibold text-accent">
              Sprawdzanie działek
            </Link>
            <nav aria-label="Konto" className="flex gap-4">
              {(loggedIn
                ? ([
                    ["/moje-dzialki", "Moje działki"],
                    ["/ustawienia", "Konto"],
                  ] as const)
                : ([["/logowanie", "Zaloguj się"]] as const)
              ).map(([href, label]) => (
                <Link key={href} href={href} className="inline-flex min-h-11 items-center">
                  {label}
                </Link>
              ))}
            </nav>
          </div>
        </header>
        {children}
      </body>
    </html>
  );
}
