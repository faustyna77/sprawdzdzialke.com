import type { Metadata } from "next";

import { SignupForm } from "@/components/account-forms";
import { AccountPage } from "@/components/account-page";
import { first, safePath } from "@/lib/paths";

export const metadata: Metadata = { title: "Załóż konto" };

export default async function Page({ searchParams }: PageProps<"/rejestracja">) {
  const { dalej } = await searchParams;
  const next = safePath(first(dalej), process.env.APP_URL ?? "http://localhost");
  return (
    <AccountPage title="Załóż konto" next={next}>
      <SignupForm next={next} />
    </AccountPage>
  );
}
