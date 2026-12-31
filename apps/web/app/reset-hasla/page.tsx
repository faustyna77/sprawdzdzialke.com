import type { Metadata } from "next";

import { RecoverForm } from "@/components/account-forms";
import { AccountPage } from "@/components/account-page";

export const metadata: Metadata = { title: "Nowe hasło" };

export default function Page() {
  return (
    <AccountPage title="Nie pamiętam hasła">
      <RecoverForm />
    </AccountPage>
  );
}
