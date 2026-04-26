/**
 * Number / area formatting helpers used by the side panels.
 */

const populationFormatter = new Intl.NumberFormat('en-US');
const areaFormatter = new Intl.NumberFormat('en-US', {
  maximumFractionDigits: 0,
});

export function formatPopulation(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) return '—';
  return populationFormatter.format(Math.round(value));
}

export function formatAreaKm2(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) return '—';
  return `${areaFormatter.format(Math.round(value))} km²`;
}
