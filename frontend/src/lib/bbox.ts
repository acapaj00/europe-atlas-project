/**
 * BBox computation. See ARCHITECTURE.md §5.
 *
 * Order: minLon,minLat,maxLon,maxLat — i.e. west, south, east, north.
 * Each coordinate is rounded to 4 decimal places.
 */
import type { LatLngBounds } from 'leaflet';

export type BBoxParam = `${number},${number},${number},${number}`;

export function leafletBoundsToBboxParam(b: LatLngBounds): BBoxParam {
  const minLon = round4(b.getWest());
  const minLat = round4(b.getSouth());
  const maxLon = round4(b.getEast());
  const maxLat = round4(b.getNorth());
  return `${minLon},${minLat},${maxLon},${maxLat}` as BBoxParam;
}

function round4(n: number): number {
  return Math.round(n * 10_000) / 10_000;
}
