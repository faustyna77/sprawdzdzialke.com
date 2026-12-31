import type { ReactNode } from "react";

import { parcelFromPath } from "@/lib/paths";

import { ChosenParcel } from "./chosen-parcel";

/** Układ ekranów konta: jedna kolumna z przypomnieniem wybranej działki. */
export function AccountPage({
  title,
  next = "/",
  children,
}: {
  title: string;
  next?: string;
  children: ReactNode;
}) {
  const parcel = parcelFromPath(next);
  return (
    <main className="mx-auto w-full max-w-md px-4 py-10">
      <h1 className="mb-6 text-3xl font-semibold">{title}</h1>
      {parcel && <ChosenParcel id={parcel} />}
      {children}
    </main>
  );
}
