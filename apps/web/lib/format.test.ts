import { expect, it } from "vitest";

import { formatArea, formatDate, formatDateTime, formatLength } from "./format";

const plain = (text: string) => text.replace(/\s/g, " ");

it("pokazuje hektary dopiero dla dużych działek", () => {
  expect(plain(formatArea(1000.7))).toBe("1001 m²");
  expect(plain(formatArea(12_345))).toBe("12 345 m² (1,23 ha)");
});

it("zaokrągla długości do 10 cm", () => {
  expect(plain(formatLength(125.27))).toBe("125,3 m");
});

it("pokazuje czas polski niezależnie od strefy serwera", () => {
  expect(formatDateTime("2026-12-28T10:00:00Z")).toContain("11:00");
});

it("pokazuje datę danych bez przesunięcia o dzień", () => {
  expect(formatDate("2022-09-06")).toBe("6 września 2022");
});
