import type { Metadata } from "next";

import { ParcelPicker } from "@/components/parcel-picker";

export const metadata: Metadata = { title: "Wybór działki" };

const first = (value: string | string[] | undefined) =>
  (Array.isArray(value) ? value[0] : value) ?? "";

export default async function MapPage({ searchParams }: PageProps<"/mapa">) {
  const { q, id } = await searchParams;
  return <ParcelPicker initialQuery={first(q)} initialId={first(id)} />;
}
