import type { Metadata } from "next";

import { ReportView } from "@/components/report-view";

export const metadata: Metadata = { title: "Raport" };

export default async function Page({ params }: PageProps<"/raport/[id]">) {
  const { id } = await params;
  return (
    <main className="mx-auto w-full max-w-2xl px-4 py-10">
      <ReportView id={id} />
    </main>
  );
}
