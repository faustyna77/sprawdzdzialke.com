import { execFileSync } from "node:child_process";

import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const MAIL = process.env.E2E_MAIL_URL ?? "http://127.0.0.1:8325";
const PASSWORD = "bardzo-dlugie-haslo";
const PARCEL = "181707_4.0003.278/2";

test.beforeEach(async ({ page }) => {
  await page.route("https://tiles.openfreemap.org/**", (route) => route.abort());
});

const newEmail = () => `e2e-${Date.now()}-${Math.random().toString(36).slice(2)}@example.test`;

/** Link z ostatniej wiadomości wysłanej na adres. */
async function linkFromMail(page: Page, email: string, subject: string): Promise<string> {
  let link = "";
  await expect(async () => {
    const query = new URLSearchParams({ query: `to:"${email}" subject:"${subject}"` });
    const found = await (await page.request.get(`${MAIL}/api/v1/search?${query}`)).json();
    const message = await page.request.get(`${MAIL}/api/v1/message/${found.messages[0].ID}`);
    const html = ((await message.json()) as { HTML: string }).HTML;
    link = /href="([^"]+)"/.exec(html)![1]!.replaceAll("&amp;", "&");
  }).toPass({ timeout: 15_000 });
  return link;
}

async function signUp(page: Page, start = "/rejestracja") {
  const email = newEmail();
  if (start) await page.goto(start);
  await page.getByLabel("E-mail").fill(email);
  await page.getByLabel("Hasło").fill(PASSWORD);
  await page.getByRole("button", { name: "Załóż konto" }).click();
  await expect(page.getByRole("heading", { name: "Sprawdź pocztę" })).toBeVisible();
  await page.goto(await linkFromMail(page, email, "Potwierdź adres e-mail"));
  await page.getByRole("button", { name: "Potwierdź adres" }).click();
  await expect(page.getByRole("link", { name: "Moje działki", exact: true })).toBeVisible();
  return email;
}

async function logIn(page: Page, email: string, password: string) {
  await page.goto("/logowanie");
  await page.getByLabel("E-mail").fill(email);
  await page.getByLabel("Hasło").fill(password);
  await page.getByRole("button", { name: "Zaloguj się" }).click();
}

async function orderReport(page: Page) {
  await page.goto(`/mapa?${new URLSearchParams({ id: PARCEL, wybrana: "1" })}`);
  await page.getByRole("button", { name: "Wygeneruj raport" }).click();
  await expect(page).toHaveURL(/\/raport\//);
}

async function expectAccessible(page: Page) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(violations.map(({ id, nodes }) => [id, nodes.map((n) => n.target)])).toEqual([]);
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBe(0);
}

test("wybrana działka przechodzi przez założenie konta aż do raportu", async ({ page }) => {
  await page.goto(`/mapa?${new URLSearchParams({ id: PARCEL })}`);
  await page.getByRole("button", { name: "To ta działka" }).click();
  await page.getByRole("link", { name: "Załóż konto i wygeneruj raport" }).click();
  await expect(page.getByText("Wybrana działka")).toBeVisible();
  await expect(page.getByText("Zagórz, 1001 m²")).toBeVisible();
  await expectAccessible(page);

  await signUp(page, "");
  await expect(page.getByRole("heading", { name: "Działka 278/2" })).toBeVisible();
  await page.getByLabel("Jaki dom planujesz?").fill("parterowy, 120 m²");
  await page.getByRole("button", { name: "Wygeneruj raport" }).click();

  await expect(page.getByRole("heading", { name: "Raport gotowy" })).toBeVisible();
  await expect(page.getByText("1001 m²")).toBeVisible();
  await expect(page.getByText("parterowy, 120 m²")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Oceny ryzyka" })).toBeVisible();
  const flood = page.getByRole("article").filter({ hasText: "Powódź" });
  await expect(flood.getByText("Wymaga sprawdzenia")).toBeVisible();
  await expect(flood.getByText(/raz na 500 lat\): 48% działki/)).toBeVisible();
  await flood.getByText("Źródła i niepewność").click();
  await expect(flood.getByText(/Stan danych: 6 września 2022/)).toBeVisible();
  // Źródło, które odpowiedziało błędem, nie może wyglądać jak brak zagrożenia.
  const utilities = page.getByRole("article").filter({ hasText: "Media" });
  await expect(utilities.getByText("Brak danych", { exact: true })).toBeVisible();
  await expect(page.getByText("Niedostępne")).toBeVisible();
  await expectAccessible(page);

  await page.getByRole("link", { name: "Moje działki", exact: true }).click();
  await expect(page.getByRole("link", { name: /Raport nr 1/ })).toBeVisible();
  await expectAccessible(page);
  await page.getByRole("button", { name: "Usuń działkę 278/2" }).click();
  await expectAccessible(page);
  await page.getByRole("button", { name: "Usuń działkę i raporty" }).click();
  await expect(page.getByText("Nie masz jeszcze raportów.")).toBeVisible();
});

test("tokeny są niedostępne dla skryptów, a cudzy raport nie istnieje", async ({
  page,
  browser,
}) => {
  await signUp(page);
  await orderReport(page);
  await expect(page.getByRole("heading", { name: "Raport gotowy" })).toBeVisible();
  expect(await page.evaluate(() => document.cookie)).toBe("");
  const cookies = await page.context().cookies();
  expect(cookies.filter(({ httpOnly }) => !httpOnly)).toEqual([]);

  const stranger = await (await browser.newContext()).newPage();
  await stranger.goto(page.url());
  await expect(stranger).toHaveURL(/\/logowanie\?dalej=%2Fraport/);
  await signUp(stranger);
  await stranger.goto(page.url());
  await expect(stranger.getByRole("heading", { name: "Nie ma takiego raportu" })).toBeVisible();
  await stranger.context().close();
});

test("zapomniane hasło, zmiana hasła i usunięcie konta", async ({ page }) => {
  const email = await signUp(page);
  await page.goto("/ustawienia");
  await expect(page.getByText(email)).toBeVisible();
  await expectAccessible(page);
  await page.getByRole("button", { name: "Wyloguj się" }).click();
  await expect(page.getByRole("link", { name: "Zaloguj się" })).toBeVisible();

  await logIn(page, email, "zupelnie-inne-haslo");
  await expect(page.getByText("E-mail lub hasło się nie zgadza.")).toBeVisible();

  await page.getByRole("link", { name: "Nie pamiętam hasła" }).click();
  // Pole „E-mail” jest też na poprzednim ekranie.
  await expect(page.getByRole("heading", { name: "Nie pamiętam hasła" })).toBeVisible();
  await page.getByLabel("E-mail").fill(email);
  await page.getByRole("button", { name: "Wyślij link" }).click();
  await expect(page.getByRole("heading", { name: "Sprawdź pocztę" })).toBeVisible();
  const link = await linkFromMail(page, email, "Ustaw nowe hasło");
  await page.goto(link);
  await page.getByLabel("Nowe hasło").fill("drugie-dlugie-haslo");
  await page.getByRole("button", { name: "Ustaw hasło" }).click();
  await expect(page.getByText("Nie masz jeszcze raportów.")).toBeVisible();

  // Link działa tylko raz.
  await page.goto(link);
  await page.getByLabel("Nowe hasło").fill("trzecie-dlugie-haslo");
  await page.getByRole("button", { name: "Ustaw hasło" }).click();
  await expect(page.getByText("Ten link wygasł albo został już użyty.")).toBeVisible();

  await page.goto("/ustawienia");
  await page.getByLabel("Obecne hasło").fill("drugie-dlugie-haslo");
  await page.getByLabel("Nowe hasło").fill("czwarte-dlugie-haslo");
  await page.getByRole("button", { name: "Zmień hasło" }).click();
  await expect(page.getByText("Hasło zmienione.")).toBeVisible();

  await page.getByRole("button", { name: "Usuń konto" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Hasło").fill("drugie-dlugie-haslo");
  await dialog.getByRole("button", { name: "Usuń konto na zawsze" }).click();
  await expect(dialog.getByText("Hasło się nie zgadza.")).toBeVisible();
  await dialog.getByLabel("Hasło").fill("czwarte-dlugie-haslo");
  await dialog.getByRole("button", { name: "Usuń konto na zawsze" }).click();
  await expect(page.getByRole("link", { name: "Zaloguj się" })).toBeVisible();

  await logIn(page, email, "czwarte-dlugie-haslo");
  await expect(page.getByText("E-mail lub hasło się nie zgadza.")).toBeVisible();
});

test("żądanie z obcej strony jest odrzucane", async ({ page }) => {
  const response = await page.request.post("/api/konto/logowanie", {
    headers: { origin: "https://zly.test" },
    data: { email: "a@example.test", password: PASSWORD },
  });
  expect(response.status()).toBe(403);
});

test("raport czeka na workera i kończy się bez odświeżania strony", async ({ page }, info) => {
  test.skip(info.project.name !== "komputer", "Zatrzymuje wspólnego workera, wystarczy raz");
  const worker = (command: "stop" | "start") =>
    execFileSync(
      "docker",
      ["compose", "-f", "docker-compose.yml", "-f", "docker-compose.e2e.yml", command, "worker"],
      { cwd: "../.." },
    );
  await signUp(page);
  worker("stop");
  try {
    await orderReport(page);
    await expect(page.getByRole("heading", { name: "Raport czeka w kolejce" })).toBeVisible();
  } finally {
    worker("start");
  }
  await expect(page.getByRole("heading", { name: "Raport gotowy" })).toBeVisible({
    timeout: 20_000,
  });
});
