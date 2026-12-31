import type { Metadata } from "next";

import { NewPasswordForm } from "@/components/account-forms";
import { AccountPage } from "@/components/account-page";
import { first } from "@/lib/paths";

export const metadata: Metadata = { title: "Ustaw nowe hasło", referrer: "no-referrer" };

export default async function Page({ searchParams }: PageProps<"/konto/nowe-haslo">) {
  const { token } = await searchParams;
  return (
    <AccountPage title="Ustaw nowe hasło">
      <NewPasswordForm token={first(token)} />
    </AccountPage>
  );
}
