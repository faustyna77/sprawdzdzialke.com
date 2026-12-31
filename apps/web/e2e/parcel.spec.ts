import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const STYLE = "https://tiles.openfreemap.org/**";

test.beforeEach(async ({ page }) => {
  // Podkład mapy jest zewnętrzny, więc test go nie potrzebuje.
  await page.route(STYLE, (route) =>
    route.fulfill({
      json: {
        version: 8,
        sources: {},
        layers: [{ id: "bg", type: "background", paint: { "background-color": "#eeeeee" } }],
      },
    }),
  );
});

const input = (page: Page) => page.getByRole("searchbox", { name: "Adres lub numer działki" });
const mapReady = (page: Page) => expect(page.locator('[data-map-ready="true"]')).toBeVisible();

async function searchFromHome(page: Page, query: string) {
  await page.goto("/");
  await input(page).fill(query);
  await page.getByRole("button", { name: "Sprawdź działkę" }).click();
}

test("numer działki prowadzi do granic, wymiarów i potwierdzenia", async ({ page }) => {
  await searchFromHome(page, "Zagórz 278/2");

  await expect(page.getByRole("heading", { name: "Działka 278/2" })).toBeVisible();
  await expect(page.getByText("1001 m²")).toBeVisible();
  await expect(page).toHaveURL(/id=181707_4\.0003\.278%2F2/);
  await mapReady(page);
  const map = await page.locator("canvas.maplibregl-canvas").boundingBox();
  const confirm = await page.getByRole("button", { name: "To ta działka" }).boundingBox();
  if (page.viewportSize()!.width < 1024) expect(map!.y).toBeLessThan(confirm!.y);
  await page.getByRole("button", { name: "To ta działka" }).click();
  await expect(page.getByRole("link", { name: "Załóż konto i wygeneruj raport" })).toBeVisible();
});

test("adres otwiera działkę, na której leży", async ({ page }) => {
  await searchFromHome(page, "Sanok, Rynek 1");

  await expect(page.getByRole("heading", { name: "Działka 1473" })).toBeVisible();
});

test("działkę można wskazać na mapie kliknięciem i przyciskiem", async ({ page }) => {
  await searchFromHome(page, "Zagórz");
  await page.getByRole("button", { name: /pow\. sanocki/ }).click();
  await expect(page.getByText("Kliknij działkę na mapie.")).toBeVisible();
  await mapReady(page);

  const request = page.waitForRequest(/parcels\/at/);
  await page.locator("canvas.maplibregl-canvas").click({ position: { x: 120, y: 200 } });
  const { searchParams } = new URL((await request).url());
  expect(Number(searchParams.get("lon"))).toBeCloseTo(22.27, 1);
  expect(Number(searchParams.get("lat"))).toBeCloseTo(49.51, 1);
  await expect(page.getByRole("heading", { name: "Działka 1473" })).toBeVisible();

  await page.getByRole("button", { name: "Wybierz inną" }).click();
  await page.getByRole("button", { name: "Sprawdź działkę w środku mapy" }).click();
  await expect(page.getByRole("heading", { name: "Działka 1473" })).toBeVisible();
});

test("powtarzająca się nazwa daje listę z informacją o skróceniu", async ({ page }) => {
  await searchFromHome(page, "Nowa Wieś 10");

  await expect(page.getByRole("heading", { name: "Wybierz z listy" })).toBeVisible();
  await expect(page.getByText("Pokazujemy 50 z 70 działek.")).toBeVisible();
});

test("brak wyników wyjaśnia nazwy obrębów", async ({ page }) => {
  await searchFromHome(page, "Sanok 1473");

  await expect(page.getByRole("heading", { name: "Brak wyników dla „Sanok 1473”" })).toBeVisible();
});

test("awaria rejestru nie wygląda jak brak działki i można ponowić", async ({ page }) => {
  await page.goto("/mapa?id=181701_1.0001.500");

  await expect(page.getByRole("heading", { name: "Rejestr działek nie odpowiada" })).toBeVisible();
  await expect(page.getByText("To nie znaczy, że działki nie ma.")).toBeVisible();
  const retry = page.waitForResponse(/api\/parcels/);
  await page.getByRole("button", { name: "Spróbuj ponownie" }).click();
  expect((await retry).status()).toBe(503);
});

test("podpowiedzi pojawiają się podczas pisania", async ({ page }) => {
  await page.goto("/");
  await input(page).pressSequentially("Zagórz 278/2");

  const suggestions = page.getByRole("region", { name: "Podpowiedzi" });
  await suggestions.getByRole("button", { name: /Działka 278\/2/ }).click();
  await expect(page.getByRole("heading", { name: "Działka 278/2" })).toBeVisible();
});

test("niedostępny podkład mapy nie blokuje działki", async ({ page }) => {
  await page.unroute(STYLE);
  await page.route(STYLE, (route) => route.abort());
  await page.goto("/mapa?id=181701_1.0001.1473");

  await expect(page.getByRole("heading", { name: "Działka 1473" })).toBeVisible();
  await expect(page.getByText("Podkład mapy jest teraz niedostępny.")).toBeVisible();
  await mapReady(page);
});

test("ekrany spełniają automatyczne reguły WCAG i mieszczą się na szerokość", async ({ page }) => {
  for (const path of ["/", "/mapa?id=181701_1.0001.1473"]) {
    await page.goto(path);
    if (path !== "/") {
      await expect(page.getByRole("heading", { name: "Działka 1473" })).toBeVisible();
      await mapReady(page);
    }
    const { violations } = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
      .analyze();
    expect(violations.map(({ id, nodes }) => [id, nodes.map((n) => n.target)])).toEqual([]);
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
    );
    expect(overflow).toBe(0);
  }
});
