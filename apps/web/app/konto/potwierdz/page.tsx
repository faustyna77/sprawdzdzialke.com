import type { Metadata } from "next";

import { ConfirmForm } from "@/components/account-forms";
import { AccountPage } from "@/components/account-page";
import { first, safePath } from "@/lib/paths";

export const metadata: Metadata = { title: "Potwierdź adres e-mail", referrer: "no-referrer" };

export default async function Page({ searchParams }: PageProps<"/konto/potwierdz">) {
  const { token, dalej } = await searchParams;
  const next = safePath(first(dalej), process.env.APP_URL ?? "http://localhost");
  return (
    <AccountPage title="Potwierdź adres e-mail" next={next}>
      <ConfirmForm token={first(token)} next={next} />
    </AccountPage>
  );
}
