import type { Metadata } from "next";

import { SavedParcels } from "@/components/saved-parcels";

export const metadata: Metadata = { title: "Moje działki" };

export default function Page() {
  return (
    <main className="mx-auto w-full max-w-2xl px-4 py-10">
      <h1 className="mb-6 text-3xl font-semibold">Moje działki</h1>
      <SavedParcels />
    </main>
  );
}
