import type { Metadata } from "next";

import { ParcelPicker } from "@/components/parcel-picker";
import { first } from "@/lib/paths";
import { hasSession } from "@/lib/server/session";

export const metadata: Metadata = { title: "Wybór działki" };

export default async function MapPage({ searchParams }: PageProps<"/mapa">) {
  const { q, id, wybrana } = await searchParams;
  return (
    <ParcelPicker
      initialQuery={first(q)}
      initialId={first(id)}
      initialConfirmed={first(wybrana) === "1"}
      loggedIn={await hasSession()}
    />
  );
}
