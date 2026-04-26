/**
 * Zoom helpers. The supported integer range matches the backend validator.
 */

export const MIN_ZOOM = 0;
export const MAX_ZOOM = 18;

export function clampZoom(zoom: number): number {
  if (Number.isNaN(zoom)) return MIN_ZOOM;
  return Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, Math.round(zoom)));
}

export function isWithinSupportedZoom(zoom: number): boolean {
  return Number.isFinite(zoom) && zoom >= MIN_ZOOM && zoom <= MAX_ZOOM;
}
