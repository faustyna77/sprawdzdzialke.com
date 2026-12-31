import type { Metadata } from "next";

import { LoginForm } from "@/components/account-forms";
import { AccountPage } from "@/components/account-page";
import { first, safePath } from "@/lib/paths";

export const metadata: Metadata = { title: "Zaloguj się" };

export default async function Page({ searchParams }: PageProps<"/logowanie">) {
  const { dalej } = await searchParams;
  const next = safePath(first(dalej), process.env.APP_URL ?? "http://localhost");
  return (
    <AccountPage title="Zaloguj się" next={next}>
      <LoginForm next={next} />
    </AccountPage>
  );
}
