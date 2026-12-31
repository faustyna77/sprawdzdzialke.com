import type { Metadata } from "next";

import { AccountPage } from "@/components/account-page";
import { Settings } from "@/components/settings";

export const metadata: Metadata = { title: "Konto" };

export default function Page() {
  return (
    <AccountPage title="Konto">
      <Settings />
    </AccountPage>
  );
}
