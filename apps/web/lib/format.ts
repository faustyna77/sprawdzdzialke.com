const whole = new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 0 });
const tenth = new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 1 });
const hundredth = new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 2 });
const dateTime = new Intl.DateTimeFormat("pl-PL", {
  dateStyle: "long",
  timeStyle: "short",
  timeZone: "Europe/Warsaw",
});

export function formatArea(squareMetres: number): string {
  const base = `${whole.format(squareMetres)} m²`;
  return squareMetres >= 10_000 ? `${base} (${hundredth.format(squareMetres / 10_000)} ha)` : base;
}

export const formatLength = (metres: number) => `${tenth.format(metres)} m`;

export const formatDateTime = (iso: string) => dateTime.format(new Date(iso));

const day = new Intl.DateTimeFormat("pl-PL", { dateStyle: "long", timeZone: "Europe/Warsaw" });

/** Sama data, np. z „2022-09-06”. */
export const formatDate = (isoDate: string) => day.format(new Date(`${isoDate}T12:00:00Z`));

/** Numer działki z identyfikatora, np. „278/2” z „181707_4.0003.278/2”. */
export const parcelNumber = (id: string) => id.split(".").slice(2).join(".") || id;
