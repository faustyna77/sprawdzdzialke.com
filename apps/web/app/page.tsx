import { connection } from "next/server";

import { getApiStatus } from "@/lib/api-status";

export default async function HomePage() {
  await connection(); // Stan API sprawdzamy przy żądaniu, nie podczas budowania.
  const status = await getApiStatus(process.env.API_URL);

  return (
    <main className="mx-auto max-w-2xl px-4 py-16">
      <h1 className="text-3xl font-semibold">Aplikacja w budowie</h1>
      <p className="mt-4 text-muted">Tu powstanie wyszukiwarka działek i raport ryzyk.</p>
      <p className="mt-8 border-t border-line pt-4" data-api-status={status}>
        {status === "ok" ? "Usługa analizy działa." : "Usługa analizy jest niedostępna."}
      </p>
    </main>
  );
}
