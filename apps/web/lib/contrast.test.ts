import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

const css = readFileSync(path.resolve(import.meta.dirname, "../app/globals.css"), "utf8");

function token(name: string): string {
  const value = css.match(new RegExp(`--color-${name}:\\s*(#[0-9a-f]{6});`))?.[1];
  if (!value) throw new Error(`Brak koloru ${name}`);
  return value;
}

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const channel = parseInt(hex.slice(i, i + 2), 16) / 255;
    return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
  }) as [number, number, number];
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: string, b: string): number {
  const [light, dark] = [luminance(a), luminance(b)].sort((x, y) => y - x) as [number, number];
  return (light + 0.05) / (dark + 0.05);
}

const text = ["foreground", "muted", "accent", "green", "yellow", "red", "unknown"];

describe("kontrast WCAG AA", () => {
  it.each(text.flatMap((t) => ["background", "surface"].map((b) => [t, b] as const)))(
    "%s na %s",
    (foreground, background) => {
      expect(contrast(token(foreground), token(background))).toBeGreaterThanOrEqual(4.5);
    },
  );

  it("obramowanie pól odróżnia się od tła", () => {
    expect(contrast(token("control"), token("surface"))).toBeGreaterThanOrEqual(3);
  });
});
